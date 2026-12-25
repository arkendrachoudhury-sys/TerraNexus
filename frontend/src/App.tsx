import { Suspense, lazy, useEffect, useState } from 'react';
import {
  AppBar, Box, Chip, Drawer, IconButton, InputAdornment, List, ListItemButton,
  ListItemIcon, ListItemText, TextField, Toolbar, Tooltip, Typography,
  Card, CardContent, Stack, Button, Divider,
} from '@mui/material';
import {
  Building2, ChevronLeft, ChevronRight, Database, Flame, FolderOpen,
  Globe2, Layers3, LayoutDashboard, Menu, Search, Settings, Sprout,
  Workflow, Zap, Satellite, Waves, Landmark,
} from 'lucide-react';
import MapWorkspace from './components/MapWorkspace';
import ApiKeySettings from './features/settings/api-keys/ApiKeySettings';
import type { OpenEORasterLayer } from './features/openeo/openeo';

const OpenEOProviderWorkspace = lazy(() => import('./features/openeo/OpenEOProviderWorkspace'));

const expandedDrawerWidth = 252;
const collapsedDrawerWidth = 76;

const navSections = [
  {
    label: 'WORKSPACE',
    items: [
      { label: 'Overview', icon: <LayoutDashboard size={18} /> },
      { label: '2D GIS Workspace', icon: <Globe2 size={18} /> },
      { label: '3D Earth Explorer', icon: <Globe2 size={18} /> },
    ],
  },
  {
    label: 'INTELLIGENCE',
    items: [
      { label: 'Satellite Imagery', icon: <Satellite size={18} /> },
      { label: 'Environmental Monitoring', icon: <Layers3 size={18} /> },
      { label: 'Climate Intelligence', icon: <Flame size={18} /> },
      { label: 'Hydrology & Flood Analysis', icon: <Waves size={18} /> },
      { label: 'Land Use / Land Cover', icon: <Landmark size={18} /> },
      { label: 'Agricultural Monitoring', icon: <Sprout size={18} /> },
      { label: 'Urban Intelligence', icon: <Building2 size={18} /> },
    ],
  },
  {
    label: 'MANAGE',
    items: [
      { label: 'Data Catalogue', icon: <Database size={18} /> },
      { label: 'Research Projects', icon: <FolderOpen size={18} /> },
      { label: 'Processing Jobs', icon: <Workflow size={18} /> },
      { label: 'Settings', icon: <Settings size={18} /> },
    ],
  },
] as const;

const implementedViews = new Set(['Overview', '2D GIS Workspace', 'Data Catalogue', 'Settings']);

export default function App() {
  const [selected, setSelected] = useState('Overview');
  const [mobileOpen, setMobileOpen] = useState(false);
  const [desktopCollapsed, setDesktopCollapsed] = useState(false);
  const [apiStatus, setApiStatus] = useState<'checking' | 'online' | 'offline'>('checking');
  const [openeoRasterLayers, setOpeneoRasterLayers] = useState<OpenEORasterLayer[]>([]);
  const drawerWidth = desktopCollapsed ? collapsedDrawerWidth : expandedDrawerWidth;

  const addOpenEORasterLayer = (layer: OpenEORasterLayer) => {
    setOpeneoRasterLayers((current) => [
      ...current.filter((item) => item.id !== layer.id),
      { ...layer, visible: true },
    ]);
  };
  const toggleOpenEORasterLayer = (layerId: string) => {
    setOpeneoRasterLayers((current) => current.map((layer) => (
      layer.id === layerId ? { ...layer, visible: !layer.visible } : layer
    )));
  };
  const removeOpenEORasterLayer = (layerId: string) => {
    setOpeneoRasterLayers((current) => current.filter((layer) => layer.id !== layerId));
  };

  useEffect(() => {
    const controller = new AbortController();
    fetch(`${import.meta.env.VITE_API_URL ?? ''}/health`, {
      signal: controller.signal,
    })
      .then((response) => {
        if (!response.ok) throw new Error(`API returned ${response.status}`);
        return response.json();
      })
      .then((body: { status?: string }) => setApiStatus(body.status === 'ok' ? 'online' : 'offline'))
      .catch(() => setApiStatus('offline'));
    return () => controller.abort();
  }, []);

  const sidebar = (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column', p: desktopCollapsed ? 1 : 1.5 }}>
      <Stack direction="row" spacing={1.2} alignItems="center" sx={{ px: desktopCollapsed ? 0.5 : 0.75, py: 1.5, minHeight: 64 }}>
        <Box sx={{ flexShrink: 0, width: 38, height: 38, borderRadius: 2.5, display: 'grid', placeItems: 'center', bgcolor: 'rgba(120,175,255,.14)', color: 'primary.main' }}>
          <Globe2 size={21} />
        </Box>
        {!desktopCollapsed && <Box sx={{ minWidth: 0 }}>
          <Typography fontWeight={750} letterSpacing="-0.04em">TerraNexus</Typography>
          <Typography variant="caption" color="text.secondary">EARTH INTELLIGENCE</Typography>
        </Box>}
      </Stack>
      <Divider sx={{ mb: 1 }} />
      <Box sx={{ flex: 1, overflowY: 'auto', overflowX: 'hidden', scrollbarWidth: 'thin' }}>
        {navSections.map((section) => (
          <Box key={section.label} sx={{ mt: desktopCollapsed ? 1 : 1.5 }}>
            {!desktopCollapsed && (
              <Typography variant="overline" color="text.secondary" sx={{ px: 1.25, mb: 0.25, display: 'block', fontSize: 10 }}>
                {section.label}
              </Typography>
            )}
            <List disablePadding>
              {section.items.map((item) => (
                <Tooltip key={item.label} title={desktopCollapsed ? item.label : ''} placement="right">
                  <ListItemButton
                    selected={selected === item.label}
                    onClick={() => { setSelected(item.label); setMobileOpen(false); }}
                    aria-label={item.label}
                    sx={{
                      minHeight: 44,
                      justifyContent: desktopCollapsed ? 'center' : 'flex-start',
                      px: desktopCollapsed ? 1 : 1.25,
                      borderRadius: 2,
                      mb: 0.35,
                      '&.Mui-selected': {
                        color: 'primary.main',
                        border: '1px solid rgba(120,175,255,.10)',
                        '&:hover': { bgcolor: 'rgba(120,175,255,.16)' },
                      },
                    }}
                  >
                    <ListItemIcon sx={{ minWidth: desktopCollapsed ? 0 : 38, color: selected === item.label ? 'primary.main' : 'text.secondary' }}>
                      {item.icon}
                    </ListItemIcon>
                    {!desktopCollapsed && (
                      <ListItemText
                        primary={item.label}
                        primaryTypographyProps={{ fontSize: 12.5, fontWeight: selected === item.label ? 650 : 500, noWrap: true }}
                      />
                    )}
                  </ListItemButton>
                </Tooltip>
              ))}
            </List>
          </Box>
        ))}
      </Box>
      <Tooltip title={desktopCollapsed ? 'Expand sidebar' : 'Collapse sidebar'} placement="right">
        <IconButton
          onClick={() => setDesktopCollapsed((value) => !value)}
          aria-label={desktopCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          sx={{ display: { xs: 'none', md: 'flex' }, alignSelf: desktopCollapsed ? 'center' : 'flex-end', mt: 1, border: '1px solid', borderColor: 'divider' }}
        >
          {desktopCollapsed ? <ChevronRight size={18} /> : <ChevronLeft size={18} />}
        </IconButton>
      </Tooltip>
    </Box>
  );

  return (
    <Box sx={{ minHeight: '100vh' }}>
      <AppBar
        position="fixed"
        elevation={0}
        sx={{
          ml: { md: `${drawerWidth}px` },
          width: { md: `calc(100% - ${drawerWidth}px)` },
          bgcolor: 'rgba(9,17,31,.96)',
          borderBottom: '1px solid',
          borderColor: 'divider',
          transition: 'width 180ms ease, margin 180ms ease',
        }}
      >
        <Toolbar sx={{ minHeight: '68px !important', gap: 1.5 }}>
          <IconButton onClick={() => { setDesktopCollapsed(false); setMobileOpen(true); }} aria-label="Open navigation" sx={{ display: { md: 'none' } }}>
            <Menu size={20} />
          </IconButton>
          <TextField
            size="small"
            placeholder="Search datasets, projects, places..."
            aria-label="Global search"
            sx={{ maxWidth: 480, width: { xs: '100%', sm: '42%' } }}
            slotProps={{
              input: {
                startAdornment: (
                  <InputAdornment position="start"><Search size={18} color="#95A6BC" /></InputAdornment>
                ),
              },
            }}
          />
          <Box sx={{ flex: 1 }} />
          <Chip
            size="small"
            label={apiStatus === 'online' ? 'API ONLINE' : apiStatus === 'offline' ? 'API OFFLINE' : 'CHECKING API'}
            color={apiStatus === 'online' ? 'success' : apiStatus === 'offline' ? 'warning' : 'default'}
            variant="outlined"
          />
        </Toolbar>
      </AppBar>
      <Box component="nav" sx={{ width: { md: drawerWidth }, flexShrink: { md: 0 } }}>
        <Drawer variant="temporary" open={mobileOpen} onClose={() => setMobileOpen(false)} ModalProps={{ keepMounted: true }} sx={{ display: { xs: 'block', md: 'none' }, '& .MuiDrawer-paper': { width: expandedDrawerWidth, bgcolor: '#0D1829', borderRight: '1px solid rgba(183,207,240,.12)' } }}>{sidebar}</Drawer>
        <Drawer variant="permanent" open sx={{ display: { xs: 'none', md: 'block' }, '& .MuiDrawer-paper': { width: drawerWidth, bgcolor: '#0D1829', borderRight: '1px solid rgba(183,207,240,.10)', transition: 'width 180ms ease' } }}>{sidebar}</Drawer>
      </Box>
      <Box component="main" sx={{ ml: { md: `${drawerWidth}px` }, p: { xs: 2, md: 3 }, pt: { xs: 11, md: 10.5 }, minHeight: '100vh', transition: 'margin 180ms ease' }}>
        {selected === 'Overview' && (
          <>
        <Stack direction={{ xs: 'column', sm: 'row' }} justifyContent="space-between" alignItems={{ sm: 'center' }} spacing={2} sx={{ mb: 3 }}>
          <Box>
            <Typography variant="h4">Earth intelligence, connected.</Typography>
            <Typography color="text.secondary" sx={{ mt: .7 }}>Map-first workspace for geospatial datasets and environmental applications.</Typography>
          </Box>
          <Button variant="contained" disableElevation onClick={() => setSelected('2D GIS Workspace')}>Open GIS workspace</Button>
        </Stack>
        <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: 'repeat(3, 1fr)' }, gap: 2, mb: 2 }}>
          {[['Data catalogue','Connect STAC and user datasets'],['Analysis jobs','Track reproducible processing'],['Research projects','Organize study areas and outputs']].map(([title, desc]) => (
            <Card key={title} sx={{ bgcolor: '#101E31', border: '1px solid', borderColor: 'divider', boxShadow: 'none', borderRadius: 2 }}><CardContent sx={{ p: 2.25 }}><Typography color="text.secondary" variant="caption">{title.toUpperCase()}</Typography><Typography variant="h6" sx={{ mt: 1, fontSize: 17 }}>{title}</Typography><Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>{desc}</Typography></CardContent></Card>
          ))}
        </Box>
        <MapWorkspace
          rasterLayers={openeoRasterLayers}
          onToggleRasterLayer={toggleOpenEORasterLayer}
          onRemoveRasterLayer={removeOpenEORasterLayer}
        />
        <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 2 }}>Starter interface. No live imagery or scientific results are implied by this screen.</Typography>
          </>
        )}
        {selected === '2D GIS Workspace' && (
          <Box sx={{ height: 'calc(100vh - 116px)', minHeight: 560 }}>
            <MapWorkspace
              rasterLayers={openeoRasterLayers}
              onToggleRasterLayer={toggleOpenEORasterLayer}
              onRemoveRasterLayer={removeOpenEORasterLayer}
            />
          </Box>
        )}
        {selected === 'Data Catalogue' && (
          <Suspense fallback={<Typography color="text.secondary">Loading provider workspace...</Typography>}>
            <OpenEOProviderWorkspace onAddRasterLayer={addOpenEORasterLayer} />
          </Suspense>
        )}
        {selected === 'Settings' && (
          <ApiKeySettings />
        )}
        {!implementedViews.has(selected) && (
          <Card className="glass" sx={{ maxWidth: 760 }}>
            <CardContent sx={{ p: { xs: 3, md: 4 } }}>
              <Chip label="501 · NOT IMPLEMENTED" size="small" color="warning" variant="outlined" />
              <Typography variant="h5" sx={{ mt: 2 }}>{selected}</Typography>
              <Typography color="text.secondary" sx={{ mt: 1 }}>
                This workspace is reserved for the next implementation milestone. No analysis data or scientific results are implied.
              </Typography>
              <Button variant="outlined" startIcon={<Zap size={16} />} sx={{ mt: 3 }} onClick={() => setSelected('Overview')}>
                Return to overview
              </Button>
            </CardContent>
          </Card>
        )}
      </Box>
    </Box>
  );
}
