import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import OpenEOProviderWorkspace from './OpenEOProviderWorkspace';
import type { OpenEOProvider } from './openeo';

afterEach(() => {
  cleanup();
  sessionStorage.removeItem('terranexus_access_token');
  vi.restoreAllMocks();
});

function provider(
  status: OpenEOProvider['connection_status'] = 'unverified',
): OpenEOProvider {
  return {
    id: 'provider-1',
    name: 'Research backend',
    backend_url: 'https://openeo.example',
    api_base_url: 'https://openeo.example/api/v1',
    api_version: '1.3.0',
    authentication_method: 'basic',
    connection_status: status,
    production: true,
    capabilities_json: { operations: {} },
    oidc_providers_json: [],
    oidc_provider_id: null,
    last_verified_at: status === 'verified' ? '2026-01-01T00:00:00Z' : null,
    last_error_code: null,
  };
}

function response(body: unknown, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  };
}

describe('openEO provider credentials UI', () => {
  it('does not claim provider authentication without a TerraNexus token', async () => {
    vi.stubGlobal('fetch', vi.fn());
    render(<OpenEOProviderWorkspace onAddRasterLayer={vi.fn()} />);

    expect(await screen.findByText(/A TerraNexus access token is required/)).toBeInTheDocument();
    expect(screen.queryByText(/connection verified/)).not.toBeInTheDocument();
    expect(fetch).not.toHaveBeenCalled();
  });

  it('clears saved passwords and distinguishes unverified from verified credentials', async () => {
    sessionStorage.setItem('terranexus_access_token', 'terra-test-token');
    let savedProvider = provider();
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith('/providers') && (!init?.method || init.method === 'GET')) {
        return response([]);
      }
      if (url.endsWith('/providers') && init?.method === 'POST') {
        savedProvider = provider();
        return response(savedProvider, 201);
      }
      if (url.endsWith('/providers/provider-1/verify')) {
        savedProvider = provider('verified');
        return response(savedProvider);
      }
      return response({ detail: 'Unexpected test request' }, 404);
    });
    vi.stubGlobal('fetch', fetchMock);
    render(<OpenEOProviderWorkspace onAddRasterLayer={vi.fn()} />);

    fireEvent.click(await screen.findByRole('button', { name: 'Add openEO backend' }));
    fireEvent.change(screen.getByLabelText('Provider name'), {
      target: { value: 'Research backend' },
    });
    fireEvent.change(screen.getByLabelText('Backend URL'), {
      target: { value: 'https://openeo.example' },
    });
    expect(screen.getByLabelText('Provider name')).toHaveValue('Research backend');
    expect(screen.getByLabelText('Backend URL')).toHaveValue('https://openeo.example');
    fireEvent.mouseDown(screen.getByRole('combobox', { name: 'Authentication method' }));
    fireEvent.click(await screen.findByRole('option', { name: /HTTP Basic/ }));
    fireEvent.change(screen.getByLabelText('Username'), { target: { value: 'researcher' } });
    fireEvent.change(screen.getByLabelText('Password'), {
      target: { value: 'temporary-provider-secret' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Save provider' }));

    expect(await screen.findByText(/saved, not verified/)).toBeInTheDocument();
    expect(screen.queryByText('temporary-provider-secret')).not.toBeInTheDocument();
    const saveRequest = fetchMock.mock.calls.find(([, init]) => init?.method === 'POST');
    expect(JSON.parse(String(saveRequest?.[1]?.body))).toMatchObject({
      authentication_method: 'basic',
      password: 'temporary-provider-secret',
    });

    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    fireEvent.click(screen.getByRole('button', { name: 'Add openEO backend' }));
    expect(screen.getByLabelText('Password')).toHaveValue('');
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    fireEvent.click(screen.getByRole('button', { name: 'Test connection' }));
    await waitFor(() => expect(screen.getByText(/connection verified/)).toBeInTheDocument());
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/providers/provider-1/verify'),
      expect.objectContaining({ method: 'POST' }),
    );
    expect(savedProvider.connection_status).toBe('verified');
  });
});
