import React, { useState, useEffect } from 'react';
import {
  ShieldCheck,
  Wifi,
  WifiOff,
  RefreshCw,
  Server,
  Unplug,
  Settings,
  X,
  AlertTriangle,
  Lock,
  Battery,
} from 'lucide-react';
import {
  testEndpointConnectivity,
  type ConnectivityTestResult,
} from '../../../core/api/endpointResolver';
import { verifyMaintenancePin } from '../utils/kioskMaintenance';
import { EndpointConnectivityBanner } from './EndpointConnectivityBanner';

interface AdminPinModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
}

export const AdminPinModal: React.FC<AdminPinModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
}) => {
  const [pinInput, setPinInput] = useState('');
  const [error, setError] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleClose = () => {
    setPinInput('');
    setError(null);
    onClose();
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (verifyMaintenancePin(pinInput)) {
      setPinInput('');
      setError(null);
      onSuccess();
    } else {
      setError('PIN de administrador inválido.');
      setPinInput('');
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4 font-['Manrope']">
      <div className="w-full max-w-sm bg-[#0D1524] border border-[#1E2D44] rounded-3xl p-6 shadow-2xl space-y-5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-amber-500/10 text-amber-400 rounded-2xl border border-amber-500/20">
              <Lock className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-white">Acesso Administrativo</h2>
              <p className="text-[11px] text-slate-400">Informe o PIN de manutenção do Totem</p>
            </div>
          </div>
          <button
            type="button"
            onClick={handleClose}
            className="p-1.5 text-slate-400 hover:text-white rounded-xl"
            aria-label="Cancelar acesso administrativo"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <input
            type="password"
            inputMode="numeric"
            autoFocus
            value={pinInput}
            onChange={e => {
              setPinInput(e.target.value);
              setError(null);
            }}
            placeholder="••••"
            className="w-full px-4 py-3 bg-[#131E33] border border-[#1E2D44] rounded-xl text-center text-white text-xl tracking-[0.5em] font-['Fira_Code'] focus:outline-none focus:border-sky-500"
          />

          {error && (
            <div className="flex items-center gap-2 p-2.5 bg-rose-500/10 border border-rose-500/20 text-rose-300 rounded-xl text-xs">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <div className="flex gap-2.5">
            <button
              type="button"
              onClick={handleClose}
              className="flex-1 py-2.5 bg-[#131E33] hover:bg-[#1A2844] text-slate-300 font-semibold rounded-xl text-xs border border-[#1E2D44]"
            >
              Cancelar
            </button>
            <button
              type="submit"
              className="flex-1 py-2.5 bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold rounded-xl text-xs shadow-lg shadow-sky-500/20"
            >
              Desbloquear
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

interface KioskMaintenanceModalProps {
  isOpen: boolean;
  onClose: () => void;
  apiBaseUrl: string;
  isOnline: boolean;
  pendingOfflineCount: number;
  stationName: string;
  onEditEndpoint: () => void;
  onForceSync: () => Promise<void>;
  onOpenStationConfig: () => void;
  onUnpairStation: () => void;
}

export const KioskMaintenanceModal: React.FC<KioskMaintenanceModalProps> = ({
  isOpen,
  onClose,
  apiBaseUrl,
  isOnline,
  pendingOfflineCount,
  stationName,
  onEditEndpoint,
  onForceSync,
  onOpenStationConfig,
  onUnpairStation,
}) => {
  const [isTesting, setIsTesting] = useState(false);
  const [testResult, setTestResult] = useState<ConnectivityTestResult | null>(null);
  const [isSyncing, setIsSyncing] = useState(false);
  const [syncFeedback, setSyncFeedback] = useState<string | null>(null);
  const [batteryLevel, setBatteryLevel] = useState<string>('N/D');

  useEffect(() => {
    if (!isOpen) return;

    let cancelled = false;
    const readBattery = async () => {
      try {
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const battery = await (navigator as any).getBattery?.();
        if (!cancelled && battery && typeof battery.level === 'number') {
          const pct = Math.round(battery.level * 100);
          setBatteryLevel(`${pct}%${battery.charging ? ' (Carregando)' : ''}`);
        } else if (!cancelled) {
          setBatteryLevel('N/D');
        }
      } catch {
        if (!cancelled) {
          setBatteryLevel('N/D');
        }
      }
    };

    void readBattery();
    return () => {
      cancelled = true;
    };
  }, [isOpen]);

  if (!isOpen) return null;

  const handleTestConnection = async () => {
    setIsTesting(true);
    setTestResult(null);
    const result = await testEndpointConnectivity(apiBaseUrl);
    setTestResult(result);
    setIsTesting(false);
  };

  const handleForceSync = async () => {
    setIsSyncing(true);
    setSyncFeedback(null);
    try {
      await onForceSync();
      setSyncFeedback('Sincronização executada.');
    } catch {
      setSyncFeedback('Falha ao sincronizar fila offline.');
    } finally {
      setIsSyncing(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4 font-['Manrope']">
      <div className="w-full max-w-lg bg-[#0D1524] border border-[#1E2D44] rounded-3xl p-6 shadow-2xl space-y-5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-sky-500/10 text-sky-400 rounded-2xl border border-sky-500/20">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-white">Manutenção do Kiosk</h2>
              <p className="text-xs text-slate-400 truncate max-w-xs">{stationName}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-2 text-slate-400 hover:text-white hover:bg-[#131E33] rounded-xl transition-all"
            aria-label="Fechar painel de manutenção"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Telemetria do Terminal */}
        <div className="bg-[#131E33] border border-[#1E2D44] rounded-2xl p-4 space-y-3 text-xs">
          <div className="flex items-center justify-between">
            <span className="text-slate-400">Endpoint da API:</span>
            <span className="font-['Fira_Code'] text-sky-300 truncate max-w-[260px]" title={apiBaseUrl || 'Relativo'}>
              {apiBaseUrl || 'Relativo (origem atual)'}
            </span>
          </div>

          <div className="flex items-center justify-between">
            <span className="text-slate-400">Status de Rede:</span>
            <span
              className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full font-bold text-[11px] ${
                isOnline
                  ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                  : 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
              }`}
            >
              {isOnline ? <Wifi className="w-3 h-3" /> : <WifiOff className="w-3 h-3" />}
              {isOnline ? 'ONLINE' : 'OFFLINE'}
            </span>
          </div>

          <div className="flex items-center justify-between">
            <span className="text-slate-400">Fila Offline Pendente:</span>
            <span className="font-['Fira_Code'] font-bold text-white">
              {pendingOfflineCount} registro(s)
            </span>
          </div>

          <div className="flex items-center justify-between">
            <span className="text-slate-400">Nível de Bateria:</span>
            <span className="inline-flex items-center gap-1.5 font-['Fira_Code'] font-bold text-white">
              <Battery className="w-3.5 h-3.5 text-sky-400" />
              {batteryLevel}
            </span>
          </div>
        </div>

        <EndpointConnectivityBanner testResult={testResult} />

        {syncFeedback && (
          <div className="p-2.5 bg-sky-500/10 border border-sky-500/20 text-sky-300 rounded-xl text-xs">
            {syncFeedback}
          </div>
        )}

        {/* Ações de Manutenção */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
          <button
            type="button"
            onClick={handleTestConnection}
            disabled={isTesting}
            className="py-3 px-4 bg-[#131E33] hover:bg-[#1A2844] border border-[#1E2D44] text-sky-300 font-semibold rounded-xl text-xs flex items-center justify-center gap-2 transition-all disabled:opacity-50"
          >
            <Wifi className="w-4 h-4" />
            <span>{isTesting ? 'Testando...' : 'Testar Conexão'}</span>
          </button>

          <button
            type="button"
            onClick={onEditEndpoint}
            className="py-3 px-4 bg-[#131E33] hover:bg-[#1A2844] border border-[#1E2D44] text-white font-semibold rounded-xl text-xs flex items-center justify-center gap-2 transition-all"
          >
            <Server className="w-4 h-4 text-sky-400" />
            <span>Editar Endpoint</span>
          </button>

          <button
            type="button"
            onClick={handleForceSync}
            disabled={isSyncing}
            className="py-3 px-4 bg-[#131E33] hover:bg-[#1A2844] border border-[#1E2D44] text-emerald-300 font-semibold rounded-xl text-xs flex items-center justify-center gap-2 transition-all disabled:opacity-50"
          >
            <RefreshCw className={`w-4 h-4 ${isSyncing ? 'animate-spin' : ''}`} />
            <span>Forçar Sync Offline</span>
          </button>

          <button
            type="button"
            onClick={onOpenStationConfig}
            className="py-3 px-4 bg-[#131E33] hover:bg-[#1A2844] border border-[#1E2D44] text-slate-200 font-semibold rounded-xl text-xs flex items-center justify-center gap-2 transition-all"
          >
            <Settings className="w-4 h-4 text-slate-400" />
            <span>Pareamento da Estação</span>
          </button>
        </div>

        <div className="pt-3 border-t border-[#1E2D44] flex items-center justify-between">
          <button
            type="button"
            onClick={onUnpairStation}
            className="py-2 px-3 text-xs font-semibold text-rose-400 hover:text-rose-300 hover:bg-rose-500/10 rounded-xl flex items-center gap-1.5 transition-all"
          >
            <Unplug className="w-4 h-4" />
            <span>Desparear / Resetar Totem</span>
          </button>

          <button
            type="button"
            onClick={onClose}
            className="py-2 px-4 bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold rounded-xl text-xs"
          >
            Concluir
          </button>
        </div>
      </div>
    </div>
  );
};
