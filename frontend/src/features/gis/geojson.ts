import type { Feature, FeatureCollection, Geometry, Position } from 'geojson';

export const MAX_GEOJSON_FILE_BYTES = 10 * 1024 * 1024;
const MAX_GEOJSON_FEATURES = 20_000;

export type MapBounds = [[number, number], [number, number]];

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isPosition(value: unknown): value is Position {
  return (
    Array.isArray(value) &&
    value.length >= 2 &&
    value.every((coordinate) => typeof coordinate === 'number' && Number.isFinite(coordinate)) &&
    value[0] >= -180 &&
    value[0] <= 180 &&
    value[1] >= -90 &&
    value[1] <= 90
  );
}

function isLine(value: unknown, minimumLength = 2): value is Position[] {
  return Array.isArray(value) && value.length >= minimumLength && value.every(isPosition);
}

function isMultiPoint(value: unknown): value is Position[] {
  return Array.isArray(value) && value.length > 0 && value.every(isPosition);
}

function isLinearRing(value: unknown): value is Position[] {
  if (!isLine(value, 4)) return false;
  const first = value[0];
  const last = value[value.length - 1];
  return first.length === last.length && first.every((coordinate, index) => coordinate === last[index]);
}

function isGeometry(value: unknown, depth = 0): value is Geometry {
  if (!isRecord(value) || depth > 16) return false;

  switch (value.type) {
    case 'Point':
      return isPosition(value.coordinates);
    case 'MultiPoint':
      return isMultiPoint(value.coordinates);
    case 'LineString':
      return isLine(value.coordinates);
    case 'MultiLineString':
      return Array.isArray(value.coordinates) && value.coordinates.every((line) => isLine(line));
    case 'Polygon':
      return (
        Array.isArray(value.coordinates) &&
        value.coordinates.length > 0 &&
        value.coordinates.every(isLinearRing)
      );
    case 'MultiPolygon':
      return (
        Array.isArray(value.coordinates) &&
        value.coordinates.length > 0 &&
        value.coordinates.every(
          (polygon) =>
            Array.isArray(polygon) && polygon.length > 0 && polygon.every(isLinearRing),
        )
      );
    case 'GeometryCollection':
      return (
        Array.isArray(value.geometries) &&
        value.geometries.every((geometry) => isGeometry(geometry, depth + 1))
      );
    default:
      return false;
  }
}

function isFeature(value: unknown): value is Feature {
  return (
    isRecord(value) &&
    value.type === 'Feature' &&
    (value.geometry === null || isGeometry(value.geometry)) &&
    (value.properties === null || isRecord(value.properties)) &&
    (value.id === undefined ||
      typeof value.id === 'string' ||
      (typeof value.id === 'number' && Number.isFinite(value.id)))
  );
}

function isFeatureCollection(value: unknown): value is FeatureCollection {
  return (
    isRecord(value) &&
    value.type === 'FeatureCollection' &&
    Array.isArray(value.features) &&
    value.features.every(isFeature)
  );
}

export function parseGeoJSON(text: string): FeatureCollection {
  if (new TextEncoder().encode(text).byteLength > MAX_GEOJSON_FILE_BYTES) {
    throw new Error('GeoJSON files must be 10 MB or smaller.');
  }

  let value: unknown;
  try {
    value = JSON.parse(text);
  } catch {
    throw new Error('The selected file is not valid JSON.');
  }

  if (!isRecord(value) || value.type !== 'FeatureCollection' || !Array.isArray(value.features)) {
    throw new Error('Select a GeoJSON FeatureCollection.');
  }
  if ('crs' in value) {
    throw new Error('GeoJSON with a legacy CRS field is not supported; provide RFC 7946 WGS 84 coordinates.');
  }
  if (value.features.length > MAX_GEOJSON_FEATURES) {
    throw new Error(`GeoJSON files may contain at most ${MAX_GEOJSON_FEATURES.toLocaleString()} features.`);
  }
  if (!isFeatureCollection(value)) {
    throw new Error('The GeoJSON contains an invalid feature, geometry, property set, or coordinate.');
  }

  return value;
}

export function getGeoJSONBounds(collection: FeatureCollection): MapBounds | null {
  let west = Infinity;
  let south = Infinity;
  let east = -Infinity;
  let north = -Infinity;

  const visitCoordinates = (coordinates: unknown) => {
    if (!Array.isArray(coordinates)) return;
    if (typeof coordinates[0] === 'number' && typeof coordinates[1] === 'number') {
      west = Math.min(west, coordinates[0]);
      south = Math.min(south, coordinates[1]);
      east = Math.max(east, coordinates[0]);
      north = Math.max(north, coordinates[1]);
      return;
    }
    coordinates.forEach(visitCoordinates);
  };

  const visitGeometry = (geometry: Geometry | null) => {
    if (!geometry) return;
    if (geometry.type === 'GeometryCollection') {
      geometry.geometries.forEach(visitGeometry);
    } else {
      visitCoordinates(geometry.coordinates);
    }
  };

  collection.features.forEach((feature) => visitGeometry(feature.geometry));

  return Number.isFinite(west) ? [[west, south], [east, north]] : null;
}

export function getDistanceKilometers(points: [number, number][]): number {
  const earthRadiusKilometers = 6371.0088;
  let distance = 0;

  for (let index = 1; index < points.length; index += 1) {
    const [longitude1, latitude1] = points[index - 1];
    const [longitude2, latitude2] = points[index];
    const latitudeDelta = ((latitude2 - latitude1) * Math.PI) / 180;
    const longitudeDelta = ((longitude2 - longitude1) * Math.PI) / 180;
    const haversine =
      Math.sin(latitudeDelta / 2) ** 2 +
      Math.cos((latitude1 * Math.PI) / 180) *
        Math.cos((latitude2 * Math.PI) / 180) *
        Math.sin(longitudeDelta / 2) ** 2;
    distance += 2 * earthRadiusKilometers * Math.asin(Math.sqrt(Math.min(1, haversine)));
  }

  return distance;
}
