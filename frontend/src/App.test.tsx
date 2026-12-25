import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { ThemeProvider } from '@mui/material';
import App from './App';
import { theme } from './theme';

vi.mock('./components/MapWorkspace', () => ({
  default: () => <div aria-label="Map workspace preview" />,
}));

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe('TerraNexus application shell', () => {
  it('renders the dashboard and reports a healthy API', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ status: 'ok', service: 'terranexus-api' }),
    }));

    render(
      <ThemeProvider theme={theme}>
        <App />
      </ThemeProvider>,
    );

    expect(screen.getByText('Earth intelligence, connected.')).toBeInTheDocument();
    expect(await screen.findByLabelText('Map workspace preview')).toBeInTheDocument();
    await waitFor(() => expect(screen.getByText('API ONLINE')).toBeInTheDocument());
  });

  it('renders an explicit offline API state', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('network unavailable')));

    render(
      <ThemeProvider theme={theme}>
        <App />
      </ThemeProvider>,
    );

    await waitFor(() => expect(screen.getByText('API OFFLINE')).toBeInTheDocument());
  });

  it('supports navigation to a reserved workspace with an explicit status', () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ status: 'ok', service: 'terranexus-api' }),
    }));

    render(
      <ThemeProvider theme={theme}>
        <App />
      </ThemeProvider>,
    );

    fireEvent.click(screen.getByRole('button', { name: 'Climate Intelligence' }));

    expect(screen.getByText('501 · NOT IMPLEMENTED')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Climate Intelligence' })).toBeInTheDocument();
  });

  it('opens the 2D GIS workspace from overview navigation', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ status: 'ok', service: 'terranexus-api' }),
    }));

    render(
      <ThemeProvider theme={theme}>
        <App />
      </ThemeProvider>,
    );

    fireEvent.click(screen.getByRole('button', { name: 'Open GIS workspace' }));
    expect(await screen.findByLabelText('Map workspace preview')).toBeInTheDocument();
  });

  it('opens the GIS Project Maker from research project navigation', () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ status: 'ok', service: 'terranexus-api' }),
    }));

    render(
      <ThemeProvider theme={theme}>
        <App />
      </ThemeProvider>,
    );

    fireEvent.click(screen.getByRole('button', { name: 'Research Projects' }));
    expect(screen.getByRole('heading', { name: 'GIS Project Maker' })).toBeInTheDocument();
  });
});
