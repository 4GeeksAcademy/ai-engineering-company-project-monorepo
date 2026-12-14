import { getToken, removeToken } from './auth';

/** Supplier API via the backoffice proxy by default (see next.config.js). */
export const IDENTITY_BASE = (process.env.NEXT_PUBLIC_API_URL || '/supplier-api').replace(/\/$/, '');

interface RequestOptions extends RequestInit {
  publicRequest?: boolean;
}

function createApiClient(baseUrl: string) {
  return {
    async request<T>(endpoint: string, options: RequestOptions = {}): Promise<T> {
      const { publicRequest, ...init } = options;
      const token = publicRequest ? null : getToken();
      const headers = new Headers(init.headers);
      if (init.body && !(init.body instanceof FormData)) headers.set('Content-Type', 'application/json');
      if (token) headers.set('Authorization', `Bearer ${token}`);

      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 15000);
      try {
        const response = await fetch(`${baseUrl}${endpoint}`, { ...init, headers, signal: controller.signal });

        if (response.status === 401 && !publicRequest) {
          removeToken();
          if (typeof window !== 'undefined' && !window.location.pathname.startsWith('/login')) {
            const next = encodeURIComponent(window.location.pathname + window.location.search);
            window.location.href = `/login?next=${next}`;
          }
          throw new Error('Your session expired. Please sign in again.');
        }

        if (!response.ok) {
          const error = response.headers.get('content-type')?.includes('application/json')
            ? await response.json().catch(() => null)
            : null;
          const detail = error?.detail;
          const message = Array.isArray(detail)
            ? detail.map((i: { loc?: unknown[]; msg?: string }) => `${i.loc?.at(-1) ?? 'Field'}: ${i.msg ?? 'invalid'}`).join('; ')
            : typeof detail === 'string' ? detail : error?.message;
          throw new Error(message || `Request failed (HTTP ${response.status})`);
        }

        if (response.status === 204) return undefined as T;
        return (await response.json()) as T;
      } finally {
        clearTimeout(timeoutId);
      }
    },
    get<T>(endpoint: string) { return this.request<T>(endpoint, { method: 'GET' }); },
    post<T>(endpoint: string, body: unknown, options: RequestOptions = {}) {
      return this.request<T>(endpoint, { ...options, method: 'POST', body: JSON.stringify(body) });
    },
    put<T>(endpoint: string, body: unknown) {
      return this.request<T>(endpoint, { method: 'PUT', body: JSON.stringify(body) });
    },
    patch<T>(endpoint: string, body: unknown) {
      return this.request<T>(endpoint, { method: 'PATCH', body: JSON.stringify(body) });
    },
    delete<T>(endpoint: string) { return this.request<T>(endpoint, { method: 'DELETE' }); },
  };
}

export const apiClient = createApiClient(IDENTITY_BASE);
