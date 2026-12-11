export const AUTH_TOKEN_KEY = 'healthcore_token';

export const saveToken = (token: string): void => {
  if (typeof window !== 'undefined') {
    localStorage.setItem(AUTH_TOKEN_KEY, token);
  }
};

export const getToken = (): string | null => {
  if (typeof window !== 'undefined') {
    return localStorage.getItem(AUTH_TOKEN_KEY);
  }
  return null;
};

export const removeToken = (): void => {
  if (typeof window !== 'undefined') {
    localStorage.removeItem(AUTH_TOKEN_KEY);
  }
};

export const hasToken = (): boolean => {
  if (typeof window !== 'undefined') {
    return !!localStorage.getItem(AUTH_TOKEN_KEY);
  }
  return false;
};
