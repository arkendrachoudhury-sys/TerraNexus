import { createTheme } from '@mui/material/styles';

export const terraNexusTokens = {
  surfaces: {
    canvas: '#09111F',
    sidebar: '#0D1829',
    panel: '#101E31',
    panelRaised: '#14243A',
  },
  borders: {
    subtle: 'rgba(183, 207, 240, 0.10)',
    strong: 'rgba(183, 207, 240, 0.18)',
  },
  accents: {
    cyan: '#58C7D8',
    teal: '#73D4C4',
  },
} as const;

export const theme = createTheme({
  palette: {
    mode: 'dark',
    primary: { main: '#78AFFF' },
    secondary: { main: '#7DE0D0' },
    background: { default: terraNexusTokens.surfaces.canvas, paper: terraNexusTokens.surfaces.panel },
    text: { primary: '#EDF4FC', secondary: '#95A6BC', disabled: '#64748B' },
    divider: terraNexusTokens.borders.subtle,
    success: { main: '#62D3A3' },
    warning: { main: '#F2BE66' },
    error: { main: '#F47A7A' },
  },
  shape: { borderRadius: 12 },
  typography: {
    fontFamily: 'Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
    h4: { fontWeight: 650, letterSpacing: '-0.035em' },
    h5: { fontWeight: 620, letterSpacing: '-0.025em' },
    h6: { fontWeight: 650, letterSpacing: '-0.015em' },
    button: { fontWeight: 650 },
  },
  components: {
    MuiPaper: { styleOverrides: { root: { backgroundImage: 'none' } } },
    MuiButton: {
      styleOverrides: {
        root: { textTransform: 'none', borderRadius: 9, boxShadow: 'none' },
        containedPrimary: { color: '#07111F' },
      },
    },
    MuiAppBar: { styleOverrides: { root: { backgroundImage: 'none' } } },
    MuiTooltip: { styleOverrides: { tooltip: { backgroundColor: '#1A2B43', border: `1px solid ${terraNexusTokens.borders.strong}` } } },
    MuiListItemButton: {
      styleOverrides: {
        root: {
          transition: 'background-color 160ms ease, color 160ms ease',
          '&.Mui-selected': { backgroundColor: 'rgba(120, 175, 255, 0.12)' },
        },
      },
    },
  },
});
