// Authentication store
import { create } from 'zustand';
import { authAPI } from '@/lib/auth';

interface AuthStore {
  isAuthenticated: boolean;
  user: any | null;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, fullName: string) => Promise<void>;
  logout: () => Promise<void>;
  checkAuth: () => void;
}

export const useAuthStore = create<AuthStore>((set) => ({
  isAuthenticated: false,
  user: null,

  login: async (email: string, password: string) => {
    const response = await authAPI.login(email, password);
    authAPI.setToken(response.access_token);
    set({ isAuthenticated: true, user: { email } });
  },

  register: async (email: string, password: string, fullName: string) => {
    const response = await authAPI.register(email, password, fullName);
    authAPI.setToken(response.access_token);
    set({ isAuthenticated: true, user: { email, full_name: fullName } });
  },

  logout: async () => {
    await authAPI.logout();
    set({ isAuthenticated: false, user: null });
  },

  checkAuth: () => {
    const authenticated = authAPI.isAuthenticated();
    set({ isAuthenticated: authenticated });
  },
}));
