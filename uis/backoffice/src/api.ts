import type {
  Category,
  Country,
  Supplier,
  SupplierCreatePayload,
  SupplierStatus,
} from './types';

const API_BASE = '/api';

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: {
        ...(options.body ? { 'Content-Type': 'application/json' } : {}),
        ...options.headers,
      },
    });
  } catch {
    throw new Error('Could not reach the supplier API. Check that the backend is running.');
  }

  if (!response.ok) {
    const body: unknown = await response.json().catch(() => null);
    throw new Error(readApiError(body, response.status));
  }
  return response.json() as Promise<T>;
}

function readApiError(body: unknown, status: number): string {
  if (body && typeof body === 'object' && 'detail' in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) {
      return detail
        .map((item) => {
          if (item && typeof item === 'object' && 'msg' in item) {
            const message = String((item as { msg: unknown }).msg);
            const location = 'loc' in item
              ? String((item as { loc: unknown[] }).loc.slice(1).join(' → '))
              : '';
            return location ? `${location}: ${message}` : message;
          }
          return String(item);
        })
        .join('. ');
    }
  }
  return `The request failed (HTTP ${status}). Please try again.`;
}

export const supplierApi = {
  list(filters: { country?: Country; category?: Category } = {}): Promise<Supplier[]> {
    const params = new URLSearchParams();
    if (filters.country) params.set('country', filters.country);
    if (filters.category) params.set('category', filters.category);
    const query = params.toString();
    return request<Supplier[]>(`/suppliers${query ? `?${query}` : ''}`);
  },

  create(payload: SupplierCreatePayload): Promise<Supplier> {
    return request<Supplier>('/suppliers', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  updateRate(id: number, rate: number): Promise<Supplier> {
    return request<Supplier>(`/suppliers/${id}/rate`, {
      method: 'PATCH',
      body: JSON.stringify({ rate_per_unit: rate }),
    });
  },

  updateStatus(id: number, status: SupplierStatus): Promise<Supplier> {
    return request<Supplier>(`/suppliers/${id}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    });
  },
};
