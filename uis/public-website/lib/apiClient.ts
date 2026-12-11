import { getToken, removeToken } from './auth';

const API_BASE_URL = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8002').replace(/\/$/, '');

interface RequestOptions extends RequestInit {
  publicRequest?: boolean;
}

export const apiClient = {
  async request<T>(
    endpoint: string,
    options: RequestOptions = {}
  ): Promise<T> {
    const { publicRequest, ...init } = options;
    const token = publicRequest ? null : getToken();
    const headers = new Headers(init.headers);
    if (init.body) headers.set('Content-Type', 'application/json');

    if (token) {
      headers.set('Authorization', `Bearer ${token}`);
    }

    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 15000);
    try {
      const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        ...init,
        headers,
        signal: controller.signal,
      });

      if (response.status === 401 && !publicRequest) {
        removeToken();
        if (typeof window !== 'undefined') {
          window.location.href = '/login';
        }
        throw new Error('Unauthorized');
      }

      if (!response.ok) {
        const error = response.headers.get('content-type')?.includes('application/json')
          ? await response.json() : null;
        const detail = error?.detail;
        const message = Array.isArray(detail)
          ? detail.map(issue => `${issue.loc?.at(-1) || 'Field'}: ${issue.msg}`).join('; ')
          : typeof detail === 'string' ? detail : error?.message;
        throw new Error(message || `Request failed (HTTP ${response.status})`);
      }

      return response.json();
    } finally {
      clearTimeout(timeoutId);
    }
  },

  get<T>(endpoint: string): Promise<T> {
    return this.request<T>(endpoint, { method: 'GET' });
  },

  post<T>(endpoint: string, body: unknown, options: RequestOptions = {}): Promise<T> {
    return this.request<T>(endpoint, {
      ...options,
      method: 'POST',
      body: JSON.stringify(body),
    });
  },

  put<T>(endpoint: string, body: unknown): Promise<T> {
    return this.request<T>(endpoint, {
      method: 'PUT',
      body: JSON.stringify(body),
    });
  },

  delete<T>(endpoint: string): Promise<T> {
    return this.request<T>(endpoint, { method: 'DELETE' });
  },
};
