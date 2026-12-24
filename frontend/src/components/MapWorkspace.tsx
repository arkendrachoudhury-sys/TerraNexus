import { useEffect, useRef, useState } from 'react';
import maplibregl, { Map, StyleSpecification } from 'maplibre-gl';
import {
  Box, Chip, IconButton, MenuItem, Paper, Select, Slider, Stack,
  Tooltip, Typography,
} from '@mui/material';
import {
  Compass, Crosshair, Layers3, Map as MapIcon, Ruler, X,
} from 'lucide-react';
import 'maplibre-gl/dist/maplibre-gl.css';

type BasemapId = 'light' | 'street' | 'mono';

const basemaps: Record<BasemapId, { label: string; style: string | StyleSpecification }> = {
  light: {
    label: 'Reference',
    style: 'https://demotiles.maplibre.org/style.json',
  },
  street: {
    label: 'Street',
    style: {
      version: 8,
      sources: {
        osm: {
          type: 'raster',
          tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],
          tileSize: 256,
          attribution: '&copy; OpenStreetMap contributors',
          maxzoom: 19,
        },
      },
      layers: [{ id: 'osm', type: 'raster', source: 'osm' }],
    },
  },
  mono: {
    label: 'Monochrome',
    style: {
      version: 8,
      sources: {
        osm: {
          type: 'raster',
          tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],
          tileSize: 256,
          attribution: '&copy; OpenStreetMap contributors',
          maxzoom: 19,
        },
      },
      layers: [{ id: 'osm', type: 'raster', source: 'osm', paint: { 'raster-saturation': -1 } }],
    },
  },
};

export default function MapWorkspace() {
  const container = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<Map | null>(null);
  const [basemap, setBasemap] = useState<BasemapId>('street');
  const [basemapVisible, setBasemapVisible] = useState(true);
  const [opacity, setOpacity] = useState(100);
  const [coordinate, setCoordinate] = useState('72.8777, 19.0760');
  const [layersOpen, setLayersOpen] = useState(true);

  const applyBasemapState = (map: Map) => {
    map.getStyle()?.layers.forEach((layer) => {
      map.setLayoutProperty(layer.id, 'visibility', basemapVisible ? 'visible' : 'none');
      if (layer.type === 'raster') {
        map.setPaintProperty(layer.id, 'raster-opacity', opacity / 100);
      }
    });
  };

  useEffect(() => {
    if (!container.current || mapRef.current) return;
    const map = new maplibregl.Map({
      container: container.current,
      style: basemaps[basemap].style,
      center: [72.8777, 19.0760],
      zoom: 7.2,
      attributionControl: { compact: false },
    });
    map.addControl(new maplibregl.NavigationControl(), 'top-right');
    map.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-left');
    map.on('mousemove', (event) => setCoordinate(`${event.lngLat.lng.toFixed(5)}, ${event.lngLat.lat.toFixed(5)}`));
    map.on('load', () => applyBasemapState(map));
    mapRef.current = map;
    return () => { map.remove(); mapRef.current = null; };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    map.setStyle(basemaps[basemap].style);
    map.once('style.load', () => applyBasemapState(map));
  }, [basemap]);

  useEffect(() => {
    const map = mapRef.current;
    if (map?.isStyleLoaded()) applyBasemapState(map);
  }, [basemapVisible, opacity]);

  return (
    <Paper className="glass" sx={{ p: 0, borderRadius: 2, overflow: 'hidden' }}>
      <Stack direction="row" alignItems="center" justifyContent="space-between" sx={{ px: 2, py: 1.25, borderBottom: '1px solid', borderColor: 'divider' }}>
        <Box>
          <Typography fontWeight={650}>Map workspace</Typography>
          <Typography variant="caption" color="text.secondary">Basemap preview · data connectors not configured</Typography>
        </Box>
        <Chip label="2D" size="small" variant="outlined" sx={{ borderRadius: 1 }} />
      </Stack>
      <Box sx={{ position: 'relative', height: { xs: 420, md: 'calc(100vh - 205px)', minHeight: 520 }, maxHeight: 760, bgcolor: '#080D14' }}>
        <Box ref={container} sx={{ position: 'absolute', inset: 0 }} />

        <Paper elevation={0} sx={{ position: 'absolute', top: 12, left: 12, zIndex: 2, p: 0.75, display: 'flex', gap: 0.5, border: '1px solid', borderColor: 'divider', bgcolor: 'rgba(11,21,34,.94)' }}>
          <Tooltip title="Select features"><IconButton size="small" aria-label="Select features"><Crosshair size={17} /></IconButton></Tooltip>
          <Tooltip title="Measure distance"><IconButton size="small" aria-label="Measure distance"><Ruler size={17} /></IconButton></Tooltip>
          <Tooltip title="Reset to Mumbai"><IconButton size="small" aria-label="Reset map view" onClick={() => mapRef.current?.flyTo({ center: [72.8777, 19.0760], zoom: 7.2 })}><Compass size={17} /></IconButton></Tooltip>
          <Tooltip title={layersOpen ? 'Hide layer panel' : 'Show layer panel'}>
            <IconButton size="small" aria-label="Toggle layer panel" onClick={() => setLayersOpen((open) => !open)}><Layers3 size={17} /></IconButton>
          </Tooltip>
        </Paper>

        <Paper elevation={0} sx={{ position: 'absolute', top: 12, right: 12, zIndex: 2, px: 1, py: 0.5, display: 'flex', alignItems: 'center', gap: 1, border: '1px solid', borderColor: 'divider', bgcolor: 'rgba(11,21,34,.94)' }}>
          <MapIcon size={15} color="#73D4C4" />
          <Select
            size="small"
            value={basemap}
            aria-label="Basemap"
            onChange={(event) => setBasemap(event.target.value as BasemapId)}
            sx={{ height: 34, minWidth: 118, '& fieldset': { border: 0 } }}
          >
            {Object.entries(basemaps).map(([id, item]) => (
              <MenuItem key={id} value={id}>{item.label}</MenuItem>
            ))}
          </Select>
        </Paper>

        {layersOpen && (
          <Paper elevation={0} sx={{ position: 'absolute', top: 62, right: 12, zIndex: 3, width: { xs: 210, sm: 248 }, p: 1.25, border: '1px solid', borderColor: 'divider', bgcolor: 'rgba(11,21,34,.96)' }}>
            <Stack direction="row" alignItems="center" justifyContent="space-between" sx={{ mb: 1 }}>
              <Typography variant="subtitle2" fontWeight={700}>Layers</Typography>
              <IconButton size="small" aria-label="Close layer panel" onClick={() => setLayersOpen(false)}><X size={15} /></IconButton>
            </Stack>
            <Stack direction="row" alignItems="center" spacing={1}>
              <IconButton
                size="small"
                aria-label={basemapVisible ? 'Hide basemap' : 'Show basemap'}
                onClick={() => setBasemapVisible((visible) => !visible)}
                sx={{ border: '1px solid', borderColor: 'divider', color: basemapVisible ? 'secondary.main' : 'text.disabled' }}
              >
                <Layers3 size={16} />
              </IconButton>
              <Box sx={{ flex: 1 }}>
                <Typography variant="body2">Basemap</Typography>
                <Typography variant="caption" color="text.secondary">{basemaps[basemap].label}</Typography>
              </Box>
              <Typography variant="caption" color="text.secondary">{opacity}%</Typography>
            </Stack>
            <Slider
              size="small"
              value={opacity}
              aria-label="Basemap opacity"
              onChange={(_, value) => setOpacity(value as number)}
              sx={{ mt: 1, mx: 0.5, width: 'calc(100% - 8px)' }}
            />
            <Box sx={{ mt: 1.25, pt: 1.25, borderTop: '1px solid', borderColor: 'divider' }}>
              <Typography variant="caption" color="text.secondary">DATA OVERLAY</Typography>
              <Typography variant="body2" sx={{ mt: 0.5 }}>No active dataset</Typography>
            </Box>
          </Paper>
        )}

        <Paper elevation={0} sx={{ position: 'absolute', left: 12, bottom: 12, zIndex: 2, px: 1.25, py: 0.75, border: '1px solid', borderColor: 'divider', bgcolor: 'rgba(11,21,34,.94)' }}>
          <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 0.25 }}>CURSOR</Typography>
          <Typography variant="caption" sx={{ fontFamily: 'monospace' }}>{coordinate}</Typography>
        </Paper>
      </Box>
    </Paper>
  );
}
