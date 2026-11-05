import React, { useState, useEffect } from 'react';
import { Fingerprint, Eye, EyeOff, CheckCircle2, AlertTriangle, RefreshCw, Lock, AtSign } from 'lucide-react';
import { useOfflineQueueStore } from '@/core/store/offline-queue-store';
import { useAuthStore } from '@/core/auth/auth-store';
import { apiClient, ApiError } from '@/core/api/client';

/**
 * Tela de Bater Ponto Minimalista (Spec 005 — RF-001..RF-006).
 * Exibe exclusivamente: identificador do usuário logado, senha de confirmação,
 * data atual, horário ao vivo e o botão "Registrar". Sem comprovantes, hashes
 * ou telemetria fiscal (disponíveis apenas no espelho/auditoria).
 */
export const PunchClockPage: React.FC = () => {
  const user = useAuthStore((s) => s.user);
  const [time, setTime] = useState(new Date());
  const [senha, setSenha] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{ text: string; provisional: boolean } | null>(null);

  const { queue, isSyncing, syncError, addOfflinePunch, syncQueue } = useOfflineQueueStore();

  useEffect(() => {
    const timer = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    if (!feedback) return;
    const t = setTimeout(() => setFeedback(null), 5000);
    return () => clearTimeout(t);
  }, [feedback]);

  const hhmm = (d: Date) => d.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });

  const handlePunch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!senha || loading) return;

    setLoading(true);
    setErrorMessage(null);
    setFeedback(null);

    const agora = new Date();
    const pad = (n: number) => String(n).padStart(2, '0');
    const isoLocal = `${agora.getFullYear()}-${pad(agora.getMonth() + 1)}-${pad(agora.getDate())}T${pad(agora.getHours())}:${pad(agora.getMinutes())}:${pad(agora.getSeconds())}-03:00`;

    const payload = {
      // O backend vincula a batida ao colaborador do token JWT (bloqueio de acesso cruzado)
      colaborador_id: user?.colaborador_id ?? null,
      senha,
      tipo_coletor: '02',
      indicador_conexao: '0',
      latitude: null,
      longitude: null,
      precisao_gps: 10.0,
      foto_base64: null,
      idempotency_key: `punch_${Date.now()}_${Math.random().toString(36).substring(2, 9)}`,
      marcador_monotonico: String(Date.now()),
      data_hora_marcacao: isoLocal,
      device_id: 'web-browser-react',
    };

    const enqueueOffline = () => {
      addOfflinePunch({ ...payload, indicador_conexao: '1' });
      setFeedback({
        text: `Sem conexão: marcação das ${hhmm(agora)} guardada e será sincronizada automaticamente.`,
        provisional: true,
      });
      setSenha('');
    };

    if (!navigator.onLine) {
      enqueueOffline();
      setLoading(false);
      return;
    }

    try {
      await apiClient('/api/ponto/registrar', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      setFeedback({ text: `Ponto registrado com sucesso às ${hhmm(agora)}`, provisional: false });
      setSenha('');
    } catch (err: any) {
      const isNetworkFailure =
        !(err instanceof ApiError) || [502, 503, 504].includes(err.status);
      if (isNetworkFailure) {
        enqueueOffline();
      } else {
        setErrorMessage(err.message);
      }
    } finally {
      setLoading(false);
    }
  };

  const handleSync = async () => {
    const res = await syncQueue();
    if (res.success && res.synced > 0) {
      setFeedback({ text: `${res.synced} marcação(ões) sincronizada(s) com sucesso.`, provisional: false });
    }
  };

  return (
    <div className="min-h-[calc(100vh-14rem)] flex items-center justify-center">
      <div className="w-full max-w-md space-y-4">
        {queue.length > 0 && (
          <div className="p-3.5 rounded-2xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900/50 flex items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-amber-800 dark:text-amber-300 text-xs font-medium">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>
                <strong>{queue.length}</strong> marcação(ões) aguardando conexão
              </span>
            </div>
            <button
              type="button"
              onClick={handleSync}
              disabled={isSyncing}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-amber-600 hover:bg-amber-700 disabled:opacity-60 text-white transition cursor-pointer"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${isSyncing ? 'animate-spin' : ''}`} />
              {isSyncing ? 'Enviando…' : 'Sincronizar'}
            </button>
          </div>
        )}

        {syncError && (
          <div className="p-3 text-xs rounded-xl bg-rose-50 text-rose-700 dark:bg-rose-950/40 dark:text-rose-300 border border-rose-200 dark:border-rose-800">
            {syncError}
          </div>
        )}

        <form
          onSubmit={handlePunch}
          className="rounded-2xl bg-white/90 dark:bg-slate-900/90 border border-slate-200/80 dark:border-slate-800 shadow-xl backdrop-blur-md p-7 sm:p-9 space-y-6"
        >
          {/* Data & Horário ao vivo */}
          <div className="text-center space-y-1">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-500 dark:text-slate-400 capitalize">
              {time.toLocaleDateString('pt-BR', { weekday: 'long', day: '2-digit', month: 'long', year: 'numeric' })}
            </p>
            <div className="font-mono text-6xl sm:text-7xl font-medium tracking-tight text-slate-900 dark:text-white tabular-nums">
              {time.toLocaleTimeString('pt-BR')}
            </div>
          </div>

          {/* Identificador (login) */}
          <div>
            <label htmlFor="ponto-login" className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
              Login
            </label>
            <div className="relative">
              <AtSign className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
              <input
                id="ponto-login"
                type="email"
                readOnly
                value={user?.email ?? ''}
                className="w-full rounded-xl bg-slate-100 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 pl-10 pr-4 py-2.5 text-sm text-slate-700 dark:text-slate-200 cursor-not-allowed"
              />
            </div>
          </div>

          {/* Senha de confirmação */}
          <div>
            <label htmlFor="ponto-senha" className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
              Senha
            </label>
            <div className="relative">
              <Lock className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
              <input
                id="ponto-senha"
                type={showPassword ? 'text' : 'password'}
                required
                autoFocus
                autoComplete="current-password"
                value={senha}
                onChange={(e) => setSenha(e.target.value)}
                placeholder="Confirme sua senha"
                className="w-full rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 pl-10 pr-10 py-2.5 text-sm text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:border-[#FF4800] focus:ring-2 focus:ring-[#FF4800]/15 transition"
              />
              <button
                type="button"
                onClick={() => setShowPassword((v) => !v)}
                aria-label="Exibir ou ocultar senha"
                className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-[#FF4800] transition cursor-pointer"
              >
                {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          {errorMessage && (
            <div className="p-3 rounded-xl text-xs font-medium bg-rose-50 dark:bg-rose-950/40 text-rose-800 dark:text-rose-300 border border-rose-200 dark:border-rose-800 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>{errorMessage}</span>
            </div>
          )}

          {feedback && (
            <div
              role="status"
              className={`p-3 rounded-xl text-xs font-semibold flex items-center gap-2 border ${
                feedback.provisional
                  ? 'bg-amber-50 dark:bg-amber-950/30 text-amber-800 dark:text-amber-300 border-amber-200 dark:border-amber-900/50'
                  : 'bg-emerald-50 dark:bg-emerald-950/30 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-900/50'
              }`}
            >
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>{feedback.text}</span>
            </div>
          )}

          {/* Ação principal */}
          <button
            type="submit"
            disabled={loading || !senha}
            className="w-full py-3.5 rounded-xl bg-[#FF4800] hover:bg-[#E03E00] disabled:opacity-60 text-white font-bold text-base shadow-lg shadow-[#FF4800]/25 transition flex items-center justify-center gap-2 cursor-pointer"
          >
            <Fingerprint className={`w-5 h-5 ${loading ? 'animate-pulse' : ''}`} />
            {loading ? 'Registrando…' : 'Registrar'}
          </button>
        </form>
      </div>
    </div>
  );
};
