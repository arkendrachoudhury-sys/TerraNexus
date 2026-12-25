import { describe, expect, it } from 'vitest';
import {
  getDistanceKilometers,
  getGeoJSONBounds,
  MAX_GEOJSON_FILE_BYTES,
  parseGeoJSON,
} from './geojson';

const pointCollection = JSON.stringify({
  type: 'FeatureCollection',
  features: [{
    type: 'Feature',
    properties: { label: 'Test point' },
    geometry: { type: 'Point', coordinates: [72.8, 19.1] },
  }],
});

describe('GeoJSON validation and map helpers', () => {
  it('accepts RFC 7946 WGS 84 points and computes their bounds', () => {
    const collection = parseGeoJSON(pointCollection);

    expect(collection.features).toHaveLength(1);
    expect(getGeoJSONBounds(collection)).toEqual([[72.8, 19.1], [72.8, 19.1]]);
  });

  it('rejects legacy CRS metadata instead of silently reprojecting coordinates', () => {
    expect(() => parseGeoJSON(JSON.stringify({
      type: 'FeatureCollection',
      crs: { type: 'name', properties: { name: 'EPSG:3857' } },
      features: [],
    }))).toThrow(/legacy CRS/i);
  });

  it('rejects malformed or out-of-range coordinates', () => {
    expect(() => parseGeoJSON(JSON.stringify({
      type: 'FeatureCollection',
      features: [{
        type: 'Feature',
        properties: {},
        geometry: { type: 'Point', coordinates: [181, 12] },
      }],
    }))).toThrow(/invalid feature/i);
  });

  it('accepts a one-position MultiPoint and rejects an unclosed polygon ring', () => {
    expect(() => parseGeoJSON(JSON.stringify({
      type: 'FeatureCollection',
      features: [{
        type: 'Feature',
        properties: {},
        geometry: { type: 'MultiPoint', coordinates: [[72.8, 19.1]] },
      }],
    }))).not.toThrow();
    expect(() => parseGeoJSON(JSON.stringify({
      type: 'FeatureCollection',
      features: [{
        type: 'Feature',
        properties: {},
        geometry: { type: 'Polygon', coordinates: [[[0, 0], [1, 0], [1, 1], [0, 1]]] },
      }],
    }))).toThrow(/invalid feature/i);
  });

  it('rejects content above the bounded file size', () => {
    expect(() => parseGeoJSON(' '.repeat(MAX_GEOJSON_FILE_BYTES + 1))).toThrow(/10 MB/i);
  });

  it('measures a sequence of geodesic segments in kilometers', () => {
    expect(getDistanceKilometers([[0, 0], [1, 0]])).toBeCloseTo(111.195, 1);
  });
});
