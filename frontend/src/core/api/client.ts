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

export async function apiClient<T = any>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const token = localStorage.getItem('access_token');
  const headers = new Headers(options.headers || {});

  if (!headers.has('Content-Type') && !(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json');
  }

  if (token && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const response = await fetch(endpoint, {
    ...options,
    headers,
  });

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
  const token = localStorage.getItem('access_token');
  const headers = new Headers(options.headers || {});

  if (token && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const response = await fetch(endpoint, {
    ...options,
    headers,
  });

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
