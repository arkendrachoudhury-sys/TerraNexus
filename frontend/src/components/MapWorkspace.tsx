import { useEffect, useRef, useState } from 'react';
import maplibregl, { Map, StyleSpecification } from 'maplibre-gl';
import {
  Box, Chip, IconButton, MenuItem, Paper, Select, Slider, Stack,
  Tooltip, Typography,
} from '@mui/material';
import {
  Compass, Crosshair, Layers3, Map as MapIcon, Ruler, X,
} from 'lucide-react';
import { isSafeXYZTileUrl, OpenEORasterLayer } from '../features/openeo/openeo';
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

type Props = {
  rasterLayers?: OpenEORasterLayer[];
  onToggleRasterLayer?: (layerId: string) => void;
  onRemoveRasterLayer?: (layerId: string) => void;
};

function applyBasemapState(map: Map, visible: boolean, opacity: number) {
  map.getStyle()?.layers.forEach((layer) => {
    if (layer.id.startsWith('openeo-raster-')) return;
    map.setLayoutProperty(layer.id, 'visibility', visible ? 'visible' : 'none');
    if (layer.type === 'raster') {
      map.setPaintProperty(layer.id, 'raster-opacity', opacity / 100);
    }
  });
}

function syncRasterLayers(map: Map, layers: OpenEORasterLayer[], previousIds: Set<string>) {
  for (const id of previousIds) {
    const layerId = `openeo-raster-${id}`;
    const sourceId = `openeo-source-${id}`;
    if (map.getLayer(layerId)) map.removeLayer(layerId);
    if (map.getSource(sourceId)) map.removeSource(sourceId);
  }
  previousIds.clear();

  for (const layer of layers) {
    if (!isSafeXYZTileUrl(layer.tiles)) continue;
    const safeId = layer.id.replace(/[^A-Za-z0-9_-]/g, '_');
    if (!safeId) continue;
    const layerId = `openeo-raster-${safeId}`;
    const sourceId = `openeo-source-${safeId}`;
    map.addSource(sourceId, {
      type: 'raster',
      tiles: [layer.tiles],
      tileSize: 256,
      attribution: `openEO · ${layer.name}`,
    });
    map.addLayer({
      id: layerId,
      type: 'raster',
      source: sourceId,
      layout: { visibility: layer.visible ? 'visible' : 'none' },
    });
    previousIds.add(safeId);
  }
}

export default function MapWorkspace({
  rasterLayers = [],
  onToggleRasterLayer,
  onRemoveRasterLayer,
}: Props) {
  const container = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<Map | null>(null);
  const rasterLayersRef = useRef(rasterLayers);
  const rasterLayerIdsRef = useRef(new Set<string>());
  const basemapStateRef = useRef({ basemapVisible: true, opacity: 100 });
  const [basemap, setBasemap] = useState<BasemapId>('street');
  const [basemapVisible, setBasemapVisible] = useState(true);
  const [opacity, setOpacity] = useState(100);
  const [coordinate, setCoordinate] = useState('72.8777, 19.0760');
  const [layersOpen, setLayersOpen] = useState(true);

  rasterLayersRef.current = rasterLayers;
  basemapStateRef.current = { basemapVisible, opacity };

  useEffect(() => {
    if (!container.current || mapRef.current) return;
    const map = new maplibregl.Map({
      container: container.current,
      style: basemaps.street.style,
      center: [72.8777, 19.0760],
      zoom: 7.2,
      attributionControl: { compact: false },
    });
    map.addControl(new maplibregl.NavigationControl(), 'top-right');
    map.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-left');
    map.on('mousemove', (event) => setCoordinate(`${event.lngLat.lng.toFixed(5)}, ${event.lngLat.lat.toFixed(5)}`));
    map.on('load', () => {
      applyBasemapState(
        map,
        basemapStateRef.current.basemapVisible,
        basemapStateRef.current.opacity,
      );
      syncRasterLayers(map, rasterLayersRef.current, rasterLayerIdsRef.current);
    });
    mapRef.current = map;
    return () => { map.remove(); mapRef.current = null; };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    map.setStyle(basemaps[basemap].style);
    map.once('style.load', () => {
      applyBasemapState(
        map,
        basemapStateRef.current.basemapVisible,
        basemapStateRef.current.opacity,
      );
      syncRasterLayers(map, rasterLayersRef.current, rasterLayerIdsRef.current);
    });
  }, [basemap]);

  useEffect(() => {
    const map = mapRef.current;
    if (map?.isStyleLoaded()) {
      syncRasterLayers(map, rasterLayers, rasterLayerIdsRef.current);
    }
  }, [rasterLayers]);

  useEffect(() => {
    const map = mapRef.current;
    if (map?.isStyleLoaded()) {
      applyBasemapState(map, basemapVisible, opacity);
    }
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
              {rasterLayers.length === 0 ? (
                <Typography variant="body2" sx={{ mt: 0.5 }}>No active openEO tile services</Typography>
              ) : (
                <Stack spacing={0.75} sx={{ mt: 0.75 }}>
                  {rasterLayers.map((layer) => (
                    <Stack key={layer.id} direction="row" spacing={0.5} alignItems="center">
                      <IconButton
                        size="small"
                        aria-label={`${layer.visible ? 'Hide' : 'Show'} ${layer.name}`}
                        onClick={() => onToggleRasterLayer?.(layer.id)}
                        sx={{ color: layer.visible ? 'secondary.main' : 'text.disabled' }}
                      >
                        <Layers3 size={15} />
                      </IconButton>
                      <Box sx={{ flex: 1, minWidth: 0 }}>
                        <Typography variant="body2" noWrap>{layer.name}</Typography>
                        <Typography variant="caption" color="text.secondary">openEO · XYZ raster</Typography>
                      </Box>
                      <IconButton
                        size="small"
                        aria-label={`Remove ${layer.name}`}
                        onClick={() => onRemoveRasterLayer?.(layer.id)}
                      >
                        <X size={14} />
                      </IconButton>
                    </Stack>
                  ))}
                </Stack>
              )}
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
