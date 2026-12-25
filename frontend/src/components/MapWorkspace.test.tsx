import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, waitFor } from '@testing-library/react';
import { ThemeProvider } from '@mui/material';
import MapWorkspace from './MapWorkspace';
import { theme } from '../theme';
import type { OpenEORasterLayer } from '../features/openeo/openeo';

const mapMethods = vi.hoisted(() => ({
  addLayer: vi.fn(),
  addSource: vi.fn(),
  getLayer: vi.fn(() => undefined),
  getSource: vi.fn(() => undefined),
  getStyle: vi.fn(() => ({ layers: [] })),
  isStyleLoaded: vi.fn(() => true),
  remove: vi.fn(),
  setLayoutProperty: vi.fn(),
  setPaintProperty: vi.fn(),
  setStyle: vi.fn(),
}));

vi.mock('maplibre-gl', () => {
  class MockMap {
    addControl() {}

    addLayer = mapMethods.addLayer;

    addSource = mapMethods.addSource;

    getLayer = mapMethods.getLayer;

    getSource = mapMethods.getSource;

    getStyle = mapMethods.getStyle;

    isStyleLoaded = mapMethods.isStyleLoaded;

    on(event: string, callback: () => void) {
      if (event === 'load') callback();
    }

    once(event: string, callback: () => void) {
      if (event === 'style.load') callback();
    }

    remove = mapMethods.remove;

    setLayoutProperty = mapMethods.setLayoutProperty;

    setPaintProperty = mapMethods.setPaintProperty;

    setStyle = mapMethods.setStyle;

    flyTo() {}
  }

  return {
    default: {
      Map: MockMap,
      NavigationControl: class {},
      ScaleControl: class {},
    },
  };
});

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

describe('openEO map raster integration', () => {
  it('adds safe XYZ outputs and excludes non-XYZ or unsafe output URLs', async () => {
    const rasterLayers: OpenEORasterLayer[] = [
      {
        id: 'safe-service',
        name: 'Verified tiles',
        tiles: 'https://tiles.example/{z}/{x}/{y}.png',
        visible: false,
      },
      {
        id: 'unsafe-service',
        name: 'Insecure tiles',
        tiles: 'http://tiles.example/{z}/{x}/{y}.png',
        visible: true,
      },
      {
        id: 'geotiff-service',
        name: 'GeoTIFF download',
        tiles: 'https://data.example/result.tif',
        visible: true,
      },
    ];

    render(
      <ThemeProvider theme={theme}>
        <MapWorkspace rasterLayers={rasterLayers} />
      </ThemeProvider>,
    );

    await waitFor(() => {
      expect(mapMethods.addSource).toHaveBeenCalledWith(
        'openeo-source-safe-service',
        expect.objectContaining({
          tiles: ['https://tiles.example/{z}/{x}/{y}.png'],
        }),
      );
    });

    expect(mapMethods.addLayer).toHaveBeenCalledWith(
      expect.objectContaining({
        id: 'openeo-raster-safe-service',
        layout: { visibility: 'none' },
      }),
    );
    expect(mapMethods.addSource).not.toHaveBeenCalledWith(
      'openeo-source-unsafe-service',
      expect.anything(),
    );
    expect(mapMethods.addSource).not.toHaveBeenCalledWith(
      'openeo-source-geotiff-service',
      expect.anything(),
    );
  });
});
