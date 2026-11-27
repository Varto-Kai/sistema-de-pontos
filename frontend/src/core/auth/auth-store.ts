import { create } from 'zustand';
import { apiClient, setAuthRefreshHooks } from '@/core/api/client';
import { getOrCreateDeviceId } from '@/core/offline/device-id';
import { sealSecret, type StoredOfflineCredential } from '@/core/offline/offline-crypto';
import { useOfflineQueueStore } from '@/core/store/offline-queue-store';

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
  clearLocalSession: () => void;
  provisionOfflineCredential: (senha: string) => Promise<StoredOfflineCredential | null>;
  acceptLgpd: () => Promise<void>;
  logout: () => Promise<void>;
}

const TOKEN_KEY = 'access_token';
const USER_KEY = 'kairos_auth_user';
const CRED_PREFIX = 'kairos_offline_cred:v2:';

export function loadOfflineCredential(colaboradorId: number): StoredOfflineCredential | null {
  try {
    const raw = localStorage.getItem(`${CRED_PREFIX}${colaboradorId}`);
    return raw ? (JSON.parse(raw) as StoredOfflineCredential) : null;
  } catch {
    return null;
  }
}

export function saveOfflineCredential(cred: StoredOfflineCredential): void {
  try {
    localStorage.setItem(`${CRED_PREFIX}${cred.colaborador_id}`, JSON.stringify(cred));
  } catch (err) {
    console.error('Falha ao persistir credencial offline', err);
  }
}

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
    // Conecta a fila offline ao colaborador autenticado
    useOfflineQueueStore.getState().bindUser(user.colaborador_id);
    set({ token, user });
  },

  provisionOfflineCredential: async (senha: string): Promise<StoredOfflineCredential | null> => {
    const user = get().user;
    const token = get().token;
    if (!user?.colaborador_id || !token) return null;

    try {
      const deviceId = getOrCreateDeviceId();
      const res = await fetch('/api/ponto/credencial-offline', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        credentials: 'include',
        body: JSON.stringify({ senha, device_id: deviceId }),
      });

      if (!res.ok) {
        return null;
      }

      const data = await res.json();
      const sealed = await sealSecret(senha, data.segredo);
      const cred: StoredOfflineCredential = {
        credencial_id: data.credencial_id,
        colaborador_id: data.colaborador_id,
        device_id: data.device_id,
        expira_em: data.expira_em,
        sealed,
      };

      saveOfflineCredential(cred);
      return cred;
    } catch (err) {
      console.warn('Não foi possível provisionar credencial offline no momento:', err);
      return null;
    }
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

  clearLocalSession: () => {
    try {
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(USER_KEY);
    } catch {
      // Ignore
    }
    useOfflineQueueStore.getState().bindUser(null);
    set({ token: null, user: null });
  },

  logout: async () => {
    const token = get().token || loadStoredToken();
    try {
      await fetch('/api/auth/logout', {
        method: 'POST',
        headers: token ? { Authorization: `Bearer ${token}` } : undefined,
        credentials: 'include',
      });
    } catch {
      // Ignore network errors on logout
    }
    get().clearLocalSession();
  },
}));

setAuthRefreshHooks({
  onTokenRefreshed: (token, usuario) => {
    const currentUser = usuario ?? useAuthStore.getState().user;
    if (currentUser) {
      useAuthStore.getState().setSession(token, currentUser);
    } else {
      try {
        localStorage.setItem(TOKEN_KEY, token);
      } catch {
        // Ignore storage errors
      }
      useAuthStore.setState({ token });
    }
  },
  onAuthFailure: () => {
    useAuthStore.getState().clearLocalSession();
  },
});
