import React from 'react';
import { WifiOff, RefreshCw, ShieldAlert, KeyRound, CheckCircle2, Clock, Trash2 } from 'lucide-react';
import { useOfflineQueueStore, OfflinePunchItem } from '@/core/offline/offline-queue-store';
import { StoredOfflineCredential } from '@/core/offline/offline-crypto';

export interface OfflineContingencyPanelProps {
  storedCredential?: StoredOfflineCredential | null;
  onProvisionCredential?: () => void;
  className?: string;
}

export const OfflineContingencyPanel: React.FC<OfflineContingencyPanelProps> = ({
  storedCredential,
  onProvisionCredential,
  className = '',
}) => {
  const {
    queue,
    isSyncing,
    syncError,
    lastSyncedCount,
    isOfflineMode,
    toggleOfflineMode,
    syncQueue,
    clearQueue,
    removePunch,
  } = useOfflineQueueStore();

  const handleSync = async () => {
    if (queue.length === 0 || isSyncing) return;
    await syncQueue();
  };

  const isCredentialValid = !!storedCredential;
  const expiraEm = storedCredential?.expira_em
    ? new Date(storedCredential.expira_em).toLocaleDateString('pt-BR', {
        day: '2-digit',
        month: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
      })
    : null;

  return (
    <div
      className={`rounded-2xl bg-white dark:bg-slate-900/90 border border-slate-200/80 dark:border-slate-800 p-5 shadow-sm backdrop-blur-sm ${className}`}
    >
      {/* Topo do Painel */}
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-[#5646CE]/10 dark:bg-[#5646CE]/20 flex items-center justify-center text-[#5646CE] dark:text-indigo-400">
            <WifiOff className="w-4 h-4" />
          </div>
          <div>
            <h3 className="font-display font-bold text-sm text-slate-900 dark:text-white">
              Contingência Offline & Sincronização em Lote
            </h3>
            <p className="text-[11px] text-slate-500 font-mono">
              Portaria MTP 671 • Credencial Assinada (ADR-004)
            </p>
          </div>
        </div>

        {/* Toggle Modo Offline */}
        <div className="flex items-center gap-2">
          <label
            htmlFor="toggle-modo-offline"
            className="text-xs font-mono text-slate-600 dark:text-slate-300 cursor-pointer"
          >
            Forçar Modo Offline:
          </label>
          <button
            id="toggle-modo-offline"
            type="button"
            role="switch"
            aria-checked={isOfflineMode}
            onClick={toggleOfflineMode}
            className={`relative inline-flex h-5 w-9 shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none focus:ring-2 focus:ring-[#FF4800] ${
              isOfflineMode ? 'bg-[#FF4800]' : 'bg-slate-300 dark:bg-slate-700'
            }`}
          >
            <span
              className={`pointer-events-none inline-block h-4 w-4 transform rounded-full bg-white shadow-sm ring-0 transition duration-200 ease-in-out ${
                isOfflineMode ? 'translate-x-4' : 'translate-x-0'
              }`}
            />
          </button>
        </div>
      </div>

      {/* Grid de Métricas de Contingência */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 mb-4 font-mono text-xs">
        {/* Card 1: Fila Retida */}
        <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200/80 dark:border-slate-800">
          <div className="text-[10px] text-slate-500 uppercase tracking-wider">Fila Local</div>
          <div className="text-xl font-bold text-slate-900 dark:text-white mt-1">
            {queue.length}
          </div>
          <div className="text-[10px] text-slate-400">batidas retidas</div>
        </div>

        {/* Card 2: Credencial Assinada */}
        <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200/80 dark:border-slate-800">
          <div className="text-[10px] text-slate-500 uppercase tracking-wider">Credencial</div>
          <div
            className={`text-xs font-bold mt-1 flex items-center gap-1 ${
              isCredentialValid ? 'text-[#288333] dark:text-[#79DCA6]' : 'text-amber-600'
            }`}
          >
            {isCredentialValid ? (
              <>
                <CheckCircle2 className="w-3.5 h-3.5" />
                <span>Ativa (72h)</span>
              </>
            ) : (
              <>
                <ShieldAlert className="w-3.5 h-3.5" />
                <span>Não Ativa</span>
              </>
            )}
          </div>
          <div className="text-[10px] text-slate-400 truncate">
            {expiraEm ? `Expira: ${expiraEm}` : 'Requer login'}
          </div>
        </div>

        {/* Card 3: Criptografia */}
        <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200/80 dark:border-slate-800">
          <div className="text-[10px] text-slate-500 uppercase tracking-wider">Segurança</div>
          <div className="text-xs font-bold text-[#5646CE] dark:text-indigo-400 mt-1">
            PBKDF2 / AES-GCM
          </div>
          <div className="text-[10px] text-slate-400">Zero senha em claro</div>
        </div>

        {/* Card 4: Sincronizados */}
        <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200/80 dark:border-slate-800">
          <div className="text-[10px] text-slate-500 uppercase tracking-wider">Último Lote</div>
          <div className="text-xl font-bold text-[#46C655] mt-1">{lastSyncedCount}</div>
          <div className="text-[10px] text-slate-400">confirmados</div>
        </div>
      </div>

      {/* Alerta de Erro de Sincronização se houver */}
      {syncError && (
        <div className="mb-4 p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-600 dark:text-rose-400 text-xs font-mono flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 shrink-0" />
            <span>{syncError}</span>
          </div>
          <button
            type="button"
            onClick={handleSync}
            className="text-xs underline hover:text-rose-700 cursor-pointer"
          >
            Tentar novamente
          </button>
        </div>
      )}

      {/* Lista / Preview das Batidas Retidas na Fila */}
      {queue.length > 0 ? (
        <div className="space-y-2 mb-4">
          <div className="flex items-center justify-between text-xs font-mono text-slate-500 dark:text-slate-400">
            <span>Marcações Aguardando Sincronização:</span>
            <button
              type="button"
              onClick={clearQueue}
              className="text-[11px] text-rose-500 hover:text-rose-700 flex items-center gap-1 cursor-pointer"
            >
              <Trash2 className="w-3 h-3" />
              <span>Limpar Fila</span>
            </button>
          </div>

          <div className="max-h-48 overflow-y-auto space-y-1.5 pr-1 font-mono text-xs">
            {queue.map((item: OfflinePunchItem) => (
              <div
                key={item.idempotency_key}
                className="flex items-center justify-between p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200/60 dark:border-slate-800 text-slate-800 dark:text-slate-200"
              >
                <div className="flex items-center gap-2">
                  <Clock className="w-3.5 h-3.5 text-[#FF4800]" />
                  <span className="font-semibold">
                    {new Date(item.data_hora_marcacao).toLocaleTimeString('pt-BR', {
                      hour: '2-digit',
                      minute: '2-digit',
                      second: '2-digit',
                    })}
                  </span>
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-300">
                    Tipo {item.tipo_coletor}
                  </span>
                  <span className="text-[10px] text-slate-400 truncate max-w-[120px]">
                    {item.marcador_monotonico}
                  </span>
                </div>

                <div className="flex items-center gap-2">
                  {item.assinatura_offline && (
                    <span className="text-[10px] font-semibold text-[#288333] dark:text-[#79DCA6] px-1.5 py-0.5 rounded bg-[#46C655]/10 border border-[#46C655]/30">
                      Assinada (HMAC)
                    </span>
                  )}
                  <button
                    type="button"
                    onClick={() => removePunch(item.idempotency_key)}
                    className="text-slate-400 hover:text-rose-500 transition cursor-pointer"
                    title="Remover batida da fila"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : (
        <div className="py-4 text-center text-xs font-mono text-slate-400 dark:text-slate-500 border border-dashed border-slate-200 dark:border-slate-800 rounded-xl mb-4">
          Nenhuma marcação retida no momento. Todas as batidas estão sincronizadas com o razão fiscal.
        </div>
      )}

      {/* Ações de Sincronização */}
      <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
        {!isCredentialValid && onProvisionCredential ? (
          <button
            type="button"
            onClick={onProvisionCredential}
            className="px-3.5 py-2 rounded-xl text-xs font-semibold text-[#141CC9] dark:text-indigo-400 bg-[#141CC9]/10 hover:bg-[#141CC9]/20 transition flex items-center gap-1.5 cursor-pointer"
          >
            <KeyRound className="w-3.5 h-3.5" />
            <span>Provisionar Credencial Offline</span>
          </button>
        ) : (
          <div className="text-[11px] font-mono text-slate-400 flex items-center gap-1">
            <CheckCircle2 className="w-3.5 h-3.5 text-[#46C655]" />
            <span>Dispositivo credenciado para batidas sem conexão</span>
          </div>
        )}

        <button
          id="btn-sincronizar-lote"
          type="button"
          onClick={handleSync}
          disabled={queue.length === 0 || isSyncing}
          className={`px-4 py-2 rounded-xl text-xs font-semibold flex items-center gap-2 transition cursor-pointer ${
            queue.length > 0 && !isSyncing
              ? 'bg-[#141CC9] text-white hover:bg-[#0f15a3] shadow-md shadow-indigo-500/20'
              : 'bg-slate-100 dark:bg-slate-800 text-slate-400 dark:text-slate-500 cursor-not-allowed'
          }`}
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isSyncing ? 'animate-spin' : ''}`} />
          <span>
            {isSyncing ? 'Sincronizando Lote...' : `Sincronizar Lote (${queue.length})`}
          </span>
        </button>
      </div>
    </div>
  );
};
