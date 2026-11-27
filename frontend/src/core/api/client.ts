export class ApiError extends Error {
  status: number;
  detail?: any;

  constructor(message: string, status: number, detail?: any) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

interface AuthRefreshHooks {
  onTokenRefreshed?: (token: string, usuario?: any) => void;
  onAuthFailure?: () => void;
}

let authRefreshHooks: AuthRefreshHooks = {};
let refreshPromise: Promise<string | null> | null = null;

export function setAuthRefreshHooks(hooks: AuthRefreshHooks): void {
  authRefreshHooks = hooks;
}

function shouldAttemptRefresh(endpoint: string): boolean {
  const path = endpoint.split('?')[0];
  return !(
    path === '/api/auth/login' ||
    path === '/api/auth/refresh' ||
    path === '/api/auth/logout' ||
    path === '/api/auth/forgot-password' ||
    path === '/api/auth/reset-password' ||
    path.startsWith('/api/auth/reset-password/') ||
    path.startsWith('/api/auth/invites')
  );
}

async function refreshAccessToken(): Promise<string | null> {
  if (!refreshPromise) {
    refreshPromise = (async () => {
      try {
        const res = await fetch('/api/auth/refresh', {
          method: 'POST',
          credentials: 'include',
        });
        if (!res.ok) return null;
        const data = await res.json().catch(() => null);
        if (!data?.access_token) return null;

        try {
          localStorage.setItem('access_token', data.access_token);
          if (data.usuario) {
            localStorage.setItem('kairos_auth_user', JSON.stringify(data.usuario));
          }
        } catch {
          // Ignore storage errors
        }
        authRefreshHooks.onTokenRefreshed?.(data.access_token, data.usuario);
        return data.access_token as string;
      } catch {
        return null;
      } finally {
        refreshPromise = null;
      }
    })();
  }
  return refreshPromise;
}

async function fetchWithAuthRetry(
  endpoint: string,
  options: RequestInit = {},
  defaultJsonContentType = false
): Promise<Response> {
  const token = localStorage.getItem('access_token');
  const headers = new Headers(options.headers || {});

  if (defaultJsonContentType && !headers.has('Content-Type') && !(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json');
  }

  if (token && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const credentials = options.credentials ?? 'include';
  const response = await fetch(endpoint, {
    ...options,
    headers,
    credentials,
  });

  if (response.status === 401 && shouldAttemptRefresh(endpoint)) {
    const newToken = await refreshAccessToken();
    if (newToken) {
      headers.set('Authorization', `Bearer ${newToken}`);
      return fetch(endpoint, {
        ...options,
        headers,
        credentials,
      });
    }
    authRefreshHooks.onAuthFailure?.();
  }

  return response;
}

export async function apiClient<T = any>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const response = await fetchWithAuthRetry(endpoint, options, true);

  if (!response.ok) {
    let errorMessage = `Erro HTTP ${response.status}`;
    let rawDetail: any = undefined;
    try {
      const errorJson = await response.json();
      rawDetail = errorJson.detail;
      if (typeof rawDetail === 'string') {
        errorMessage = rawDetail;
      } else if (rawDetail && typeof rawDetail === 'object' && rawDetail.mensagem) {
        errorMessage = rawDetail.mensagem;
      }
    } catch {
      // Ignora erro de parse de erro
    }
    throw new ApiError(errorMessage, response.status, rawDetail);
  }

  if (response.status === 204) {
    return {} as T;
  }

  const contentType = response.headers.get('content-type') || '';
  if (!contentType.includes('application/json')) {
    const text = await response.text();
    if (text.trim().startsWith('<')) {
      throw new ApiError(
        'Resposta inesperada do servidor (HTML recebido em vez de JSON). Verifique se o backend está atualizado e o endpoint existe.',
        response.status
      );
    }
    try {
      return JSON.parse(text);
    } catch {
      throw new ApiError(
        'Resposta inválida do servidor (formato JSON esperado).',
        response.status
      );
    }
  }

  return response.json();
}

/**
 * Realiza o download seguro de arquivos binários (Blob), anexando automaticamente
 * o token de autenticação JWT e gerenciando o ciclo de vida do Object URL.
 */
export async function downloadBlob(
  endpoint: string,
  filename: string,
  options: RequestInit = {}
): Promise<void> {
  const response = await fetchWithAuthRetry(endpoint, options, false);

  if (!response.ok) {
    let errorMessage = `Erro HTTP ${response.status}`;
    let rawDetail: any = undefined;
    try {
      const errorJson = await response.json();
      rawDetail = errorJson.detail;
      if (typeof rawDetail === 'string') {
        errorMessage = rawDetail;
      } else if (rawDetail && typeof rawDetail === 'object' && rawDetail.mensagem) {
        errorMessage = rawDetail.mensagem;
      }
    } catch {
      // Ignora erro de parse de erro
    }
    throw new ApiError(errorMessage, response.status, rawDetail);
  }

  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  window.URL.revokeObjectURL(url);
}
