export type OpenEOLink = {
  rel: string;
  href: string;
  title?: string;
  type?: string;
  safe_href?: string | null;
};

export type OpenEOProvider = {
  id: string;
  name: string;
  backend_url: string;
  api_base_url: string;
  api_version: string;
  authentication_method: 'basic' | 'oidc';
  connection_status: 'unverified' | 'verified' | 'verification_failed' | 'auth_required';
  production: boolean | null;
  capabilities_json: {
    title?: string;
    description?: string;
    operations?: Record<string, string[]>;
  };
  oidc_providers_json: OpenEOOIDCProvider[];
  oidc_provider_id: string | null;
  last_verified_at: string | null;
  last_error_code: string | null;
};

export type OpenEOOIDCProvider = {
  id: string;
  issuer: string;
  title: string;
  description?: string;
  scopes?: string[];
  links?: OpenEOLink[];
};

export type OpenEORasterLayer = {
  id: string;
  name: string;
  tiles: string;
  visible: boolean;
};

export type OpenEOService = {
  id: string;
  title?: string;
  type: string;
  url?: string;
  safe_url?: string | null;
  enabled?: boolean;
  attributes?: Record<string, unknown>;
};

export function xyzTileTemplate(service: OpenEOService): string | null {
  if (!service.type.toLowerCase().includes('xyz') || !service.safe_url) return null;
  return isSafeXYZTileUrl(service.safe_url) ? service.safe_url : null;
}

export function isSafeXYZTileUrl(tiles: string): boolean {
  if (!['{z}', '{x}', '{y}'].every((placeholder) => tiles.includes(placeholder))) return false;
  try {
    const url = new URL(tiles);
    const hostname = url.hostname.toLowerCase().replace(/\.$/, '');
    if (url.protocol !== 'https:' || url.username || url.password) return false;
    if (
      !hostname
      || hostname.startsWith('[')
      || /^[\d.]+$/.test(hostname)
      || hostname === 'localhost'
      || hostname.endsWith('.localhost')
      || hostname.endsWith('.local')
    ) return false;
    return true;
  } catch (caught) {
    if (caught instanceof TypeError) return false;
    throw caught;
  }
}
