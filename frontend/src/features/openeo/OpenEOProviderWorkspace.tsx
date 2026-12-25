import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Checkbox,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControlLabel,
  MenuItem,
  Paper,
  Select,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import {
  OpenEOLink,
  OpenEOProvider,
  OpenEORasterLayer,
  OpenEOService,
  xyzTileTemplate,
} from './openeo';

type Props = {
  onAddRasterLayer: (layer: OpenEORasterLayer) => void;
};

type Collection = {
  id: string;
  title?: string;
  description?: string;
  license?: string;
  links?: OpenEOLink[];
};

type Process = {
  id: string;
  summary?: string;
  description?: string;
  parameters?: Array<{ name: string; description?: string }>;
  links?: OpenEOLink[];
};

type BatchJob = {
  id: string;
  title?: string;
  status?: string;
  created?: string;
};

type ValidationResponse = {
  errors: Array<{ code?: string; message?: string; [key: string]: unknown }>;
};

type CreatedResource = {
  id: string;
  status_url: string;
};

const API_URL = import.meta.env.VITE_API_URL ?? '';

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = sessionStorage.getItem('terranexus_access_token');
  if (!token) {
    throw new Error('A TerraNexus access token is required. Sign-in integration is not configured.');
  }
  const headers = new Headers(init.headers);
  headers.set('Authorization', `Bearer ${token}`);
  if (init.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const response = await fetch(`${API_URL}/api/v1/openeo/${path}`, { ...init, headers });
  if (response.status === 204) return undefined as T;
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = typeof body === 'object' && body !== null && 'detail' in body
      ? String(body.detail)
      : `openEO request failed (${response.status})`;
    throw new Error(detail);
  }
  return body as T;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

function ResourceLinks({ links }: { links?: OpenEOLink[] }) {
  if (!links?.length) return null;
  return (
    <Stack spacing={0.75} sx={{ mt: 1 }}>
      {links.map((link, index) => (
        <Box key={`${link.rel}-${index}`}>
          {link.safe_href ? (
            <Typography
              component="a"
              href={link.safe_href}
              target="_blank"
              rel="noopener noreferrer"
              variant="body2"
              sx={{ color: 'primary.light', textDecoration: 'none' }}
            >
              {link.title || link.rel}
            </Typography>
          ) : (
            <Typography variant="body2" color="text.secondary">
              {link.title || link.rel}
            </Typography>
          )}
          <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
            {link.rel}{link.type ? ` · ${link.type}` : ''}
          </Typography>
        </Box>
      ))}
    </Stack>
  );
}

function JsonPanel({ title, value }: { title: string; value: unknown }) {
  return (
    <Paper variant="outlined" sx={{ p: 1.5, mt: 1, maxHeight: 280, overflow: 'auto' }}>
      <Typography variant="subtitle2" sx={{ mb: 1 }}>{title}</Typography>
      <Box
        component="pre"
        sx={{ m: 0, whiteSpace: 'pre-wrap', overflowWrap: 'anywhere', fontSize: 12 }}
      >
        {JSON.stringify(value, null, 2)}
      </Box>
    </Paper>
  );
}

export default function OpenEOProviderWorkspace({ onAddRasterLayer }: Props) {
  const [providers, setProviders] = useState<OpenEOProvider[]>([]);
  const [selectedProviderId, setSelectedProviderId] = useState('');
  const [open, setOpen] = useState(false);
  const [name, setName] = useState('');
  const [backendUrl, setBackendUrl] = useState('');
  const [authenticationMethod, setAuthenticationMethod] = useState<'oidc' | 'basic'>('oidc');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [clientId, setClientId] = useState('');
  const [clientSecret, setClientSecret] = useState('');
  const [allowNonProduction, setAllowNonProduction] = useState(false);
  const [oidcProviderSelections, setOidcProviderSelections] = useState<Record<string, string>>({});
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);
  const [collections, setCollections] = useState<Collection[]>([]);
  const [collectionDetails, setCollectionDetails] = useState<unknown>(null);
  const [processes, setProcesses] = useState<Process[]>([]);
  const [jobs, setJobs] = useState<BatchJob[]>([]);
  const [selectedJobId, setSelectedJobId] = useState('');
  const [jobDetails, setJobDetails] = useState<unknown>(null);
  const [jobResults, setJobResults] = useState<unknown>(null);
  const [processId, setProcessId] = useState('');
  const [nodeId, setNodeId] = useState('result');
  const [argumentsText, setArgumentsText] = useState('{}');
  const [graph, setGraph] = useState<Record<string, unknown> | null>(null);
  const [validation, setValidation] = useState<ValidationResponse | null>(null);
  const [serviceTypes, setServiceTypes] = useState<Record<string, unknown>>({});
  const [serviceType, setServiceType] = useState('');
  const [serviceConfiguration, setServiceConfiguration] = useState('{}');
  const [services, setServices] = useState<OpenEOService[]>([]);

  const selectedProvider = useMemo(
    () => providers.find((provider) => provider.id === selectedProviderId) ?? null,
    [providers, selectedProviderId],
  );

  const loadProviders = useCallback(async () => {
    setError('');
    try {
      const result = await request<OpenEOProvider[]>('providers');
      setProviders(result);
      setSelectedProviderId((current) => (
        result.some((provider) => provider.id === current) ? current : result[0]?.id ?? ''
      ));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not load openEO providers');
    }
  }, []);

  useEffect(() => {
    void loadProviders();
  }, [loadProviders]);

  useEffect(() => {
    if (!selectedProvider) {
      setCollections([]);
      setProcesses([]);
      setJobs([]);
      setServices([]);
      setServiceTypes({});
      setValidation(null);
      setGraph(null);
      return;
    }
    setCollections([]);
    setProcesses([]);
    setJobs([]);
    setServices([]);
    setServiceTypes({});
    setValidation(null);
    setGraph(null);
  }, [selectedProvider]);

  const providerRequest = useCallback(
    <T,>(path: string, init?: RequestInit) => request<T>(
      `providers/${selectedProviderId}/${path}`,
      init,
    ),
    [selectedProviderId],
  );

  const saveProvider = async () => {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const payload: Record<string, unknown> = {
        name,
        backend_url: backendUrl,
        authentication_method: authenticationMethod,
        allow_non_production: allowNonProduction,
      };
      if (authenticationMethod === 'basic') {
        payload.username = username;
        payload.password = password;
      } else {
        if (clientId) payload.client_id = clientId;
        if (clientSecret) payload.client_secret = clientSecret;
      }
      const created = await request<OpenEOProvider>('providers', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      setProviders((current) => [created, ...current]);
      setSelectedProviderId(created.id);
      setName('');
      setBackendUrl('');
      setUsername('');
      setPassword('');
      setClientId('');
      setClientSecret('');
      setAllowNonProduction(false);
      setOpen(false);
      setNotice('Provider saved. Credentials are not marked verified until an authentication request succeeds.');
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not save openEO provider');
    } finally {
      setBusy(false);
    }
  };

  const verifyBasic = async (provider: OpenEOProvider) => {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const updated = await request<OpenEOProvider>(`providers/${provider.id}/verify`, {
        method: 'POST',
      });
      setProviders((current) => current.map((item) => item.id === updated.id ? updated : item));
      setNotice('The backend accepted the saved credentials and the collection endpoint responded.');
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Connection verification failed');
      await loadProviders();
    } finally {
      setBusy(false);
    }
  };

  const startOIDC = async (provider: OpenEOProvider) => {
    const popup = window.open('about:blank', 'terranexus-openeo-oidc', 'popup,width=560,height=760');
    if (!popup) {
      setError('Allow pop-ups to continue with the provider OIDC sign-in.');
      return;
    }
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const response = await request<{ authorization_url: string }>(
        `providers/${provider.id}/oidc/authorize`,
        {
          method: 'POST',
          body: JSON.stringify({
            provider_id: oidcProviderSelections[provider.id] || provider.oidc_provider_id,
          }),
        },
      );
      popup.location.href = response.authorization_url;
      setNotice('Complete sign-in in the provider window, then refresh provider status here.');
    } catch (caught) {
      popup.close();
      setError(caught instanceof Error ? caught.message : 'Could not start OIDC sign-in');
    } finally {
      setBusy(false);
    }
  };

  const removeProvider = async (provider: OpenEOProvider) => {
    setBusy(true);
    setError('');
    try {
      await request<void>(`providers/${provider.id}`, { method: 'DELETE' });
      setProviders((current) => current.filter((item) => item.id !== provider.id));
      if (selectedProviderId === provider.id) setSelectedProviderId('');
      setNotice('Provider and its encrypted credentials were removed.');
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not remove provider');
    } finally {
      setBusy(false);
    }
  };

  const loadCollections = async () => {
    setBusy(true);
    setError('');
    try {
      const response = await providerRequest<{ collections?: Collection[] }>('collections');
      setCollections(response.collections ?? []);
      setCollectionDetails(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not discover collections');
    } finally {
      setBusy(false);
    }
  };

  const loadCollectionDetails = async (collectionId: string) => {
    setError('');
    try {
      const response = await providerRequest<unknown>(
        `collections/${encodeURIComponent(collectionId)}`,
      );
      setCollectionDetails(response);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not load collection metadata');
    }
  };

  const loadProcesses = async () => {
    setBusy(true);
    setError('');
    try {
      const response = await providerRequest<{ processes?: Process[] }>('processes');
      const available = response.processes ?? [];
      setProcesses(available);
      setProcessId((current) => (
        available.some((process) => process.id === current) ? current : available[0]?.id ?? ''
      ));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not discover processes');
    } finally {
      setBusy(false);
    }
  };

  const buildProcessGraph = (): Record<string, unknown> => {
    if (!/^[A-Za-z0-9_][A-Za-z0-9_-]{0,63}$/.test(nodeId)) {
      throw new Error('Node identifiers must start with a letter, number, or underscore.');
    }
    const parsedArguments: unknown = JSON.parse(argumentsText);
    if (!isRecord(parsedArguments)) {
      throw new Error('Process arguments must be a JSON object.');
    }
    if (!processId) throw new Error('Discover processes and select one before building a graph.');
    return {
      [nodeId]: {
        process_id: processId,
        arguments: parsedArguments,
        result: true,
      },
    };
  };

  const validateGraph = async () => {
    setError('');
    setNotice('');
    setValidation(null);
    try {
      const nextGraph = buildProcessGraph();
      setGraph(nextGraph);
      const response = await providerRequest<ValidationResponse>('validation', {
        method: 'POST',
        body: JSON.stringify({ process_graph: nextGraph }),
      });
      setValidation(response);
      setNotice(response.errors.length === 0
        ? 'The backend validated this process graph.'
        : 'The backend reported process graph validation errors.');
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Process graph validation failed');
    }
  };

  const createJob = async () => {
    if (!graph || !validation || validation.errors.length > 0) {
      setError('Validate a process graph with no reported errors before creating a batch job.');
      return;
    }
    setBusy(true);
    setError('');
    try {
      const created = await providerRequest<CreatedResource>('jobs', {
        method: 'POST',
        body: JSON.stringify({
          process_graph: graph,
          title: `TerraNexus ${processId || selectedProvider?.name || 'openEO'} job`,
        }),
      });
      setSelectedJobId(created.id);
      setNotice(`Batch job ${created.id} was created. It has not been started.`);
      await loadJobs();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not create batch job');
    } finally {
      setBusy(false);
    }
  };

  const loadJobs = async () => {
    try {
      const response = await providerRequest<{ jobs?: BatchJob[] }>('jobs');
      setJobs(response.jobs ?? []);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not load batch jobs');
    }
  };

  const inspectJob = async (jobId: string) => {
    setSelectedJobId(jobId);
    setJobResults(null);
    setError('');
    try {
      setJobDetails(await providerRequest<unknown>(`jobs/${encodeURIComponent(jobId)}`));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not load job metadata');
    }
  };

  const startJob = async () => {
    if (!selectedJobId) return;
    setBusy(true);
    setError('');
    try {
      await providerRequest(`jobs/${encodeURIComponent(selectedJobId)}/start`, { method: 'POST' });
      setNotice('Processing was requested from the openEO backend; refresh job status to monitor it.');
      await loadJobs();
      await inspectJob(selectedJobId);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not start batch processing');
    } finally {
      setBusy(false);
    }
  };

  const cancelJob = async () => {
    if (!selectedJobId) return;
    setBusy(true);
    setError('');
    try {
      await providerRequest(`jobs/${encodeURIComponent(selectedJobId)}/processing`, {
        method: 'DELETE',
      });
      setNotice('Cancellation was requested from the openEO backend.');
      await loadJobs();
      await inspectJob(selectedJobId);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not cancel batch processing');
    } finally {
      setBusy(false);
    }
  };

  const loadJobResults = async () => {
    if (!selectedJobId) return;
    setError('');
    try {
      setJobResults(
        await providerRequest<unknown>(`jobs/${encodeURIComponent(selectedJobId)}/results`),
      );
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not retrieve job results');
    }
  };

  const loadServiceTypes = async () => {
    setError('');
    try {
      const response = await providerRequest<Record<string, unknown>>('service-types');
      setServiceTypes(response);
      const first = Object.keys(response)[0] ?? '';
      setServiceType((current) => current || first);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not discover service types');
    }
  };

  const loadServices = async () => {
    setError('');
    try {
      const response = await providerRequest<{ services?: OpenEOService[] }>('services');
      setServices(response.services ?? []);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not load published services');
    }
  };

  const createService = async () => {
    if (!graph || !validation || validation.errors.length > 0) {
      setError('Validate a process graph with no reported errors before publishing a service.');
      return;
    }
    let configuration: unknown;
    try {
      configuration = JSON.parse(serviceConfiguration);
    } catch {
      setError('Service configuration must be valid JSON.');
      return;
    }
    if (!isRecord(configuration)) {
      setError('Service configuration must be a JSON object.');
      return;
    }
    setBusy(true);
    setError('');
    try {
      await providerRequest<CreatedResource>('services', {
        method: 'POST',
        body: JSON.stringify({
          process_graph: graph,
          service_type: serviceType,
          title: `TerraNexus ${serviceType} service`,
          configuration,
        }),
      });
      setNotice('The service was published by the openEO backend. Provider terms and costs may apply.');
      await loadServices();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not publish service');
    } finally {
      setBusy(false);
    }
  };

  const addServiceToMap = async (service: OpenEOService) => {
    if (!selectedProvider) return;
    const tiles = xyzTileTemplate(service);
    if (!tiles) {
      setError(
        'This service does not expose a safe HTTPS XYZ tile template. GeoTIFF result downloads are not directly rendered by MapLibre.',
      );
      return;
    }
    onAddRasterLayer({
      id: `${selectedProvider.id}-${service.id}`,
      name: service.title || `${service.type} ${service.id}`,
      tiles,
      visible: true,
    });
    setNotice('The openEO XYZ tile service was added as a data overlay, separate from the basemap.');
  };

  const clearGraphValidation = () => {
    setGraph(null);
    setValidation(null);
  };

  return (
    <Stack spacing={2.25}>
      <Stack direction={{ xs: 'column', sm: 'row' }} justifyContent="space-between" spacing={2}>
        <Box>
          <Typography variant="h4">openEO data providers</Typography>
          <Typography color="text.secondary" sx={{ mt: 0.6 }}>
            Discover openEO collections and processes, submit remote batch jobs, and publish supported raster services.
          </Typography>
        </Box>
        <Stack direction="row" spacing={1} alignItems="flex-start">
          <Button variant="outlined" onClick={() => void loadProviders()} disabled={busy}>
            Refresh providers
          </Button>
          <Button variant="contained" onClick={() => setOpen(true)}>
            Add openEO backend
          </Button>
        </Stack>
      </Stack>

      {error && <Alert severity="error">{error}</Alert>}
      {notice && <Alert severity="info">{notice}</Alert>}
      {!sessionStorage.getItem('terranexus_access_token') && (
        <Alert severity="warning">
          Provider operations require a TerraNexus bearer token with the credential-admin role.
          This frontend does not create or simulate that token.
        </Alert>
      )}

      <Card variant="outlined">
        <CardContent>
          <Stack direction={{ xs: 'column', md: 'row' }} spacing={2} alignItems={{ md: 'center' }}>
            <Box sx={{ flex: 1 }}>
              <Typography variant="h6">Registered openEO backends</Typography>
              <Typography variant="body2" color="text.secondary">
                openEO processing providers are separate from OpenStreetMap or other basemap sources.
              </Typography>
            </Box>
            {providers.length > 0 && (
              <Select
                size="small"
                value={selectedProviderId}
                aria-label="Selected openEO provider"
                onChange={(event) => setSelectedProviderId(event.target.value)}
                sx={{ minWidth: 240 }}
              >
                {providers.map((provider) => (
                  <MenuItem key={provider.id} value={provider.id}>{provider.name}</MenuItem>
                ))}
              </Select>
            )}
          </Stack>
          {providers.length === 0 ? (
            <Typography color="text.secondary" sx={{ mt: 2 }}>
              No openEO backend is registered.
            </Typography>
          ) : (
            <Stack spacing={1.25} sx={{ mt: 2 }}>
              {providers.map((provider) => (
                <Paper key={provider.id} variant="outlined" sx={{ p: 1.5 }}>
                  <Stack
                    direction={{ xs: 'column', lg: 'row' }}
                    spacing={1.5}
                    alignItems={{ lg: 'center' }}
                  >
                    <Box sx={{ flex: 1, minWidth: 0 }}>
                      <Typography fontWeight={700}>{provider.name}</Typography>
                      <Typography variant="body2" color="text.secondary" sx={{ overflowWrap: 'anywhere' }}>
                        {provider.backend_url} · openEO API {provider.api_version} · {provider.authentication_method.toUpperCase()}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        Credentials: ******** · {provider.connection_status === 'verified'
                          ? 'connection verified'
                          : 'saved, not verified'}
                      </Typography>
                    </Box>
                    <Chip
                      size="small"
                      label={provider.connection_status.replace('_', ' ')}
                      color={provider.connection_status === 'verified' ? 'success' : 'warning'}
                    />
                    {provider.authentication_method === 'basic' ? (
                      <Button
                        size="small"
                        onClick={() => void verifyBasic(provider)}
                        disabled={busy}
                      >
                        Test connection
                      </Button>
                    ) : (
                      <Stack direction="row" spacing={1} alignItems="center">
                        <Select
                          size="small"
                          value={
                            oidcProviderSelections[provider.id]
                            || provider.oidc_provider_id
                            || provider.oidc_providers_json[0]?.id
                            || ''
                          }
                          aria-label={`OIDC provider for ${provider.name}`}
                          onChange={(event) => setOidcProviderSelections((current) => ({
                            ...current,
                            [provider.id]: event.target.value,
                          }))}
                          sx={{ minWidth: 150 }}
                        >
                          {provider.oidc_providers_json.map((item) => (
                            <MenuItem key={item.id} value={item.id}>{item.title}</MenuItem>
                          ))}
                        </Select>
                        <Button
                          size="small"
                          onClick={() => void startOIDC(provider)}
                          disabled={busy}
                        >
                          Sign in with OIDC
                        </Button>
                      </Stack>
                    )}
                    <Button
                      size="small"
                      color="error"
                      onClick={() => void removeProvider(provider)}
                      disabled={busy}
                    >
                      Remove
                    </Button>
                  </Stack>
                </Paper>
              ))}
            </Stack>
          )}
        </CardContent>
      </Card>

      {selectedProvider && (
        <>
          {selectedProvider.production === false && (
            <Alert severity="warning">
              This backend reports that it is not production-ready. Review its terms and data provenance before use.
            </Alert>
          )}
          {selectedProvider.connection_status !== 'verified' ? (
            <Alert severity="info">
              Discovery and processing are disabled until provider credentials are verified by a real backend request.
            </Alert>
          ) : (
            <>
              <Card variant="outlined">
                <CardContent>
                  <Stack direction={{ xs: 'column', md: 'row' }} justifyContent="space-between" spacing={1}>
                    <Box>
                      <Typography variant="h6">Collections and processes</Typography>
                      <Typography variant="body2" color="text.secondary">
                        Metadata is requested from the selected openEO backend.
                      </Typography>
                    </Box>
                    <Stack direction="row" spacing={1} flexWrap="wrap">
                      <Button size="small" variant="outlined" onClick={() => void loadCollections()} disabled={busy}>
                        Discover collections
                      </Button>
                      <Button size="small" variant="outlined" onClick={() => void loadProcesses()} disabled={busy}>
                        Discover processes
                      </Button>
                    </Stack>
                  </Stack>

                  {collections.length > 0 && (
                    <Stack spacing={1} sx={{ mt: 2 }}>
                      <Typography variant="subtitle2">Collections ({collections.length})</Typography>
                      {collections.map((collection) => (
                        <Paper key={collection.id} variant="outlined" sx={{ p: 1.25 }}>
                          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} alignItems={{ sm: 'center' }}>
                            <Box sx={{ flex: 1 }}>
                              <Typography fontWeight={650}>{collection.title || collection.id}</Typography>
                              <Typography variant="caption" color="text.secondary">
                                {collection.id}{collection.license ? ` · ${collection.license}` : ''}
                              </Typography>
                            </Box>
                            <Button size="small" onClick={() => void loadCollectionDetails(collection.id)}>
                              Metadata
                            </Button>
                          </Stack>
                          {collection.description && (
                            <Typography variant="body2" color="text.secondary" sx={{ mt: 0.75 }}>
                              {collection.description}
                            </Typography>
                          )}
                          <ResourceLinks links={collection.links} />
                        </Paper>
                      ))}
                    </Stack>
                  )}
                  {collectionDetails !== null && (
                    <JsonPanel title="Collection metadata" value={collectionDetails} />
                  )}

                  {processes.length > 0 && (
                    <Stack spacing={1} sx={{ mt: 2 }}>
                      <Typography variant="subtitle2">Predefined processes ({processes.length})</Typography>
                      {processes.slice(0, 20).map((process) => (
                        <Paper key={process.id} variant="outlined" sx={{ p: 1.25 }}>
                          <Typography fontWeight={650}>{process.summary || process.id}</Typography>
                          <Typography variant="caption" color="text.secondary">{process.id}</Typography>
                          {process.description && (
                            <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                              {process.description}
                            </Typography>
                          )}
                          <ResourceLinks links={process.links} />
                        </Paper>
                      ))}
                      {processes.length > 20 && (
                        <Typography variant="caption" color="text.secondary">
                          Showing the first 20 of {processes.length} process descriptions.
                        </Typography>
                      )}
                    </Stack>
                  )}
                </CardContent>
              </Card>

              <Card variant="outlined">
                <CardContent>
                  <Typography variant="h6">Construct and validate a process graph</Typography>
                  <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                    Creates a single result node from a backend-discovered process. Enter arguments as JSON;
                    the backend is the source of truth for schema validation.
                  </Typography>
                  <Stack direction={{ xs: 'column', md: 'row' }} spacing={1.5} sx={{ mt: 2 }}>
                    <TextField
                      select
                      label="Discovered process"
                      value={processId}
                      onChange={(event) => { setProcessId(event.target.value); clearGraphValidation(); }}
                      disabled={processes.length === 0}
                      sx={{ minWidth: 240 }}
                    >
                      {processes.map((process) => (
                        <MenuItem key={process.id} value={process.id}>{process.id}</MenuItem>
                      ))}
                    </TextField>
                    <TextField
                      label="Node ID"
                      value={nodeId}
                      onChange={(event) => { setNodeId(event.target.value); clearGraphValidation(); }}
                      sx={{ minWidth: 150 }}
                    />
                    <TextField
                      label="Batch job title"
                      value={`TerraNexus ${processId || selectedProvider.name} job`}
                      InputProps={{ readOnly: true }}
                      sx={{ flex: 1 }}
                    />
                  </Stack>
                  <TextField
                    label="Process arguments (JSON object)"
                    value={argumentsText}
                    onChange={(event) => { setArgumentsText(event.target.value); clearGraphValidation(); }}
                    multiline
                    minRows={4}
                    fullWidth
                    sx={{ mt: 1.5, '& textarea': { fontFamily: 'monospace' } }}
                  />
                  <Stack direction="row" spacing={1} sx={{ mt: 1.5 }}>
                    <Button variant="outlined" onClick={() => void validateGraph()} disabled={busy || !processId}>
                      Validate graph
                    </Button>
                    <Button
                      variant="contained"
                      onClick={() => void createJob()}
                      disabled={busy || !validation || validation.errors.length > 0}
                    >
                      Create batch job
                    </Button>
                  </Stack>
                  {validation && (
                    <Alert severity={validation.errors.length === 0 ? 'success' : 'error'} sx={{ mt: 1.5 }}>
                      {validation.errors.length === 0
                        ? 'No validation errors were returned by the backend.'
                        : `${validation.errors.length} validation error(s) returned by the backend.`}
                    </Alert>
                  )}
                  {validation?.errors.length ? (
                    <JsonPanel title="Backend validation errors" value={validation.errors} />
                  ) : null}
                  {graph && <JsonPanel title="Constructed process graph" value={graph} />}
                  <Alert severity="info" sx={{ mt: 1.5 }}>
                    Creating a batch job does not start processing. Use the job controls below to start or cancel it.
                    Provider billing, job limits, and data licences apply.
                  </Alert>
                </CardContent>
              </Card>

              <Card variant="outlined">
                <CardContent>
                  <Stack direction="row" justifyContent="space-between" spacing={1} alignItems="center">
                    <Box>
                      <Typography variant="h6">Batch jobs</Typography>
                      <Typography variant="body2" color="text.secondary">
                        Job status and results come from the provider. Refresh to check asynchronous work.
                      </Typography>
                    </Box>
                    <Button size="small" onClick={() => void loadJobs()} disabled={busy}>Refresh jobs</Button>
                  </Stack>
                  {jobs.length > 0 && (
                    <Stack spacing={1} sx={{ mt: 1.5 }}>
                      {jobs.map((job) => (
                        <Paper key={job.id} variant="outlined" sx={{ p: 1.25 }}>
                          <Stack direction="row" alignItems="center" spacing={1}>
                            <Box sx={{ flex: 1 }}>
                              <Typography fontWeight={650}>{job.title || job.id}</Typography>
                              <Typography variant="caption" color="text.secondary">
                                {job.id}{job.created ? ` · ${job.created}` : ''}
                              </Typography>
                            </Box>
                            <Chip size="small" label={job.status || 'unknown'} />
                            <Button size="small" onClick={() => void inspectJob(job.id)}>Details</Button>
                          </Stack>
                        </Paper>
                      ))}
                    </Stack>
                  )}
                  {selectedJobId && (
                    <Stack direction="row" spacing={1} sx={{ mt: 1.5 }}>
                      <Button size="small" variant="outlined" onClick={() => void startJob()} disabled={busy}>
                        Start processing
                      </Button>
                      <Button size="small" variant="outlined" color="warning" onClick={() => void cancelJob()} disabled={busy}>
                        Cancel processing
                      </Button>
                      <Button size="small" onClick={() => void loadJobResults()} disabled={busy}>
                        Retrieve results
                      </Button>
                    </Stack>
                  )}
                  {jobDetails !== null && <JsonPanel title="Job details" value={jobDetails} />}
                  {jobResults !== null && <ResultAssets value={jobResults} />}
                </CardContent>
              </Card>

              <Card variant="outlined">
                <CardContent>
                  <Typography variant="h6">Raster tile services</Typography>
                  <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                    Publish a backend-supported secondary service from the validated graph. Only a safe HTTPS XYZ
                    tile template is added to the map; raw GeoTIFF assets remain downloadable resources.
                  </Typography>
                  <Alert severity="warning" sx={{ mt: 1.5 }}>
                    Publishing can incur provider costs and may expose data according to that backend's sharing rules.
                  </Alert>
                  <Stack direction={{ xs: 'column', md: 'row' }} spacing={1} sx={{ mt: 1.5 }}>
                    <Button size="small" variant="outlined" onClick={() => void loadServiceTypes()}>
                      Discover service types
                    </Button>
                    <Button size="small" variant="outlined" onClick={() => void loadServices()}>
                      Refresh services
                    </Button>
                    <Select
                      size="small"
                      value={serviceType}
                      aria-label="Secondary service type"
                      onChange={(event) => setServiceType(event.target.value)}
                      sx={{ minWidth: 180 }}
                    >
                      {Object.keys(serviceTypes).map((type) => (
                        <MenuItem key={type} value={type}>{type}</MenuItem>
                      ))}
                    </Select>
                    <Button
                      size="small"
                      variant="contained"
                      onClick={() => void createService()}
                      disabled={busy || !serviceType || !validation || validation.errors.length > 0}
                    >
                      Publish service
                    </Button>
                  </Stack>
                  <TextField
                    label="Service configuration (JSON object)"
                    value={serviceConfiguration}
                    onChange={(event) => setServiceConfiguration(event.target.value)}
                    multiline
                    minRows={2}
                    fullWidth
                    sx={{ mt: 1.5, '& textarea': { fontFamily: 'monospace' } }}
                  />
                  {Object.keys(serviceTypes).length > 0 && (
                    <JsonPanel title="Backend-advertised service types" value={serviceTypes} />
                  )}
                  {services.map((service) => (
                    <Paper key={service.id} variant="outlined" sx={{ p: 1.25, mt: 1 }}>
                      <Stack direction="row" spacing={1} alignItems="center">
                        <Box sx={{ flex: 1 }}>
                          <Typography fontWeight={650}>{service.title || service.id}</Typography>
                          <Typography variant="caption" color="text.secondary">
                            {service.type} · {service.enabled ? 'enabled' : 'disabled'}
                          </Typography>
                        </Box>
                        <Button size="small" onClick={() => void addServiceToMap(service)}>
                          Add XYZ tiles to map
                        </Button>
                      </Stack>
                    </Paper>
                  ))}
                </CardContent>
              </Card>
            </>
          )}
        </>
      )}

      <Dialog open={open} onClose={() => setOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Register openEO backend</DialogTitle>
        <DialogContent sx={{ pt: '12px !important' }}>
          <Stack spacing={1.75}>
            <TextField label="Provider name" value={name} onChange={(event) => setName(event.target.value)} />
            <TextField
              label="Backend URL"
              placeholder="https://openeo.example"
              value={backendUrl}
              onChange={(event) => setBackendUrl(event.target.value)}
              helperText="Use the backend URL without /.well-known/openeo; HTTPS is required."
            />
            <TextField
              select
              label="Authentication method"
              value={authenticationMethod}
              onChange={(event) => setAuthenticationMethod(event.target.value as 'oidc' | 'basic')}
            >
              <MenuItem value="oidc">OpenID Connect (preferred)</MenuItem>
              <MenuItem value="basic">HTTP Basic (if supported by this backend)</MenuItem>
            </TextField>
            {authenticationMethod === 'basic' ? (
              <>
                <TextField label="Username" value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="off" />
                <TextField
                  label="Password"
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  autoComplete="new-password"
                  helperText="Sent to the backend only during authentication and encrypted at rest by TerraNexus."
                />
              </>
            ) : (
              <>
                <TextField label="OIDC client ID (optional when backend supplies a compatible default)" value={clientId} onChange={(event) => setClientId(event.target.value)} autoComplete="off" />
                <TextField
                  label="OIDC client secret (optional for public PKCE clients)"
                  type="password"
                  value={clientSecret}
                  onChange={(event) => setClientSecret(event.target.value)}
                  autoComplete="new-password"
                  helperText="Encrypted at rest; never returned to the browser after saving."
                />
              </>
            )}
            <FormControlLabel
              control={
                <Checkbox
                  checked={allowNonProduction}
                  onChange={(event) => setAllowNonProduction(event.target.checked)}
                />
              }
              label="I explicitly accept connecting to this backend if it reports itself as non-production."
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => { setOpen(false); setPassword(''); setClientSecret(''); }}>
            Cancel
          </Button>
          <Button
            variant="contained"
            onClick={() => void saveProvider()}
            disabled={
              busy
              || !name.trim()
              || !backendUrl.trim()
              || (authenticationMethod === 'basic' && (!username || !password))
            }
          >
            Save provider
          </Button>
        </DialogActions>
      </Dialog>
    </Stack>
  );
}

function ResultAssets({ value }: { value: unknown }) {
  if (!isRecord(value)) return <JsonPanel title="Job results" value={value} />;
  const assets = isRecord(value.assets) ? value.assets : {};
  const links = Array.isArray(value.links) ? value.links as OpenEOLink[] : [];
  return (
    <Box sx={{ mt: 1.5 }}>
      <Typography variant="subtitle2">Batch result assets</Typography>
      <Typography variant="caption" color="text.secondary">
        GeoTIFF assets are preserved as downloadable files; MapLibre requires a published tile service to render them.
      </Typography>
      <Stack spacing={0.75} sx={{ mt: 1 }}>
        {Object.entries(assets).map(([name, asset]) => {
          const item = isRecord(asset) ? asset : {};
          const safeHref = typeof item.safe_href === 'string' ? item.safe_href : null;
          const mediaType = typeof item.type === 'string' ? item.type : 'media type not provided';
          const title = typeof item.title === 'string' ? item.title : name;
          return (
            <Box key={name}>
              {safeHref ? (
                <Typography
                  component="a"
                  href={safeHref}
                  target="_blank"
                  rel="noopener noreferrer"
                  variant="body2"
                  sx={{ color: 'primary.light', textDecoration: 'none' }}
                >
                  {title}
                </Typography>
              ) : (
                <Typography variant="body2" color="text.secondary">{title}</Typography>
              )}
              <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                {mediaType}
              </Typography>
            </Box>
          );
        })}
      </Stack>
      <ResourceLinks links={links} />
    </Box>
  );
}
