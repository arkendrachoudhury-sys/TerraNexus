import { useCallback, useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import { KeyRound, Plus, Trash2 } from 'lucide-react';

type Credential = {
  id: string;
  provider: string;
  key_reference: string;
  status: string;
  permissions: string[];
};

const API_URL = import.meta.env.VITE_API_URL ?? '';

export default function ApiKeySettings() {
  const [credentials, setCredentials] = useState<Credential[]>([]);
  const [open, setOpen] = useState(false);
  const [provider, setProvider] = useState('');
  const [secret, setSecret] = useState('');
  const [error, setError] = useState('');
  const [verifiedIds, setVerifiedIds] = useState<Set<string>>(new Set());
  const [testingId, setTestingId] = useState('');

  const authHeaders = useCallback((): HeadersInit => {
    const token = sessionStorage.getItem('terranexus_access_token');
    return token ? { Authorization: `Bearer ${token}` } : {};
  }, []);

  const loadCredentials = useCallback(async () => {
    setError('');
    try {
      const response = await fetch(`${API_URL}/api/v1/credentials`, {
        headers: authHeaders(),
      });
      if (response.status === 401) {
        setCredentials([]);
        setError('A TerraNexus access token is required. Sign-in integration is not yet implemented.');
        return;
      }
      if (!response.ok) throw new Error(`Credential request failed (${response.status})`);
      setCredentials(await response.json());
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Credential request failed');
    }
  }, [authHeaders]);

  useEffect(() => {
    void loadCredentials();
  }, [loadCredentials]);

  const saveCredential = async () => {
    setError('');
    try {
      const response = await fetch(`${API_URL}/api/v1/credentials`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...authHeaders(),
        },
        body: JSON.stringify({ provider, secret, permissions: ['read'] }),
      });
      if (!response.ok) {
        const body = await response.json().catch(() => null);
        throw new Error(body?.detail ?? `Credential save failed (${response.status})`);
      }
      setSecret('');
      setProvider('');
      setOpen(false);
      await loadCredentials();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Credential save failed');
    }
  };

  const deleteCredential = async (credential: Credential) => {
    setError('');
    try {
      const response = await fetch(`${API_URL}/api/v1/credentials/${credential.id}`, {
        method: 'DELETE',
        headers: authHeaders(),
      });
      if (response.status !== 204) throw new Error(`Credential deletion failed (${response.status})`);
      await loadCredentials();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Credential deletion failed');
    }
  };

  const testCredential = async (credential: Credential) => {
    setError('');
    setTestingId(credential.id);
    try {
      const response = await fetch(`${API_URL}/api/v1/credentials/${credential.id}/test`, {
        method: 'POST',
        headers: authHeaders(),
      });
      const body = await response.json().catch(() => null);
      if (!response.ok) {
        throw new Error(body?.detail ?? `Credential verification failed (${response.status})`);
      }
      if (body?.verification_status !== 'verified') {
        throw new Error('The provider did not return a verified connection status.');
      }
      setVerifiedIds((current) => new Set(current).add(credential.id));
    } catch (caught) {
      setVerifiedIds((current) => {
        const next = new Set(current);
        next.delete(credential.id);
        return next;
      });
      setError(caught instanceof Error ? caught.message : 'Credential verification failed');
    } finally {
      setTestingId('');
    }
  };

  const closeDialog = () => {
    setOpen(false);
    setSecret('');
    setProvider('');
  };

  return (
    <Box>
      <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 2 }}>
        <Box>
          <Typography variant="h5">API keys</Typography>
          <Typography color="text.secondary" sx={{ mt: 0.5 }}>
            Secrets are encrypted at rest and never returned or displayed again.
          </Typography>
        </Box>
        <Button
          variant="contained"
          startIcon={<Plus size={16} />}
          onClick={() => setOpen(true)}
        >
          Add credential
        </Button>
      </Stack>

      {error && <Alert severity="warning" sx={{ mb: 2 }}>{error}</Alert>}

      <Stack spacing={1.5}>
        {credentials.map((credential) => (
          <Card key={credential.id} sx={{ border: '1px solid', borderColor: 'divider' }}>
            <CardContent sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
              <KeyRound size={20} />
              <Box sx={{ flex: 1 }}>
                <Typography fontWeight={700}>{credential.provider}</Typography>
                <Typography variant="body2" color="text.secondary">
                  ******** · {verifiedIds.has(credential.id) ? 'connection verified' : 'saved, not verified'}
                </Typography>
              </Box>
              <Chip size="small" label={credential.status === 'active' ? 'saved' : credential.status} />
              <Button
                size="small"
                onClick={() => void testCredential(credential)}
                disabled={testingId === credential.id}
              >
                {testingId === credential.id ? 'Testing...' : 'Test connection'}
              </Button>
              <Button
                color="error"
                size="small"
                startIcon={<Trash2 size={16} />}
                onClick={() => void deleteCredential(credential)}
              >
                Delete
              </Button>
            </CardContent>
          </Card>
        ))}
        {credentials.length === 0 && !error && (
          <Typography color="text.secondary">No provider credentials are configured.</Typography>
        )}
      </Stack>

      <Dialog open={open} onClose={closeDialog} fullWidth maxWidth="sm">
        <DialogTitle>Add provider credential</DialogTitle>
        <DialogContent sx={{ pt: '12px !important' }}>
          <Stack spacing={2}>
            <TextField
              label="Provider"
              placeholder="example: openai or copernicus"
              value={provider}
              onChange={(event) => setProvider(event.target.value)}
              autoComplete="off"
            />
            <TextField
              label="API key or secret"
              type="password"
              value={secret}
              onChange={(event) => setSecret(event.target.value)}
              autoComplete="off"
              helperText="Cleared immediately after saving. Never shown again."
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={closeDialog}>Cancel</Button>
          <Button variant="contained" onClick={() => void saveCredential()} disabled={!provider || secret.length < 8}>
            Save securely
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}
