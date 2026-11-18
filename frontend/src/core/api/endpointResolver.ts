export const TOTEM_API_URL_STORAGE_KEY = 'kairos_totem_api_url';

export interface EndpointResolverOptions {
  envBaseUrl?: string;
  storage?: Pick<Storage, 'getItem'>;
}

export interface ConnectivityTestResult {
  ok: boolean;
  status?: number;
  latencyMs: number;
  error?: string;
}

export function getDefaultStorage(): Storage | undefined {
  try {
    return typeof globalThis.localStorage !== 'undefined' ? globalThis.localStorage : undefined;
  } catch {
    return undefined;
  }
}

function getEnvApiBaseUrl(): string {
  try {
    const metaEnv = (import.meta as unknown as { env?: Record<string, string | undefined> }).env;
    return metaEnv?.VITE_API_BASE_URL || '';
  } catch {
    return '';
  }
}

export function normalizeBaseUrl(rawUrl: string): string {
  return rawUrl.trim().replace(/\/+$/, '');
}

export function getSavedApiBaseUrl(storage?: Pick<Storage, 'getItem'>): string {
  const targetStorage = storage ?? getDefaultStorage();
  if (!targetStorage) return '';
  const raw = targetStorage.getItem(TOTEM_API_URL_STORAGE_KEY);
  return raw ? normalizeBaseUrl(raw) : '';
}

export function hasSavedApiBaseUrl(storage?: Pick<Storage, 'getItem'>): boolean {
  return getSavedApiBaseUrl(storage).length > 0;
}

export function getApiBaseUrl(options: EndpointResolverOptions = {}): string {
  const saved = getSavedApiBaseUrl(options.storage);
  if (saved) return saved;

  const envUrl = options.envBaseUrl !== undefined ? options.envBaseUrl : getEnvApiBaseUrl();
  return envUrl ? normalizeBaseUrl(envUrl) : '';
}

export function setApiBaseUrl(
  url: string,
  storage?: Pick<Storage, 'setItem' | 'removeItem'>
): string {
  const targetStorage = storage ?? getDefaultStorage();
  const normalized = normalizeBaseUrl(url);

  if (!normalized) {
    targetStorage?.removeItem(TOTEM_API_URL_STORAGE_KEY);
    return '';
  }

  if (!/^https?:\/\/.+/i.test(normalized)) {
    throw new Error('URL inválida. Informe um endereço iniciando com http:// ou https://');
  }

  targetStorage?.setItem(TOTEM_API_URL_STORAGE_KEY, normalized);
  return normalized;
}

export function clearApiBaseUrl(storage?: Pick<Storage, 'removeItem'>): void {
  const targetStorage = storage ?? getDefaultStorage();
  targetStorage?.removeItem(TOTEM_API_URL_STORAGE_KEY);
}

export function buildApiUrl(endpoint: string, options: EndpointResolverOptions = {}): string {
  if (/^https?:\/\//i.test(endpoint)) {
    return endpoint;
  }
  const baseUrl = getApiBaseUrl(options);
  const normalizedEndpoint = endpoint.startsWith('/') ? endpoint : `/${endpoint}`;
  return baseUrl ? `${baseUrl}${normalizedEndpoint}` : normalizedEndpoint;
}

export function isNativeCapacitorRuntime(): boolean {
  try {
    const win = globalThis as unknown as {
      Capacitor?: { isNativePlatform?: () => boolean };
      location?: { protocol?: string };
    };
    if (win.Capacitor?.isNativePlatform?.() === true) {
      return true;
    }
    return win.location?.protocol === 'capacitor:';
  } catch {
    return false;
  }
}

export async function testEndpointConnectivity(
  baseUrl: string,
  fetchImpl: typeof fetch = globalThis.fetch
): Promise<ConnectivityTestResult> {
  const normalized = normalizeBaseUrl(baseUrl);
  const targetUrl = normalized ? `${normalized}/api/health` : '/api/health';
  const startedAt = Date.now();
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 5000);

  try {
    const response = await fetchImpl(targetUrl, {
      method: 'GET',
      signal: controller.signal,
    });
    const latencyMs = Date.now() - startedAt;
    if (!response.ok) {
      return {
        ok: false,
        status: response.status,
        latencyMs,
        error: `Servidor respondeu com HTTP ${response.status}`,
      };
    }
    return {
      ok: true,
      status: response.status,
      latencyMs,
    };
  } catch (err) {
    const latencyMs = Date.now() - startedAt;
    const message =
      err instanceof Error
        ? err.name === 'AbortError'
          ? 'Tempo limite excedido (5s)'
          : err.message
        : 'Erro desconhecido de rede';
    return {
      ok: false,
      latencyMs,
      error: message,
    };
  } finally {
    clearTimeout(timeoutId);
  }
}
