// Authentication utility functions

export const isAuthenticated = (): boolean => {
  return localStorage.getItem('token') !== null;
};

export const getToken = (): string | null => {
  return localStorage.getItem('token');
};

export const setToken = (token: string): void => {
  localStorage.setItem('token', token);
};

export const removeToken = (): void => {
  localStorage.removeItem('token');
};

export const getAuthHeaders = (): HeadersInit => {
  const token = getToken();
  return {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json',
  };
};

export const logout = (): void => {
  removeToken();
  // Redirect to login page or home page
  window.location.href = '/login';
};