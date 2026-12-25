import { useEffect, useRef, useState } from 'react';
import maplibregl, { type Map, type StyleSpecification } from 'maplibre-gl';
import type { FeatureCollection } from 'geojson';
import {
  Alert, Box, Button, Chip, IconButton, MenuItem, Paper, Select, Slider, Stack,
  Tooltip, Typography,
} from '@mui/material';
import {
  Compass, Crosshair, Eye, EyeOff, Layers3, Map as MapIcon, Ruler, Upload, X,
} from 'lucide-react';
import { getDistanceKilometers, getGeoJSONBounds, MAX_GEOJSON_FILE_BYTES, parseGeoJSON } from '../features/gis/geojson';
import type { GISProject } from '../features/projects/project';
import 'maplibre-gl/dist/maplibre-gl.css';

type BasemapId = 'light' | 'street' | 'mono';
type MapCoordinate = [number, number];
type MapTool = 'select' | 'measure' | null;
type SelectedFeature = {
  label: string;
  properties: [string, string][];
};

const DATA_SOURCE_ID = 'terranexus-user-geojson';
const DATA_LAYER_IDS = ['terranexus-data-fill', 'terranexus-data-line', 'terranexus-data-point'];
const MEASURE_SOURCE_ID = 'terranexus-measurement';
const MEASURE_LAYER_ID = 'terranexus-measurement-line';
const emptyCollection: FeatureCollection = { type: 'FeatureCollection', features: [] };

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

function isBasemapId(value: string): value is BasemapId {
  return Object.prototype.hasOwnProperty.call(basemaps, value);
}

function updateGeoJSONSource(map: Map, sourceId: string, data: FeatureCollection) {
  const source = map.getSource(sourceId);
  if (!source) {
    map.addSource(sourceId, { type: 'geojson', data });
    return;
  }
  if ('setData' in source && typeof source.setData === 'function') {
    source.setData(data);
    return;
  }
  throw new Error(`Map source "${sourceId}" is not a GeoJSON source.`);
}

function syncDataLayers(
  map: Map,
  collection: FeatureCollection | null,
  measurementPoints: MapCoordinate[],
  settings: { visible: boolean; opacity: number },
) {
  if (!map.isStyleLoaded()) return;

  updateGeoJSONSource(map, DATA_SOURCE_ID, collection ?? emptyCollection);
  updateGeoJSONSource(map, MEASURE_SOURCE_ID, {
    type: 'FeatureCollection',
    features: measurementPoints.length > 1
      ? [{
          type: 'Feature',
          properties: {},
          geometry: { type: 'LineString', coordinates: measurementPoints },
        }]
      : [],
  });

  if (!map.getLayer(DATA_LAYER_IDS[0])) {
    map.addLayer({
      id: DATA_LAYER_IDS[0],
      type: 'fill',
      source: DATA_SOURCE_ID,
      filter: ['==', ['geometry-type'], 'Polygon'],
      paint: { 'fill-color': '#3bd3b4', 'fill-opacity': settings.opacity * 0.26 },
    });
  }
  if (!map.getLayer(DATA_LAYER_IDS[1])) {
    map.addLayer({
      id: DATA_LAYER_IDS[1],
      type: 'line',
      source: DATA_SOURCE_ID,
      paint: { 'line-color': '#47d8c0', 'line-width': 2.5, 'line-opacity': settings.opacity },
    });
  }
  if (!map.getLayer(DATA_LAYER_IDS[2])) {
    map.addLayer({
      id: DATA_LAYER_IDS[2],
      type: 'circle',
      source: DATA_SOURCE_ID,
      paint: {
        'circle-radius': 6,
        'circle-color': '#49d9c1',
        'circle-stroke-color': '#102331',
        'circle-stroke-width': 1.5,
        'circle-opacity': settings.opacity,
      },
    });
  }
  if (!map.getLayer(MEASURE_LAYER_ID)) {
    map.addLayer({
      id: MEASURE_LAYER_ID,
      type: 'line',
      source: MEASURE_SOURCE_ID,
      paint: { 'line-color': '#ffd166', 'line-width': 3, 'line-dasharray': [2, 1.5] },
    });
  }

  DATA_LAYER_IDS.forEach((layerId) => {
    map.setLayoutProperty(layerId, 'visibility', settings.visible ? 'visible' : 'none');
  });
  map.setPaintProperty(DATA_LAYER_IDS[0], 'fill-opacity', settings.opacity * 0.26);
  map.setPaintProperty(DATA_LAYER_IDS[1], 'line-opacity', settings.opacity);
  map.setPaintProperty(DATA_LAYER_IDS[2], 'circle-opacity', settings.opacity);
}

function applyBasemapState(map: Map, layerIds: string[], visible: boolean, opacity: number) {
  layerIds.forEach((layerId) => {
    const layer = map.getLayer(layerId);
    if (!layer) return;
    map.setLayoutProperty(layerId, 'visibility', visible ? 'visible' : 'none');
    if (layer.type === 'raster') map.setPaintProperty(layerId, 'raster-opacity', opacity);
  });
}

function readableFeature(feature: maplibregl.MapGeoJSONFeature, index: number): SelectedFeature {
  const properties = Object.entries(feature.properties ?? {})
    .slice(0, 8)
    .map(([key, value]) => {
      const text = typeof value === 'string' ? value : JSON.stringify(value) ?? String(value);
      return [key.slice(0, 80), text.slice(0, 160)] as [string, string];
    });
  return {
    label: feature.id === undefined ? `Feature ${index + 1}` : `Feature ${String(feature.id).slice(0, 80)}`,
    properties,
  };
}

type MapWorkspaceProps = {
  project?: GISProject | null;
};

export default function MapWorkspace({ project = null }: MapWorkspaceProps) {
  const container = useRef<HTMLDivElement | null>(null);
  const fileInput = useRef<HTMLInputElement | null>(null);
  const mapRef = useRef<Map | null>(null);
  const basemapLayerIds = useRef<string[]>([]);
  const appliedBasemap = useRef<BasemapId>('street');
  const collectionRef = useRef<FeatureCollection | null>(null);
  const measurementPointsRef = useRef<MapCoordinate[]>([]);
  const toolRef = useRef<MapTool>(null);
  const mapSettingsRef = useRef({ basemapVisible: true, basemapOpacity: 1, dataVisible: true, dataOpacity: 0.82 });

  const [basemap, setBasemap] = useState<BasemapId>('street');
  const [basemapVisible, setBasemapVisible] = useState(true);
  const [basemapOpacity, setBasemapOpacity] = useState(100);
  const [dataVisible, setDataVisible] = useState(true);
  const [dataOpacity, setDataOpacity] = useState(82);
  const [coordinate, setCoordinate] = useState('72.87770, 19.07600');
  const [layersOpen, setLayersOpen] = useState(true);
  const [collection, setCollection] = useState<FeatureCollection | null>(null);
  const [fileName, setFileName] = useState('');
  const [error, setError] = useState('');
  const [tool, setTool] = useState<MapTool>(null);
  const [measurementPoints, setMeasurementPoints] = useState<MapCoordinate[]>([]);
  const [selectedFeature, setSelectedFeature] = useState<SelectedFeature | null>(null);

  mapSettingsRef.current = {
    basemapVisible,
    basemapOpacity: basemapOpacity / 100,
    dataVisible,
    dataOpacity: dataOpacity / 100,
  };
  collectionRef.current = collection;
  measurementPointsRef.current = measurementPoints;
  toolRef.current = tool;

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
    map.on('mousemove', (event) => {
      setCoordinate(`${event.lngLat.lng.toFixed(5)}, ${event.lngLat.lat.toFixed(5)}`);
    });
    map.on('load', () => {
      basemapLayerIds.current = (map.getStyle().layers ?? []).map((layer) => layer.id);
      const settings = mapSettingsRef.current;
      applyBasemapState(map, basemapLayerIds.current, settings.basemapVisible, settings.basemapOpacity);
      syncDataLayers(map, collectionRef.current, measurementPointsRef.current, {
        visible: settings.dataVisible,
        opacity: settings.dataOpacity,
      });
    });
    map.on('click', (event) => {
      if (toolRef.current === 'measure') {
        const points = [...measurementPointsRef.current, [event.lngLat.lng, event.lngLat.lat] as MapCoordinate];
        measurementPointsRef.current = points;
        setMeasurementPoints(points);
        syncDataLayers(map, collectionRef.current, points, {
          visible: mapSettingsRef.current.dataVisible,
          opacity: mapSettingsRef.current.dataOpacity,
        });
        return;
      }

      if (toolRef.current !== 'select') return;
      const features = map.queryRenderedFeatures(event.point, { layers: DATA_LAYER_IDS });
      if (features.length === 0) {
        setSelectedFeature(null);
        setError('No uploaded GeoJSON feature was found at this location.');
        return;
      }
      setError('');
      setSelectedFeature(readableFeature(features[0], 0));
    });

    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || appliedBasemap.current === basemap) return;
    appliedBasemap.current = basemap;
    map.setStyle(basemaps[basemap].style);
    map.once('style.load', () => {
      basemapLayerIds.current = (map.getStyle().layers ?? []).map((layer) => layer.id);
      const settings = mapSettingsRef.current;
      applyBasemapState(map, basemapLayerIds.current, settings.basemapVisible, settings.basemapOpacity);
      syncDataLayers(map, collectionRef.current, measurementPointsRef.current, {
        visible: settings.dataVisible,
        opacity: settings.dataOpacity,
      });
    });
  }, [basemap]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map?.isStyleLoaded()) return;
    const settings = mapSettingsRef.current;
    applyBasemapState(map, basemapLayerIds.current, settings.basemapVisible, settings.basemapOpacity);
    syncDataLayers(map, collectionRef.current, measurementPointsRef.current, {
      visible: settings.dataVisible,
      opacity: settings.dataOpacity,
    });
  }, [basemapVisible, basemapOpacity, dataVisible, dataOpacity, collection, measurementPoints]);

  useEffect(() => {
    if (!project || !mapRef.current) return;
    const { west, south, east, north } = project.extent;
    mapRef.current.fitBounds([[west, south], [east, north]], { padding: 70, maxZoom: 12, duration: 600 });
  }, [project]);

  const handleGeoJSONFile = (file: File) => {
    if (file.size > MAX_GEOJSON_FILE_BYTES) {
      setError('GeoJSON files must be 10 MB or smaller.');
      return;
    }

    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result !== 'string') {
        setError('The selected GeoJSON file could not be read as text.');
        return;
      }
      try {
        const nextCollection = parseGeoJSON(reader.result);
        setCollection(nextCollection);
        collectionRef.current = nextCollection;
        setFileName(file.name);
        setError('');
        setSelectedFeature(null);
        const bounds = getGeoJSONBounds(nextCollection);
        const map = mapRef.current;
        if (bounds && map?.isStyleLoaded()) {
          const [[west, south], [east, north]] = bounds;
          if (west === east && south === north) map.flyTo({ center: [west, south], zoom: 12 });
          else map.fitBounds(bounds, { padding: 70, maxZoom: 12, duration: 600 });
        }
      } catch (caught) {
        setError(caught instanceof Error ? caught.message : 'The GeoJSON file could not be displayed.');
      }
    };
    reader.onerror = () => setError('The selected GeoJSON file could not be read.');

    try {
      reader.readAsText(file);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'The selected GeoJSON file could not be read.');
    }
  };

  const toggleTool = (nextTool: Exclude<MapTool, null>) => {
    setError('');
    setSelectedFeature(null);
    if (nextTool === 'measure') {
      measurementPointsRef.current = [];
      setMeasurementPoints([]);
    }
    setTool((current) => current === nextTool ? null : nextTool);
  };

  const clearMeasurement = () => {
    measurementPointsRef.current = [];
    setMeasurementPoints([]);
    setTool(null);
  };

  const resetMapView = () => {
    const map = mapRef.current;
    if (!map) return;
    if (project) {
      const { west, south, east, north } = project.extent;
      map.fitBounds([[west, south], [east, north]], { padding: 70, maxZoom: 12 });
    } else {
      map.flyTo({ center: [72.8777, 19.0760], zoom: 7.2 });
    }
  };

  const measurementDistance = getDistanceKilometers(measurementPoints);

  return (
    <Paper className="glass" sx={{ p: 0, borderRadius: 2, overflow: 'hidden' }}>
      <Stack direction="row" alignItems="center" justifyContent="space-between" sx={{ px: 2, py: 1.25, borderBottom: '1px solid', borderColor: 'divider' }}>
        <Box>
          <Typography fontWeight={650}>GIS Visualizer{project ? ` · ${project.name}` : ''}</Typography>
          <Typography variant="caption" color="text.secondary">
            Local GeoJSON display · no server upload or scientific processing
          </Typography>
        </Box>
        <Chip label="2D" size="small" variant="outlined" sx={{ borderRadius: 1 }} />
      </Stack>
      <Box sx={{ position: 'relative', height: { xs: 420, md: 'calc(100vh - 205px)', minHeight: 520 }, maxHeight: 760, bgcolor: '#080D14' }}>
        <Box ref={container} sx={{ position: 'absolute', inset: 0 }} />
        <input
          ref={fileInput}
          type="file"
          accept=".geojson,.json,application/geo+json,application/json"
          aria-label="Choose a GeoJSON file"
          hidden
          onChange={(event) => {
            const file = event.currentTarget.files?.[0];
            event.currentTarget.value = '';
            if (file) handleGeoJSONFile(file);
          }}
        />

        <Paper elevation={0} sx={{ position: 'absolute', top: 12, left: 12, zIndex: 2, p: 0.75, display: 'flex', flexWrap: 'wrap', gap: 0.5, border: '1px solid', borderColor: 'divider', bgcolor: 'rgba(11,21,34,.94)' }}>
          <Tooltip title={tool === 'select' ? 'Stop selecting features' : 'Select GeoJSON features'}>
            <span>
              <IconButton
                size="small"
                aria-label={tool === 'select' ? 'Stop selecting features' : 'Select features'}
                aria-pressed={tool === 'select'}
                disabled={!collection}
                onClick={() => toggleTool('select')}
              >
                <Crosshair size={17} />
              </IconButton>
            </span>
          </Tooltip>
          <Tooltip title={tool === 'measure' ? 'Stop measuring' : 'Measure distance'}>
            <IconButton
              size="small"
              aria-label={tool === 'measure' ? 'Stop measuring' : 'Measure distance'}
              aria-pressed={tool === 'measure'}
              onClick={() => toggleTool('measure')}
            >
              <Ruler size={17} />
            </IconButton>
          </Tooltip>
          <Tooltip title={project ? 'Reset to project extent' : 'Reset to Mumbai'}>
            <IconButton size="small" aria-label="Reset map view" onClick={resetMapView}>
              <Compass size={17} />
            </IconButton>
          </Tooltip>
          <Tooltip title="Choose local GeoJSON">
            <IconButton size="small" aria-label="Upload GeoJSON" onClick={() => fileInput.current?.click()}>
              <Upload size={17} />
            </IconButton>
          </Tooltip>
          <Tooltip title={layersOpen ? 'Hide layer panel' : 'Show layer panel'}>
            <IconButton size="small" aria-label="Toggle layer panel" onClick={() => setLayersOpen((open) => !open)}>
              <Layers3 size={17} />
            </IconButton>
          </Tooltip>
        </Paper>

        <Paper elevation={0} sx={{ position: 'absolute', top: 12, right: 12, zIndex: 2, px: 1, py: 0.5, display: 'flex', alignItems: 'center', gap: 1, border: '1px solid', borderColor: 'divider', bgcolor: 'rgba(11,21,34,.94)' }}>
          <MapIcon size={15} color="#73D4C4" />
          <Select
            size="small"
            value={basemap}
            aria-label="Basemap"
            onChange={(event) => {
              const value = event.target.value;
              if (isBasemapId(value)) setBasemap(value);
            }}
            sx={{ height: 34, minWidth: 118, '& fieldset': { border: 0 } }}
          >
            {Object.entries(basemaps).map(([id, item]) => (
              <MenuItem key={id} value={id}>{item.label}</MenuItem>
            ))}
          </Select>
        </Paper>

        {error && (
          <Alert severity="error" onClose={() => setError('')} sx={{ position: 'absolute', top: 62, left: 12, zIndex: 4, maxWidth: { xs: 'calc(100% - 24px)', sm: 420 } }}>
            {error}
          </Alert>
        )}

        {layersOpen && (
          <Paper elevation={0} sx={{ position: 'absolute', top: 62, right: 12, zIndex: 3, width: { xs: 220, sm: 260 }, p: 1.25, border: '1px solid', borderColor: 'divider', bgcolor: 'rgba(11,21,34,.96)' }}>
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
                {basemapVisible ? <Eye size={16} /> : <EyeOff size={16} />}
              </IconButton>
              <Box sx={{ flex: 1 }}>
                <Typography variant="body2">Basemap</Typography>
                <Typography variant="caption" color="text.secondary">{basemaps[basemap].label}</Typography>
              </Box>
              <Typography variant="caption" color="text.secondary">{basemapOpacity}%</Typography>
            </Stack>
            <Slider
              size="small"
              value={basemapOpacity}
              aria-label="Basemap opacity"
              onChange={(_, value) => { if (typeof value === 'number') setBasemapOpacity(value); }}
              sx={{ mt: 1, mx: 0.5, width: 'calc(100% - 8px)' }}
            />
            <Box sx={{ mt: 1.25, pt: 1.25, borderTop: '1px solid', borderColor: 'divider' }}>
              <Stack direction="row" alignItems="center" spacing={1}>
                <IconButton
                  size="small"
                  aria-label={dataVisible ? 'Hide GeoJSON layer' : 'Show GeoJSON layer'}
                  disabled={!collection}
                  onClick={() => setDataVisible((visible) => !visible)}
                  sx={{ border: '1px solid', borderColor: 'divider', color: dataVisible ? 'secondary.main' : 'text.disabled' }}
                >
                  {dataVisible ? <Eye size={16} /> : <EyeOff size={16} />}
                </IconButton>
                <Box sx={{ flex: 1, minWidth: 0 }}>
                  <Typography variant="body2">Local GeoJSON</Typography>
                  <Typography variant="caption" color="text.secondary" noWrap>
                    {fileName || 'No local dataset loaded'}
                  </Typography>
                </Box>
                {collection && (
                  <Typography variant="caption" color="text.secondary">
                    {collection.features.length}
                  </Typography>
                )}
              </Stack>
              <Slider
                size="small"
                value={dataOpacity}
                aria-label="GeoJSON layer opacity"
                disabled={!collection}
                onChange={(_, value) => { if (typeof value === 'number') setDataOpacity(value); }}
                sx={{ mt: 1, mx: 0.5, width: 'calc(100% - 8px)' }}
              />
              {selectedFeature && (
                <Box sx={{ mt: 0.5, pt: 1, borderTop: '1px solid', borderColor: 'divider' }}>
                  <Typography variant="caption" color="secondary.main">{selectedFeature.label}</Typography>
                  {selectedFeature.properties.length === 0
                    ? <Typography variant="caption" display="block" color="text.secondary">No properties</Typography>
                    : selectedFeature.properties.map(([key, value], index) => (
                        <Typography key={`${index}-${key}`} variant="caption" display="block" color="text.secondary" sx={{ overflowWrap: 'anywhere' }}>
                          {key}: {value}
                        </Typography>
                      ))}
                </Box>
              )}
            </Box>
          </Paper>
        )}

        {(tool === 'measure' || measurementPoints.length > 0) && (
          <Paper elevation={0} sx={{ position: 'absolute', left: 12, bottom: 56, zIndex: 2, px: 1.25, py: 0.5, display: 'flex', alignItems: 'center', gap: 1, border: '1px solid', borderColor: 'divider', bgcolor: 'rgba(11,21,34,.94)' }}>
            <Typography variant="caption" color="text.secondary">
              {measurementPoints.length < 2 ? 'Click map to add measurement points' : `Measured distance · ${measurementDistance.toFixed(2)} km`}
            </Typography>
            <IconButton size="small" aria-label="Clear measurement" onClick={clearMeasurement}>
              <X size={14} />
            </IconButton>
          </Paper>
        )}

        <Paper elevation={0} sx={{ position: 'absolute', left: 12, bottom: 12, zIndex: 2, px: 1.25, py: 0.75, border: '1px solid', borderColor: 'divider', bgcolor: 'rgba(11,21,34,.94)' }}>
          <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 0.25 }}>CURSOR · WGS 84</Typography>
          <Typography variant="caption" sx={{ fontFamily: 'monospace' }}>{coordinate}</Typography>
        </Paper>
      </Box>
      <Box sx={{ px: 1.5, py: 0.75, display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 1 }}>
        <Typography variant="caption" color="text.secondary">
          {collection ? `${fileName} · ${collection.features.length} GeoJSON features` : 'Choose a local .geojson or .json FeatureCollection (max 10 MB)'}
        </Typography>
        <Button size="small" startIcon={<Upload size={15} />} onClick={() => fileInput.current?.click()}>
          Load GeoJSON
        </Button>
      </Box>
    </Paper>
  );
}
