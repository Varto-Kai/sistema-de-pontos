import React, { useState, useEffect } from 'react';
import { Fingerprint, Eye, EyeOff, CheckCircle2, AlertTriangle, RefreshCw, Lock, AtSign } from 'lucide-react';
import { useOfflineQueueStore } from '@/core/store/offline-queue-store';
import { useAuthStore, loadOfflineCredential } from '@/core/auth/auth-store';
import { apiClient, ApiError } from '@/core/api/client';
import { getOrCreateDeviceId } from '@/core/offline/device-id';
import { openSecret, canonicalOfflineMessage, signOfflineMessage } from '@/core/offline/offline-crypto';

/**
 * Tela de Bater Ponto Minimalista (Spec 005 — RF-001..RF-006 & TASK-044/TASK-045).
 * Exibe exclusivamente: identificador do usuário logado, senha de confirmação,
 * data atual, horário ao vivo e o botão "Registrar". Sem comprovantes, hashes
 * ou telemetria fiscal (disponíveis apenas no espelho/auditoria).
 */
export const PunchClockPage: React.FC = () => {
  const user = useAuthStore((s) => s.user);
  const provisionOfflineCredential = useAuthStore((s) => s.provisionOfflineCredential);
  const [time, setTime] = useState(new Date());
  const [senha, setSenha] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{ text: string; provisional: boolean } | null>(null);
  const [justificativa, setJustificativa] = useState('');
  const [showJustificativaModal, setShowJustificativaModal] = useState(false);
  const [modalErro, setModalErro] = useState<string | null>(null);
  const [avisoAtraso, setAvisoAtraso] = useState<string | null>(null);

  const { queue, isSyncing, syncError, addOfflinePunch, syncQueue } = useOfflineQueueStore();

  useEffect(() => {
    if (!user?.colaborador_id) return;
    apiClient<any>(`/api/ponto/status-dia/${user.colaborador_id}`)
      .then((data) => {
        if (data?.proxima_etapa?.aviso_atraso || data?.proxima_etapa?.exige_justificativa) {
          setAvisoAtraso(
            data.proxima_etapa.aviso_atraso ||
              data.proxima_etapa.mensagem_aviso ||
              'marcação de ponto em atraso. Por favor justifique para que seu gestor faça avaliação posterior'
          );
        }
      })
      .catch(() => {});
  }, [user?.colaborador_id]);

  useEffect(() => {
    const timer = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    if (!feedback) return;
    const t = setTimeout(() => setFeedback(null), 5000);
    return () => clearTimeout(t);
  }, [feedback]);

  // Sincronização automática quando o navegador volta a ficar online
  useEffect(() => {
    const handleOnline = () => {
      syncQueue().catch(() => {});
    };
    window.addEventListener('online', handleOnline);
    return () => window.removeEventListener('online', handleOnline);
  }, [syncQueue]);

  const hhmm = (d: Date) => d.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });

  const handlePunch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!senha || loading) return;

    if (avisoAtraso && !justificativa.trim()) {
      setShowJustificativaModal(true);
      return;
    }

    setLoading(true);
    setErrorMessage(null);
    setFeedback(null);

    const agora = new Date();
    const pad = (n: number) => String(n).padStart(2, '0');
    const isoLocal = `${agora.getFullYear()}-${pad(agora.getMonth() + 1)}-${pad(agora.getDate())}T${pad(agora.getHours())}:${pad(agora.getMinutes())}:${pad(agora.getSeconds())}-03:00`;
    const deviceId = getOrCreateDeviceId();

    const enqueueOffline = async () => {
      if (!user?.colaborador_id) {
        setErrorMessage('Usuário sem identificador de colaborador ativo.');
        return;
      }

      const storedCred = loadOfflineCredential(user.colaborador_id);
      if (!storedCred) {
        setErrorMessage(
          'Dispositivo não provisionado para bater ponto offline. Conecte-se à internet uma vez para ativar a credencial.'
        );
        return;
      }

      try {
        // Valida localmente a senha e obtém a CryptoKey HMAC sem expor ou salvar a senha
        const hmacKey = await openSecret(senha, storedCred.sealed);

        const batidaBase = {
          colaborador_id: user.colaborador_id,
          tipo_coletor: '02',
          indicador_conexao: '1',
          latitude: null,
          longitude: null,
          precisao_gps: 10.0,
          foto_base64: null,
          idempotency_key: `punch_${Date.now()}_${Math.random().toString(36).substring(2, 9)}`,
          marcador_monotonico: String(Date.now()),
          data_hora_marcacao: isoLocal,
          device_id: storedCred.device_id,
        };

        const canonical = canonicalOfflineMessage(storedCred.credencial_id, batidaBase);
        const assinatura = await signOfflineMessage(hmacKey, canonical);

        // Enfileira batida assinada SEM senha em texto claro (TASK-044)
        addOfflinePunch({
          ...batidaBase,
          credencial_offline_id: storedCred.credencial_id,
          assinatura_offline: assinatura,
        });

        setFeedback({
          text: `Sem conexão: marcação das ${hhmm(agora)} guardada com segurança e assinada digitalmente.`,
          provisional: true,
        });
        setSenha('');
      } catch (err: any) {
        setErrorMessage(err.message || 'Senha incorreta para confirmação offline.');
      }
    };

    if (!navigator.onLine) {
      await enqueueOffline();
      setLoading(false);
      return;
    }

    try {
      await apiClient('/api/ponto/registrar', {
        method: 'POST',
        body: JSON.stringify({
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
          device_id: deviceId,
          justificativa: justificativa.trim() || null,
        }),
      });

      // Atualiza / renova credencial offline em background com a senha validada
      provisionOfflineCredential(senha).catch(() => {});

      setFeedback({ text: `Marcação registrada com sucesso às ${hhmm(agora)}`, provisional: false });
      setSenha('');
    } catch (err: any) {
      const isNetworkFailure =
        !(err instanceof ApiError) || [502, 503, 504].includes(err.status);
      if (isNetworkFailure) {
        await enqueueOffline();
      } else {
        if (err instanceof ApiError && err.status === 422) {
          setAvisoAtraso(err.message || 'marcação de ponto em atraso. Por favor justifique para que seu gestor faça avaliação posterior');
          setShowJustificativaModal(true);
        }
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
    <div id="aba-registro" className="min-h-[calc(100vh-14rem)] flex items-center justify-center">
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
          className="rounded-3xl bg-white dark:bg-[#0D1524] border border-slate-200/80 dark:border-[#1E2D44] shadow-xl p-7 sm:p-9 space-y-6"
        >
          {avisoAtraso && (
            <div id="card-justificativa-divergencia" className="p-3.5 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-300 dark:border-rose-800 text-rose-800 dark:text-rose-300 text-xs font-semibold flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0 text-rose-600" />
              <span id="justificativa-alerta-desc">{avisoAtraso}</span>
            </div>
          )}
          {/* Data & Horário ao vivo estilo Swiss Chronograph */}
          <div className="text-center space-y-1">
            <p className="text-xs font-mono font-semibold uppercase tracking-widest text-slate-400 capitalize">
              {time.toLocaleDateString('pt-BR', { weekday: 'long', day: '2-digit', month: 'long', year: 'numeric' })}
            </p>
            <div className="font-mono text-6xl sm:text-7xl font-bold tracking-tight text-slate-900 dark:text-white tabular-nums my-2">
              {time.toLocaleTimeString('pt-BR')}
            </div>
            <div className="inline-flex items-center gap-1.5 px-3 py-0.5 rounded-full text-[11px] font-mono text-emerald-500 bg-emerald-500/10 border border-emerald-500/20">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse"></span>
              Sincronizado NTP.br (UTC-3)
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
                className="w-full rounded-xl bg-slate-100 dark:bg-[#131E33] border border-slate-200 dark:border-[#1E2D44] pl-10 pr-4 py-2.5 text-sm text-slate-700 dark:text-slate-200 cursor-not-allowed font-mono text-xs"
              />
            </div>
          </div>

          {/* Senha de confirmação */}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label htmlFor="registro-senha-usuario" className="block text-xs font-semibold text-slate-700 dark:text-slate-300">
                Senha
              </label>
            </div>
            <div className="relative">
              <Lock className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
              <input
                id="registro-senha-usuario"
                name="ponto-senha"
                type={showPassword ? 'text' : 'password'}
                required
                autoFocus
                autoComplete="current-password"
                value={senha}
                onChange={(e) => setSenha(e.target.value)}
                placeholder="Confirme sua senha"
                className="w-full rounded-xl bg-slate-50 dark:bg-[#131E33] border border-slate-200 dark:border-[#1E2D44] pl-10 pr-10 py-2.5 text-sm text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:border-sky-500 focus:ring-1 focus:ring-sky-500/20 transition font-mono"
              />
              <button
                type="button"
                onClick={() => setShowPassword((v) => !v)}
                aria-label="Exibir ou ocultar senha"
                className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-sky-500 transition cursor-pointer"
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
              id="registro-feedback"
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
            id="btn-registrar-ponto"
            disabled={loading || !senha}
            className="w-full py-3.5 rounded-xl bg-sky-600 hover:bg-sky-500 disabled:opacity-60 text-white font-bold text-base shadow-md shadow-sky-600/25 transition flex items-center justify-center gap-2 cursor-pointer"
          >
            <Fingerprint className={`w-5 h-5 ${loading ? 'animate-pulse' : ''}`} />
            {loading ? 'Registrando…' : 'Registrar'}
          </button>
        </form>

        {showJustificativaModal && (
          <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs z-50 flex items-center justify-center p-4">
            <div id="modal-justificativa-atraso" className="hub-card max-w-md w-full p-6 space-y-4 shadow-2xl border border-rose-300 bg-white dark:bg-slate-900 rounded-2xl">
              <div className="flex items-center justify-between border-b pb-3 border-rose-100 dark:border-rose-900/50">
                <div className="flex items-center gap-2 text-rose-800 dark:text-rose-300 font-bold text-sm">
                  <AlertTriangle className="w-5 h-5 text-rose-600 shrink-0" />
                  <span>Aviso de Atraso de Ponto</span>
                </div>
                <button
                  type="button"
                  onClick={() => setShowJustificativaModal(false)}
                  className="w-7 h-7 rounded-full text-slate-400 hover:text-slate-600 flex items-center justify-center cursor-pointer"
                >
                  ✕
                </button>
              </div>

              <div className="p-3 bg-rose-50 dark:bg-rose-950/40 border border-rose-300 dark:border-rose-800 text-rose-800 dark:text-rose-300 rounded-xl text-xs font-semibold space-y-1">
                <p id="modal-justificativa-aviso-texto">{avisoAtraso || 'marcação de ponto em atraso. Por favor justifique para que seu gestor faça avaliação posterior'}</p>
                <p className="text-[11px] font-normal text-rose-700 dark:text-rose-400">
                  Horário estipulado: 08:00 (tolerância legal de 5 minutos excedida).
                </p>
              </div>

              {modalErro && (
                <div id="modal-justificativa-erro" className="p-2.5 rounded-xl bg-rose-100 dark:bg-rose-950/60 text-rose-800 dark:text-rose-300 text-xs font-semibold flex items-center gap-2 border border-rose-200 dark:border-rose-800">
                  <AlertTriangle className="w-4 h-4 shrink-0 text-rose-600" />
                  <span>{modalErro}</span>
                </div>
              )}

              <div className="space-y-1.5 text-xs">
                <label className="block font-semibold text-slate-700 dark:text-slate-300">
                  Justificativa (Opcional - Portaria 671):
                </label>
                <textarea
                  id="modal-input-justificativa-atraso"
                  rows={3}
                  value={justificativa}
                  onChange={(e) => {
                    setJustificativa(e.target.value);
                    if (modalErro) setModalErro(null);
                  }}
                  placeholder="Descreva o motivo do atraso para o seu gestor (ou registre sem justificativa)..."
                  className="w-full bg-white dark:bg-slate-800 border border-rose-300 rounded-xl p-2.5 text-xs text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:border-rose-600 focus:ring-1 focus:ring-rose-500"
                />
              </div>

              <div className="flex items-center justify-end gap-2 pt-2 border-t border-slate-100 dark:border-slate-800">
                <button
                  type="button"
                  id="btn-sem-justificativa-modal"
                  onClick={(e) => {
                    setModalErro(null);
                    setShowJustificativaModal(false);
                    handlePunch(e as any);
                  }}
                  className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800 cursor-pointer"
                >
                  Registrar sem Justificativa
                </button>
                <button
                  type="button"
                  id="btn-confirmar-justificativa-modal"
                  onClick={(e) => {
                    if (!justificativa.trim()) {
                      setModalErro('Informe uma justificativa para prosseguir.');
                      return;
                    }
                    setModalErro(null);
                    setShowJustificativaModal(false);
                    handlePunch(e as any);
                  }}
                  className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-xs font-bold shadow transition cursor-pointer"
                >
                  Confirmar com Justificativa
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
