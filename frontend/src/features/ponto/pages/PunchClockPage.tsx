import React, { useState, useEffect } from 'react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { Clock, Fingerprint, ShieldCheck, CheckCircle2, Wifi, WifiOff, RefreshCw, AlertTriangle } from 'lucide-react';
import { useOfflineQueueStore } from '@/core/store/offline-queue-store';
import { apiClient } from '@/core/api/client';

export const PunchClockPage: React.FC = () => {
  const [time, setTime] = useState(new Date());
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [lastPunch, setLastPunch] = useState<{
    nsr?: number | string;
    time: string;
    hash?: string;
    isProvisional?: boolean;
    marcador?: number;
  } | null>(null);

  const {
    queue,
    isOfflineMode,
    isSyncing,
    syncError,
    toggleOfflineMode,
    addOfflinePunch,
    syncQueue
  } = useOfflineQueueStore();

  useEffect(() => {
    const timer = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  const handlePunch = async () => {
    setLoading(true);
    setErrorMessage(null);

    const agora = new Date();
    const pad = (n: number) => String(n).padStart(2, '0');
    const isoLocal = `${agora.getFullYear()}-${pad(agora.getMonth() + 1)}-${pad(agora.getDate())}T${pad(agora.getHours())}:${pad(agora.getMinutes())}:${pad(agora.getSeconds())}-03:00`;
    const idempotencyKey = `punch_${Date.now()}_${Math.random().toString(36).substring(2, 9)}`;
    const marcador = Date.now();

    const payload = {
      colaborador_id: 1, // padrão ativo
      tipo_coletor: '02', // Web
      indicador_conexao: isOfflineMode ? '1' : '0',
      latitude: null,
      longitude: null,
      precisao_gps: 10.0,
      foto_base64: null,
      idempotency_key: idempotencyKey,
      marcador_monotonico: marcador,
      data_hora_marcacao: isoLocal,
      device_id: 'web-browser-react',
    };

    if (isOfflineMode) {
      addOfflinePunch(payload);
      setLastPunch({
        time: agora.toLocaleTimeString('pt-BR'),
        isProvisional: true,
        marcador,
      });
      setLoading(false);
      return;
    }

    try {
      const data = await apiClient('/api/ponto/registrar', {
        method: 'POST',
        body: JSON.stringify(payload),
      });

      setLastPunch({
        nsr: data.nsr,
        time: data.data_hora_gravacao ? data.data_hora_gravacao.slice(11, 19) : agora.toLocaleTimeString('pt-BR'),
        hash: data.hash_sha256,
        isProvisional: false,
      });
    } catch (err: any) {
      // Falha de rede: guarda na fila offline automaticamente (FR-008)
      addOfflinePunch(payload);
      setLastPunch({
        time: agora.toLocaleTimeString('pt-BR'),
        isProvisional: true,
        marcador,
      });
      setErrorMessage(`Conexão instável (${err.message}). Batida salva com segurança na fila offline.`);
    } finally {
      setLoading(false);
    }
  };

  const handleSync = async () => {
    const res = await syncQueue();
    if (res.success && res.synced > 0) {
      setErrorMessage(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
            Registro de Ponto Eletrônico (REP-P)
          </h1>
          <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">
            Marcação de ponto com carimbo de tempo NTP e encadeamento criptográfico inviolável.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={toggleOfflineMode}
            className={`px-3 py-1 rounded-full text-xs font-semibold flex items-center gap-1.5 transition-colors ${
              isOfflineMode
                ? 'bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300 border border-amber-300'
                : 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300 border border-emerald-300'
            }`}
          >
            {isOfflineMode ? (
              <>
                <WifiOff className="w-3.5 h-3.5" /> Modo Offline Ativo
              </>
            ) : (
              <>
                <Wifi className="w-3.5 h-3.5" /> Modo Online (NTP)
              </>
            )}
          </button>
          <Badge variant="blue">
            <ShieldCheck className="w-3.5 h-3.5 inline mr-1" />
            Portaria MTP 671
          </Badge>
        </div>
      </div>

      {queue.length > 0 && (
        <div className="p-4 rounded-2xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900/50 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-amber-800 dark:text-amber-300 text-sm font-medium">
            <AlertTriangle className="w-4 h-4 flex-shrink-0 text-amber-600 dark:text-amber-400" />
            <span>
              Você possui <strong>{queue.length}</strong> marcação(ões) pendente(s) na fila local offline.
            </span>
          </div>
          <Button
            size="sm"
            onClick={handleSync}
            disabled={isSyncing}
            className="flex items-center justify-center gap-2 bg-amber-600 hover:bg-amber-700 text-white"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isSyncing ? 'animate-spin' : ''}`} />
            {isSyncing ? 'Sincronizando...' : 'Sincronizar Fila Agora'}
          </Button>
        </div>
      )}

      {syncError && (
        <div className="p-3 text-xs rounded-xl bg-red-50 text-red-700 dark:bg-red-950/40 dark:text-red-300 border border-red-200">
          {syncError}
        </div>
      )}

      {errorMessage && (
        <div className="p-3 text-xs rounded-xl bg-amber-50 text-amber-800 dark:bg-amber-950/40 dark:text-amber-300 border border-amber-200">
          {errorMessage}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Terminal de Registro Central */}
        <Card className="lg:col-span-2 flex flex-col items-center justify-center py-12 text-center border-slate-200/80 dark:border-slate-800">
          <div className="w-16 h-16 rounded-2xl bg-orange-100 dark:bg-orange-950/40 text-[#FF4800] flex items-center justify-center mb-4">
            <Clock className="w-8 h-8" />
          </div>

          <div className="font-mono text-5xl md:text-6xl font-bold tracking-tight text-slate-900 dark:text-white">
            {time.toLocaleTimeString('pt-BR')}
          </div>
          <p className="text-sm text-slate-500 font-medium capitalize mt-1">
            {time.toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}
          </p>

          <div className="mt-8 flex flex-col sm:flex-row gap-4 w-full max-w-md">
            <Button
              onClick={handlePunch}
              disabled={loading}
              size="lg"
              className="flex-1 flex items-center justify-center gap-2 text-base font-bold bg-[#FF4800] hover:bg-[#FF671C] text-white shadow-lg shadow-orange-500/20"
            >
              <Fingerprint className={`w-5 h-5 ${loading ? 'animate-pulse' : ''}`} />
              {loading ? 'Gravando no Razão...' : 'Registrar Ponto'}
            </Button>
          </div>

          <p className="text-xs text-slate-400 mt-4">
            {isOfflineMode
              ? 'Modo Offline: o recibo provisório será gerado e sincronizado quando a conexão for restabelecida.'
              : 'Ao registrar, seus metadados de telemetria e carimbo oficial serão selados sob a Portaria 671.'}
          </p>
        </Card>

        {/* Telemetria e Comprovante */}
        <div className="space-y-6">
          <Card>
            <h3 className="font-display font-bold text-lg text-slate-900 dark:text-white mb-3">
              Status da Telemetria
            </h3>
            <div className="space-y-3">
              <div className="flex justify-between items-center text-sm">
                <span className="text-slate-500">Conexão:</span>
                <span className="font-medium text-slate-800 dark:text-slate-200">
                  {isOfflineMode ? 'Contingência Offline' : 'Online'}
                </span>
              </div>
              <div className="flex justify-between items-center text-sm">
                <span className="text-slate-500">Tipo de Coletor:</span>
                <span className="font-mono font-semibold text-slate-800 dark:text-slate-200">02 (Web)</span>
              </div>
              <div className="flex justify-between items-center text-sm">
                <span className="text-slate-500">Fila Offline:</span>
                <span className="font-mono font-bold text-slate-800 dark:text-slate-200">
                  {queue.length} pendente(s)
                </span>
              </div>
            </div>
          </Card>

          {lastPunch && (
            <Card
              className={
                lastPunch.isProvisional
                  ? 'border-amber-300 dark:border-amber-900/60 bg-amber-50/40 dark:bg-amber-950/20'
                  : 'border-emerald-200 dark:border-emerald-900/60 bg-emerald-50/30 dark:bg-emerald-950/20'
              }
            >
              <div
                className={`flex items-center gap-2 font-bold text-sm mb-2 ${
                  lastPunch.isProvisional
                    ? 'text-amber-800 dark:text-amber-300'
                    : 'text-emerald-700 dark:text-emerald-400'
                }`}
              >
                <CheckCircle2 className="w-4 h-4" />
                {lastPunch.isProvisional
                  ? 'Recibo Provisório Offline Gerado!'
                  : 'Comprovante Oficial Portaria 671!'}
              </div>
              <div className="space-y-1 text-xs">
                {lastPunch.nsr ? (
                  <div className="flex justify-between">
                    <span className="text-slate-500">NSR Fiscal:</span>
                    <span className="font-mono font-bold text-slate-800 dark:text-slate-200">
                      #{lastPunch.nsr}
                    </span>
                  </div>
                ) : (
                  <div className="flex justify-between">
                    <span className="text-slate-500">Marcador Monotônico:</span>
                    <span className="font-mono font-bold text-amber-700 dark:text-amber-300">
                      {lastPunch.marcador}
                    </span>
                  </div>
                )}
                <div className="flex justify-between">
                  <span className="text-slate-500">Horário:</span>
                  <span className="font-mono text-slate-800 dark:text-slate-200">{lastPunch.time}</span>
                </div>
                {lastPunch.hash && (
                  <div className="mt-2 pt-2 border-t border-emerald-200 dark:border-emerald-900/40">
                    <span className="text-slate-500 block mb-1">Hash SHA-256:</span>
                    <span className="font-mono text-[10px] break-all text-slate-600 dark:text-slate-400 block bg-white/60 dark:bg-black/30 p-1.5 rounded-lg">
                      {lastPunch.hash}
                    </span>
                  </div>
                )}
                {lastPunch.isProvisional && (
                  <p className="text-[10px] text-amber-700 dark:text-amber-400 mt-2 italic">
                    Conforme Art. 78 da Portaria 671, o NSR definitivo será atribuído após sincronização com o REP-P.
                  </p>
                )}
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
};
