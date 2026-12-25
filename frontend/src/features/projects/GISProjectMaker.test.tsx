import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { ThemeProvider } from '@mui/material';
import { theme } from '../../theme';
import GISProjectMaker from './GISProjectMaker';

describe('GIS Project Maker', () => {
  const values = new Map<string, string>();

  beforeEach(() => {
    values.clear();
    Object.defineProperty(window, 'localStorage', {
      configurable: true,
      value: {
        getItem: (key: string) => values.get(key) ?? null,
        setItem: (key: string, value: string) => values.set(key, value),
      },
    });
  });

  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it('creates a browser-local project with a validated extent and opens it', () => {
    const onOpenProject = vi.fn();
    render(
      <ThemeProvider theme={theme}>
        <GISProjectMaker onOpenProject={onOpenProject} />
      </ThemeProvider>,
    );

    fireEvent.change(screen.getByLabelText(/Project name/), { target: { value: 'Coastal study' } });
    fireEvent.change(screen.getByLabelText(/West longitude/), { target: { value: '72' } });
    fireEvent.change(screen.getByLabelText(/South latitude/), { target: { value: '18' } });
    fireEvent.change(screen.getByLabelText(/East longitude/), { target: { value: '74' } });
    fireEvent.change(screen.getByLabelText(/North latitude/), { target: { value: '20' } });
    fireEvent.click(screen.getByRole('button', { name: 'Create GIS project' }));

    expect(screen.getByText('Browser projects (1)')).toBeInTheDocument();
    expect(JSON.parse(window.localStorage.getItem('terranexus_gis_projects') ?? '[]')).toMatchObject([
      { name: 'Coastal study', extent: { west: 72, south: 18, east: 74, north: 20 } },
    ]);

    fireEvent.click(screen.getByRole('button', { name: 'Open in GIS workspace' }));
    expect(onOpenProject).toHaveBeenCalledWith(expect.objectContaining({ name: 'Coastal study' }));
  });

  it('shows an extent validation error without saving an invalid project', () => {
    render(
      <ThemeProvider theme={theme}>
        <GISProjectMaker onOpenProject={vi.fn()} />
      </ThemeProvider>,
    );

    fireEvent.change(screen.getByLabelText(/Project name/), { target: { value: 'Bad extent' } });
    fireEvent.change(screen.getByLabelText(/West longitude/), { target: { value: '74' } });
    fireEvent.change(screen.getByLabelText(/South latitude/), { target: { value: '18' } });
    fireEvent.change(screen.getByLabelText(/East longitude/), { target: { value: '72' } });
    fireEvent.change(screen.getByLabelText(/North latitude/), { target: { value: '20' } });
    fireEvent.click(screen.getByRole('button', { name: 'Create GIS project' }));

    expect(screen.getByRole('alert')).toHaveTextContent('West must be less than east');
    expect(window.localStorage.getItem('terranexus_gis_projects')).toBeNull();
  });
});
