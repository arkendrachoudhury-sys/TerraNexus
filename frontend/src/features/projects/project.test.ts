import { describe, expect, it } from 'vitest';
import { parseProjectExtent, parseStoredProjects } from './project';

describe('GIS project data', () => {
  it('validates and stores a WGS 84 longitude/latitude extent', () => {
    expect(parseProjectExtent({ west: '72', south: '18', east: '74', north: '20' })).toEqual({
      west: 72,
      south: 18,
      east: 74,
      north: 20,
      crs: 'OGC:CRS84',
    });
  });

  it('rejects reversed, incomplete, or out-of-range extents', () => {
    expect(() => parseProjectExtent({ west: '74', south: '18', east: '72', north: '20' }))
      .toThrow(/West must be less than east/);
    expect(() => parseProjectExtent({ west: '', south: '18', east: '74', north: '20' }))
      .toThrow(/all four/i);
    expect(() => parseProjectExtent({ west: '-181', south: '18', east: '74', north: '20' }))
      .toThrow(/WGS 84/i);
  });

  it('does not silently replace malformed browser project data', () => {
    expect(() => parseStoredProjects('{invalid')).toThrow(/could not be read/i);
    expect(parseStoredProjects(null)).toEqual([]);
  });
});
