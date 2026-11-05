import { create } from 'zustand';
import { apiClient } from '@/core/api/client';

export type UserRole = 'colaborador' | 'gestor' | 'admin';

export interface AuthUser {
  id: number;
  email: string;
  role: UserRole;
  colaborador_id: number | null;
  colaborador_nome: string | null;
  termo_lgpd_aceito: boolean;
}

interface AuthState {
  token: string | null;
  user: AuthUser | null;
  setSession: (token: string, user: AuthUser) => void;
  acceptLgpd: () => Promise<void>;
  logout: () => Promise<void>;
}

const TOKEN_KEY = 'access_token';
const USER_KEY = 'kairos_auth_user';

function loadStoredToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

function loadStoredUser(): AuthUser | null {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as AuthUser) : null;
  } catch {
    return null;
  }
}

export const useAuthStore = create<AuthState>((set, get) => ({
  token: loadStoredToken(),
  user: loadStoredUser(),

  setSession: (token: string, user: AuthUser) => {
    try {
      localStorage.setItem(TOKEN_KEY, token);
      localStorage.setItem(USER_KEY, JSON.stringify(user));
    } catch {
      // Ignore storage errors
    }
    set({ token, user });
  },

  acceptLgpd: async () => {
    await apiClient('/api/lgpd/consentimento', {
      method: 'POST',
      body: JSON.stringify({ versao_termo: '1.0-2026' }),
    });
    const current = get().user;
    if (current) {
      const updated = { ...current, termo_lgpd_aceito: true };
      try {
        localStorage.setItem(USER_KEY, JSON.stringify(updated));
      } catch {
        // Ignore
      }
      set({ user: updated });
    }
  },

  logout: async () => {
    try {
      await fetch('/api/auth/logout', { method: 'POST' });
    } catch {
      // Ignore network errors on logout
    }
    try {
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(USER_KEY);
    } catch {
      // Ignore
    }
    set({ token: null, user: null });
  },
}));

