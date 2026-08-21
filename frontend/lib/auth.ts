// Authentication utilities
import apiClient from './api';

export interface LoginResponse {
  access_token: string;
  token_type: string;
}

export const authAPI = {
  async register(email: string, password: string, fullName?: string) {
    const response = await apiClient.post('/api/v1/auth/register', {
      email,
      password,
      full_name: fullName,
    });
    return response.data;
  },

  async login(email: string, password: string) {
    const response = await apiClient.post('/api/v1/auth/login', {
      email,
      password,
    });
    return response.data;
  },

  async logout() {
    if (typeof window !== 'undefined') {
      localStorage.removeItem('access_token');
    }
    return true;
  },

  getToken() {
    if (typeof window !== 'undefined') {
      return localStorage.getItem('access_token');
    }
    return null;
  },

  setToken(token: string) {
    if (typeof window !== 'undefined') {
      localStorage.setItem('access_token', token);
    }
  },

  isAuthenticated() {
    if (typeof window !== 'undefined') {
      return !!localStorage.getItem('access_token');
    }
    return false;
  },
};
