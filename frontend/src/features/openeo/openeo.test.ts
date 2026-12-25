import { describe, expect, it } from 'vitest';
import { isSafeXYZTileUrl, xyzTileTemplate } from './openeo';
import type { OpenEOService } from './openeo';

describe('openEO raster service URL support', () => {
  it('accepts only safe HTTPS XYZ tile templates', () => {
    const service: OpenEOService = {
      id: 'tiles-1',
      type: 'XYZ',
      safe_url: 'https://tiles.example/{z}/{x}/{y}.png?signature=signed',
    };

    expect(xyzTileTemplate(service)).toBe(service.safe_url);
    expect(isSafeXYZTileUrl('http://tiles.example/{z}/{x}/{y}.png')).toBe(false);
    expect(isSafeXYZTileUrl('https://user:pass@tiles.example/{z}/{x}/{y}.png')).toBe(false);
    expect(isSafeXYZTileUrl('https://127.0.0.1/{z}/{x}/{y}.png')).toBe(false);
    expect(isSafeXYZTileUrl('https://[::1]/{z}/{x}/{y}.png')).toBe(false);
    expect(isSafeXYZTileUrl('https://tiles.example/static/result.tif')).toBe(false);
  });

  it('does not treat a GeoTIFF download or non-XYZ service as a map tile source', () => {
    expect(xyzTileTemplate({
      id: 'result',
      type: 'XYZ',
      safe_url: 'https://backend.example/results/result.tif',
    })).toBeNull();
    expect(xyzTileTemplate({
      id: 'wms-1',
      type: 'WMS',
      safe_url: 'https://backend.example/wms/1/{z}/{x}/{y}',
    })).toBeNull();
    expect(xyzTileTemplate({
      id: 'unsafe-1',
      type: 'XYZ',
      safe_url: null,
    })).toBeNull();
  });
});
