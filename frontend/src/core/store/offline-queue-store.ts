import { create } from 'zustand';

export interface OfflinePunchPayload {
  colaborador_id: number;
  senha?: string;
  tipo_coletor: string;
  indicador_conexao: string;
  latitude: number | null;
  longitude: number | null;
  precisao_gps: number;
  foto_base64: string | null;
  justificativa?: string;
  idempotency_key: string;
  marcador_monotonico: number;
  data_hora_marcacao: string;
  device_id: string;
}

export interface OfflinePunchItem extends OfflinePunchPayload {
  captured_at: string;
}

interface OfflineQueueState {
  queue: OfflinePunchItem[];
  isSyncing: boolean;
  syncError: string | null;
  lastSyncedCount: number;
  isOfflineMode: boolean;
  toggleOfflineMode: () => void;
  addOfflinePunch: (item: OfflinePunchPayload) => void;
  removePunch: (idempotencyKey: string) => void;
  clearQueue: () => void;
  syncQueue: (token?: string) => Promise<{ success: boolean; synced: number; error?: string }>;
}

const STORAGE_KEY = 'kairos_offline_punch_queue';

function loadStoredQueue(): OfflinePunchItem[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

function persistQueue(queue: OfflinePunchItem[]) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(queue));
  } catch (err) {
    console.error('Falha ao persistir fila offline no localStorage', err);
  }
}

export const useOfflineQueueStore = create<OfflineQueueState>((set, get) => ({
  queue: loadStoredQueue(),
  isSyncing: false,
  syncError: null,
  lastSyncedCount: 0,
  isOfflineMode: !navigator.onLine,

  toggleOfflineMode: () => {
    set((state) => ({ isOfflineMode: !state.isOfflineMode }));
  },

  addOfflinePunch: (punch: OfflinePunchPayload) => {
    const newItem: OfflinePunchItem = {
      ...punch,
      captured_at: new Date().toISOString(),
    };
    const nextQueue = [...get().queue, newItem];
    persistQueue(nextQueue);
    set({ queue: nextQueue });
  },

  removePunch: (idempotencyKey: string) => {
    const nextQueue = get().queue.filter((i) => i.idempotency_key !== idempotencyKey);
    persistQueue(nextQueue);
    set({ queue: nextQueue });
  },

  clearQueue: () => {
    persistQueue([]);
    set({ queue: [] });
  },

  syncQueue: async (token?: string) => {
    const currentQueue = get().queue;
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

      // Envia em lote para a rota de sincronização offline
      const res = await fetch('/api/ponto/sincronizar-offline', {
        method: 'POST',
        headers,
        body: JSON.stringify({
          pacote: currentQueue.map((item) => ({
            ...item,
            indicador_conexao: '1', // Sincronização offline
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
      const syncedCount = data.processados || currentQueue.length;

      persistQueue([]);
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
}));
