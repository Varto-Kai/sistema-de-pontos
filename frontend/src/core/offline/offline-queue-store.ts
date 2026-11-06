import { create } from 'zustand';

export interface OfflinePunchPayload {
  colaborador_id: number | null;
  credencial_offline_id?: string | null;
  assinatura_offline?: string | null;
  tipo_coletor: string;
  tipo_marcador?: string;
  indicador_conexao: string;
  latitude: number | null;
  longitude: number | null;
  precisao_gps: number;
  foto_base64: string | null;
  justificativa?: string | null;
  idempotency_key: string;
  marcador_monotonico: string;
  data_hora_marcacao: string;
  device_id: string;
}

export interface OfflinePunchItem extends OfflinePunchPayload {
  captured_at: string;
}

export interface OfflineQueueState {
  currentColaboradorId: number | null;
  queue: OfflinePunchItem[];
  isSyncing: boolean;
  syncError: string | null;
  lastSyncedCount: number;
  isOfflineMode: boolean;
  bindUser: (colaboradorId: number | null) => void;
  toggleOfflineMode: () => void;
  setOfflineMode: (offline: boolean) => void;
  addOfflinePunch: (item: OfflinePunchPayload) => void;
  removePunch: (idempotencyKey: string) => void;
  clearQueue: () => void;
  syncQueue: (token?: string) => Promise<{ success: boolean; synced: number; error?: string }>;
}

export const MONOTONIC_COUNTER_KEY = 'kairos_rep_p_monotonic_seq_v2';

/**
 * Gera sequencial estritamente incremental persistido localmente
 * para ordenação causal determinística das batidas offline (Portaria 671).
 */
export function nextMonotonicSequence(): string {
  let current = 1000;
  try {
    const stored = localStorage.getItem(MONOTONIC_COUNTER_KEY);
    if (stored) {
      const parsed = parseInt(stored, 10);
      if (!isNaN(parsed)) current = parsed;
    }
  } catch {
    // Ignore
  }
  current += 1;
  try {
    localStorage.setItem(MONOTONIC_COUNTER_KEY, String(current));
  } catch {
    // Ignore
  }
  const perfNow = typeof performance !== 'undefined' ? Math.floor(performance.now()) : Date.now();
  return `MONO-${current}-${perfNow}`;
}

const STORAGE_PREFIX = 'kairos_offline_queue:v2:';
const LEGACY_STORAGE_KEY = 'kairos_offline_punch_queue';

function getStorageKey(colaboradorId: number | null): string {
  return `${STORAGE_PREFIX}${colaboradorId ?? 'anon'}`;
}

function purgeLegacyQueueIfPresent() {
  try {
    if (localStorage.getItem(LEGACY_STORAGE_KEY)) {
      console.warn('TASK-044: Removendo fila legada que continha senha em texto claro do localStorage.');
      localStorage.removeItem(LEGACY_STORAGE_KEY);
    }
  } catch {
    // Ignore storage errors
  }
}

function loadStoredQueue(colaboradorId: number | null): OfflinePunchItem[] {
  purgeLegacyQueueIfPresent();
  try {
    const raw = localStorage.getItem(getStorageKey(colaboradorId));
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

function persistQueue(colaboradorId: number | null, queue: OfflinePunchItem[]) {
  try {
    localStorage.setItem(getStorageKey(colaboradorId), JSON.stringify(queue));
  } catch (err) {
    console.error('Falha ao persistir fila offline no localStorage', err);
  }
}

export const useOfflineQueueStore = create<OfflineQueueState>((set, get) => {
  let initialColabId: number | null = null;
  try {
    const rawUser = localStorage.getItem('kairos_auth_user');
    if (rawUser) {
      const u = JSON.parse(rawUser);
      initialColabId = u.colaborador_id ?? null;
    }
  } catch {
    // Ignore
  }

  return {
    currentColaboradorId: initialColabId,
    queue: loadStoredQueue(initialColabId),
    isSyncing: false,
    syncError: null,
    lastSyncedCount: 0,
    isOfflineMode: typeof navigator !== 'undefined' ? !navigator.onLine : false,

    bindUser: (colaboradorId: number | null) => {
      set({
        currentColaboradorId: colaboradorId,
        queue: loadStoredQueue(colaboradorId),
        syncError: null,
      });
    },

    toggleOfflineMode: () => {
      set((state) => ({ isOfflineMode: !state.isOfflineMode }));
    },

    setOfflineMode: (offline: boolean) => {
      set({ isOfflineMode: offline });
    },

    addOfflinePunch: (punch: OfflinePunchPayload) => {
      const colabId = punch.colaborador_id ?? get().currentColaboradorId;
      const newItem: OfflinePunchItem = {
        ...punch,
        tipo_marcador: punch.tipo_marcador || punch.tipo_coletor,
        captured_at: new Date().toISOString(),
      };
      const nextQueue = [...get().queue, newItem];
      persistQueue(colabId, nextQueue);
      set({ queue: nextQueue });
    },

    removePunch: (idempotencyKey: string) => {
      const colabId = get().currentColaboradorId;
      const nextQueue = get().queue.filter((i) => i.idempotency_key !== idempotencyKey);
      persistQueue(colabId, nextQueue);
      set({ queue: nextQueue });
    },

    clearQueue: () => {
      const colabId = get().currentColaboradorId;
      persistQueue(colabId, []);
      set({ queue: [] });
    },

    syncQueue: async (token?: string) => {
      const currentQueue = get().queue;
      const colabId = get().currentColaboradorId;
      if (currentQueue.length === 0) {
        return { success: true, synced: 0 };
      }

      set({ isSyncing: true, syncError: null });

      try {
        const headers: Record<string, string> = {
          'Content-Type': 'application/json',
        };
        const authToken = token || localStorage.getItem('access_token');
        if (authToken) {
          headers['Authorization'] = `Bearer ${authToken}`;
        }

        const res = await fetch('/api/ponto/sincronizar', {
          method: 'POST',
          headers,
          body: JSON.stringify({
            batidas: currentQueue.map((item) => ({
              ...item,
              tipo_marcador: item.tipo_marcador || item.tipo_coletor,
              marcador_monotonico: String(item.marcador_monotonico),
              indicador_conexao: '1',
            })),
          }),
        });

        if (!res.ok) {
          const errData = await res.json().catch(() => ({}));
          const msg = errData.detail || `Erro HTTP ${res.status} ao sincronizar fila offline.`;
          set({ isSyncing: false, syncError: msg });
          return { success: false, synced: 0, error: msg };
        }

        const data = await res.json();
        const syncedCount = data.total_sincronizado ?? data.processados ?? currentQueue.length;

        persistQueue(colabId, []);
        set({
          queue: [],
          isSyncing: false,
          syncError: null,
          lastSyncedCount: syncedCount,
        });

        return { success: true, synced: syncedCount };
      } catch (err: any) {
        const msg = err.message || 'Falha de rede ao conectar com o servidor.';
        set({ isSyncing: false, syncError: msg });
        return { success: false, synced: 0, error: msg };
      }
    },
  };
});
