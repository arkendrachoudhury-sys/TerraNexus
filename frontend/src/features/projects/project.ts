export type ProjectExtent = {
  west: number;
  south: number;
  east: number;
  north: number;
  crs: 'OGC:CRS84';
};

export type GISProject = {
  id: string;
  name: string;
  description: string;
  createdAt: string;
  extent: ProjectExtent;
};

export type ExtentInput = {
  west: string;
  south: string;
  east: string;
  north: string;
};

export function parseProjectExtent(input: ExtentInput): ProjectExtent {
  const values = [input.west, input.south, input.east, input.north];
  if (values.some((value) => value.trim() === '')) {
    throw new Error('Enter all four extent coordinates.');
  }

  const [west, south, east, north] = values.map(Number);
  if (![west, south, east, north].every(Number.isFinite)) {
    throw new Error('Extent coordinates must be finite numbers.');
  }
  if (west < -180 || east > 180 || south < -90 || north > 90) {
    throw new Error('Extent coordinates must be within WGS 84 longitude/latitude bounds.');
  }
  if (west >= east || south >= north) {
    throw new Error('West must be less than east and south must be less than north.');
  }

  return { west, south, east, north, crs: 'OGC:CRS84' };
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isFiniteNumber(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value);
}

function isProjectExtent(value: unknown): value is ProjectExtent {
  if (!isRecord(value)) return false;
  return (
    value.crs === 'OGC:CRS84' &&
    isFiniteNumber(value.west) &&
    isFiniteNumber(value.south) &&
    isFiniteNumber(value.east) &&
    isFiniteNumber(value.north) &&
    value.west >= -180 &&
    value.east <= 180 &&
    value.south >= -90 &&
    value.north <= 90 &&
    value.west < value.east &&
    value.south < value.north
  );
}

function isGISProject(value: unknown): value is GISProject {
  return (
    isRecord(value) &&
    typeof value.id === 'string' &&
    typeof value.name === 'string' &&
    value.name.trim().length > 0 &&
    typeof value.description === 'string' &&
    typeof value.createdAt === 'string' &&
    !Number.isNaN(Date.parse(value.createdAt)) &&
    isProjectExtent(value.extent)
  );
}

export function parseStoredProjects(value: string | null): GISProject[] {
  if (value === null) return [];

  let parsed: unknown;
  try {
    parsed = JSON.parse(value);
  } catch {
    throw new Error('Saved browser projects could not be read because their data is invalid.');
  }

  if (!Array.isArray(parsed) || !parsed.every(isGISProject)) {
    throw new Error('Saved browser projects have an unsupported format.');
  }
  return parsed;
}
