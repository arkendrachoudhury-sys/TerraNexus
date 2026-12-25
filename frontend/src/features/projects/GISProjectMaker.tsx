import { useEffect, useState, type FormEvent } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import { ArrowRight, FolderPlus, MapPinned } from 'lucide-react';
import { parseProjectExtent, parseStoredProjects, type GISProject } from './project';

const storageKey = 'terranexus_gis_projects';

type GISProjectMakerProps = {
  onOpenProject: (project: GISProject) => void;
};

export default function GISProjectMaker({ onOpenProject }: GISProjectMakerProps) {
  const [projects, setProjects] = useState<GISProject[]>([]);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [west, setWest] = useState('');
  const [south, setSouth] = useState('');
  const [east, setEast] = useState('');
  const [north, setNorth] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    try {
      setProjects(parseStoredProjects(window.localStorage.getItem(storageKey)));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Saved browser projects could not be read.');
    }
  }, []);

  const createProject = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError('');

    try {
      const trimmedName = name.trim();
      if (!trimmedName) throw new Error('Enter a project name.');
      if (trimmedName.length > 100) throw new Error('Project names must be 100 characters or fewer.');
      if (description.length > 1000) throw new Error('Descriptions must be 1,000 characters or fewer.');

      const project: GISProject = {
        id: `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`,
        name: trimmedName,
        description: description.trim(),
        createdAt: new Date().toISOString(),
        extent: parseProjectExtent({ west, south, east, north }),
      };
      const updatedProjects = [project, ...projects];
      window.localStorage.setItem(storageKey, JSON.stringify(updatedProjects));
      setProjects(updatedProjects);
      setName('');
      setDescription('');
      setWest('');
      setSouth('');
      setEast('');
      setNorth('');
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'The project could not be saved in this browser.');
    }
  };

  return (
    <Stack spacing={2.5} sx={{ maxWidth: 980, mx: 'auto' }}>
      <Box>
        <Typography variant="h4">GIS Project Maker</Typography>
        <Typography color="text.secondary" sx={{ mt: 0.75 }}>
          Create a local project with a WGS 84 study-area extent. Projects are stored only in this browser.
        </Typography>
      </Box>

      {error && <Alert severity="error">{error}</Alert>}

      <Card className="glass">
        <CardContent sx={{ p: { xs: 2, sm: 3 } }}>
          <Stack component="form" onSubmit={createProject} spacing={2}>
            <Typography variant="h6">Project details</Typography>
            <TextField
              label="Project name"
              value={name}
              onChange={(event) => setName(event.target.value)}
              inputProps={{ maxLength: 100 }}
              required
            />
            <TextField
              label="Description"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              inputProps={{ maxLength: 1000 }}
              multiline
              minRows={2}
            />
            <Typography variant="subtitle2" color="text.secondary">
              Study-area bounding box · WGS 84 longitude/latitude · OGC:CRS84
            </Typography>
            <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr 1fr', sm: 'repeat(4, 1fr)' }, gap: 1.5 }}>
              <TextField label="West longitude" type="number" value={west} onChange={(event) => setWest(event.target.value)} required inputProps={{ step: 'any', min: -180, max: 180 }} />
              <TextField label="South latitude" type="number" value={south} onChange={(event) => setSouth(event.target.value)} required inputProps={{ step: 'any', min: -90, max: 90 }} />
              <TextField label="East longitude" type="number" value={east} onChange={(event) => setEast(event.target.value)} required inputProps={{ step: 'any', min: -180, max: 180 }} />
              <TextField label="North latitude" type="number" value={north} onChange={(event) => setNorth(event.target.value)} required inputProps={{ step: 'any', min: -90, max: 90 }} />
            </Box>
            <Box>
              <Button type="submit" variant="contained" startIcon={<FolderPlus size={17} />}>
                Create GIS project
              </Button>
            </Box>
          </Stack>
        </CardContent>
      </Card>

      <Box>
        <Typography variant="h6" sx={{ mb: 1.5 }}>Browser projects ({projects.length})</Typography>
        {projects.length === 0 ? (
          <Card className="glass">
            <CardContent>
              <Typography color="text.secondary">No GIS projects have been created in this browser.</Typography>
            </CardContent>
          </Card>
        ) : (
          <Stack spacing={1.5}>
            {projects.map((project) => (
              <Card className="glass" key={project.id}>
                <CardContent sx={{ display: 'flex', alignItems: { sm: 'center' }, gap: 2, flexDirection: { xs: 'column', sm: 'row' } }}>
                  <MapPinned size={20} aria-hidden="true" />
                  <Box sx={{ flex: 1, minWidth: 0 }}>
                    <Typography fontWeight={700}>{project.name}</Typography>
                    <Typography variant="body2" color="text.secondary">
                      {project.description || 'No description'} · {project.extent.west}, {project.extent.south} to {project.extent.east}, {project.extent.north}
                    </Typography>
                  </Box>
                  <Button
                    variant="outlined"
                    endIcon={<ArrowRight size={16} />}
                    onClick={() => onOpenProject(project)}
                  >
                    Open in GIS workspace
                  </Button>
                </CardContent>
              </Card>
            ))}
          </Stack>
        )}
      </Box>
    </Stack>
  );
}
