import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { ThemeProvider } from '@mui/material';
import { theme } from '../theme';

const mapState = vi.hoisted(() => ({ featureCounts: [] as number[] }));

vi.mock('maplibre-gl', () => ({
  default: {
    Map: class {
      private sources = new Map<string, { setData: (data: { features: unknown[] }) => void }>();
      private layers = new Set<string>();

      constructor() {}

      addControl() {}

      on(event: string, handler: () => void) {
        if (event === 'load') handler();
      }

      once(_event: string, handler: () => void) {
        handler();
      }

      remove() {}

      setStyle() {}

      getStyle() {
        return { layers: [{ id: 'base', type: 'raster' }] };
      }

      addSource(id: string) {
        this.sources.set(id, {
          setData: (data) => {
            if (id === 'terranexus-user-geojson') mapState.featureCounts.push(data.features.length);
          },
        });
      }

      getSource(id: string) {
        return this.sources.get(id);
      }

      addLayer(layer: { id: string }) {
        this.layers.add(layer.id);
      }

      getLayer(id: string) {
        return this.layers.has(id) ? { id, type: 'line' } : undefined;
      }

      setLayoutProperty() {}

      setPaintProperty() {}

      isStyleLoaded() {
        return true;
      }

      fitBounds() {}

      flyTo() {}

      queryRenderedFeatures() {
        return [];
      }
    },
    NavigationControl: class {},
    ScaleControl: class {},
  },
}));

import MapWorkspace from './MapWorkspace';

describe('GIS Visualizer', () => {
  beforeEach(() => {
    mapState.featureCounts.length = 0;
  });

  afterEach(() => {
    cleanup();
  });

  it('loads a local GeoJSON file into the map layer and reports its feature count', async () => {
    render(
      <ThemeProvider theme={theme}>
        <MapWorkspace />
      </ThemeProvider>,
    );

    const file = new File([JSON.stringify({
      type: 'FeatureCollection',
      features: [{
        type: 'Feature',
        properties: { name: 'Test site' },
        geometry: { type: 'Point', coordinates: [72.8, 19.1] },
      }],
    })], 'sites.geojson', { type: 'application/geo+json' });
    fireEvent.change(screen.getByLabelText('Choose a GeoJSON file'), {
      target: { files: [file] },
    });

    expect(await screen.findByText('sites.geojson · 1 GeoJSON features')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Select features' })).toBeEnabled();
    fireEvent.click(screen.getByRole('button', { name: 'Measure distance' }));
    expect(screen.getByText('Click map to add measurement points')).toBeInTheDocument();
    await waitFor(() => expect(mapState.featureCounts).toContain(1));
  });
});
