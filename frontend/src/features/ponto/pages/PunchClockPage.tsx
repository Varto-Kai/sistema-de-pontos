import React, { useState, useEffect } from 'react';
import { Fingerprint, Eye, EyeOff, CheckCircle2, RefreshCw, Lock, AtSign, Copy } from 'lucide-react';
import { useOfflineQueueStore } from '@/core/store/offline-queue-store';
import { useAuthStore, loadOfflineCredential } from '@/core/auth/auth-store';
import { apiClient, ApiError } from '@/core/api/client';
import { getOrCreateDeviceId } from '@/core/offline/device-id';
import { openSecret, canonicalOfflineMessage, signOfflineMessage } from '@/core/offline/offline-crypto';
import { useLiveClock } from '@/core/hooks/useLiveClock';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';

/**
 * Tela de Bater Ponto — Cockpit Editorial (Papel & Selo).
 *
 * Regras invioláveis (Portaria 671/2021, Art. 74 e 80):
 * - A batida JAMAIS é bloqueada por regra de negócio (atraso, tolerância, falta de justificativa).
 * - Sempre HTTP 200. Atrasos/anomalias são apenas `alerta_auditoria` no comprovante.
 * - Justificativa é voluntária e só aparece APÓS o registro (observação, não pré-condição).
 * - O relógio rotula a fonte real: dispositivo (sem integração NTP comprovada).
 */
export const PunchClockPage: React.FC = () => {
  const user = useAuthStore((s) => s.user);
  const provisionOfflineCredential = useAuthStore((s) => s.provisionOfflineCredential);
  const { time } = useLiveClock();
  const [senha, setSenha] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{ text: string; provisional: boolean } | null>(null);
  const [justificativa, setJustificativa] = useState('');
  const [mostrarObservacao, setMostrarObservacao] = useState(false);
  const [comprovante, setComprovante] = useState<any>(null);

  const { queue, isSyncing, syncError, addOfflinePunch, syncQueue } = useOfflineQueueStore();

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

  const copiarHash = async (hash: string) => {
    try {
      await navigator.clipboard.writeText(hash);
      setFeedback({ text: 'Hash SHA-256 copiado para a área de transferência.', provisional: false });
    } catch {
      // Falha silenciosa: o hash continua visível para leitura/cópia manual.
    }
  };

  const handlePunch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!senha || loading) return;

    setLoading(true);
    setErrorMessage(null);
    setFeedback(null);
    setComprovante(null);

    const agora = new Date();
    const pad = (n: number) => String(n).padStart(2, '0');
    const isoLocal = `${agora.getFullYear()}-${pad(agora.getMonth() + 1)}-${pad(agora.getDate())}T${pad(agora.getHours())}:${pad(agora.getMinutes())}:${pad(agora.getSeconds())}-03:00`;
    const deviceId = getOrCreateDeviceId();

    const enqueueOffline = async () => {
      if (!user?.colaborador_id) {
        setErrorMessage('Usuário sem identificador de colaborador ativo.');
        setLoading(false);
        return;
      }

      const storedCred = loadOfflineCredential(user.colaborador_id);
      if (!storedCred) {
        setErrorMessage(
          'Dispositivo não provisionado para bater ponto offline. Conecte-se à internet uma vez para ativar a credencial.'
        );
        setLoading(false);
        return;
      }

      try {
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
        setMostrarObservacao(false);
      } catch (err: any) {
        setErrorMessage(err.message || 'Senha incorreta para confirmação offline.');
        setLoading(false);
      }
      return;
    };

    if (!navigator.onLine) {
      await enqueueOffline();
      return;
    }

    try {
      const res: any = await apiClient('/api/ponto/registrar', {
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
          justificativa: null,
        }),
      });

      // Atualiza / renova credencial offline em background com a senha validada
      provisionOfflineCredential(senha).catch(() => {});

      // O back-end sempre grava com HTTP 200. Atrasos/anomalias são alerta_auditoria passivo.
      setComprovante(res?.comprovante || res);
      setFeedback({
        text: `Marcação registrada com sucesso às ${hhmm(agora)}`,
        provisional: false,
      });
      setSenha('');
      // Justificativa só é oferecida após o registro bem-sucedido (voluntária).
      setMostrarObservacao(true);
    } catch (err: any) {
      const isNetworkFailure =
        !(err instanceof ApiError) || [502, 503, 504].includes(err.status);
      if (isNetworkFailure) {
        await enqueueOffline();
        return;
      }
      setErrorMessage(err.message || 'Falha ao registrar ponto.');
    } finally {
      setLoading(false);
    }
  };

  const handleObservacao = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!comprovante || !user?.colaborador_id) return;
    setLoading(true);
    try {
      // A observação é anotada localmente e vinculada ao NSR do comprovante.
      // A persistência no ledger de auditoria (PTRP) é tratada no Domínio 3.
      localStorage.setItem(
        `kairos_observacao_${comprovante.nsr}`,
        JSON.stringify({ nsr: comprovante.nsr, justificativa: justificativa.trim() || null, anotada_em: new Date().toISOString() })
      );
      setFeedback({ text: 'Observação anotada para o comprovante NSR #' + comprovante.nsr, provisional: false });
      setJustificativa('');
      setMostrarObservacao(false);
    } catch {
      setErrorMessage('Não foi possível anotar a observação.');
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

  const hashCurto = (h: string) => (h ? `${h.slice(0, 8)}…${h.slice(-8)}` : '—');

  return (
    <div id="aba-registro" className="min-h-[calc(100vh-14rem)] flex items-center justify-center">
      <div className="w-full max-w-md space-y-4">
        {queue.length > 0 && (
          <div className="p-3.5 rounded-[var(--r-md)] border border-[var(--warn)]/40 bg-[var(--warn)]/10 flex items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-[var(--warn)] text-xs font-medium">
              <span className="relative flex h-2.5 w-2.5">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[var(--warn)] opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-[var(--warn)]"></span>
              </span>
              <span>
                <strong>{queue.length}</strong> marcação(ões) aguardando conexão
              </span>
            </div>
            <button
              type="button"
              onClick={handleSync}
              disabled={isSyncing}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-[var(--r-sm)] text-xs font-semibold bg-[var(--p-action)] text-[var(--p-action-ink)] hover:opacity-90 disabled:opacity-60 transition cursor-pointer"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${isSyncing ? 'animate-spin' : ''}`} />
              {isSyncing ? 'Enviando…' : 'Sincronizar'}
            </button>
          </div>
        )}

        {syncError && (
          <div className="p-3 text-xs rounded-[var(--r-sm)] border border-[var(--danger)]/30 bg-[var(--danger)]/10 text-[var(--danger)] flex items-center gap-2">
            <span className="relative flex h-3 w-3">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[var(--danger)] opacity-75"></span>
              <span className="relative inline-flex rounded-full h-3 w-3 bg-[var(--danger)]"></span>
            </span>
            {syncError}
          </div>
        )}

        {/* Card de ação — Card editorial, sem sombra pesada, borda de cabelo */}
        <Card className="p-7 sm:p-9">
          <form onSubmit={handlePunch} className="space-y-6">
          {/* Data & Horário ao vivo */}
          <div className="text-center space-y-1">
            <p className="t-label text-[var(--p-muted)]">
              {time.toLocaleDateString('pt-BR', { weekday: 'long', day: '2-digit', month: 'long', year: 'numeric' })}
            </p>
            <div className="t-stat font-mono tabular-nums text-[var(--p-ink)] my-2">
              {time.toLocaleTimeString('pt-BR', { hour12: false })}
            </div>
            <div className="inline-flex items-center gap-1.5 px-3 py-0.5 rounded-[var(--r-sm)] border border-[var(--p-line)] text-[11px] font-mono text-[var(--p-muted)]">
              <span className="relative flex h-2.5 w-2.5">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#5FBF8A] opacity-75 dark:bg-[#5FBF8A]"></span>
                <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-[#5FBF8A] dark:bg-[#5FBF8A]"></span>
              </span>
              Relógio do dispositivo
            </div>
          </div>

          {/* Identificador (login) */}
          <div>
            <label htmlFor="ponto-login" className="t-label text-[var(--p-ink)]">
              Login
            </label>
            <div className="relative">
              <AtSign className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-[var(--p-muted)]" />
              <Input
                id="ponto-login"
                type="email"
                readOnly
                value={user?.email ?? ''}
                className="pl-10 font-mono text-[var(--p-ink)]"
              />
            </div>
          </div>

          {/* Senha de confirmação */}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label htmlFor="registro-senha-usuario" className="t-label text-[var(--p-ink)]">
                Senha
              </label>
            </div>
            <div className="relative">
              <Lock className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-[var(--p-muted)]" />
              <Input
                id="registro-senha-usuario"
                name="ponto-senha"
                type={showPassword ? 'text' : 'password'}
                required
                autoFocus
                autoComplete="current-password"
                value={senha}
                onChange={(e) => setSenha(e.target.value)}
                placeholder="Confirme sua senha"
                className="pl-10 pr-10 font-mono text-[var(--p-ink)] focus:border-[var(--p-accent)]"
              />
              <button
                type="button"
                onClick={() => setShowPassword((v) => !v)}
                aria-label="Exibir ou ocultar senha"
                className="absolute right-3.5 top-1/2 -translate-y-1/2 text-[var(--p-muted)] hover:text-[var(--p-accent)] transition cursor-pointer"
              >
                {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          {errorMessage && (
            <div className="p-3 rounded-[var(--r-sm)] border border-[var(--danger)]/30 bg-[var(--danger)]/10 text-[var(--danger)] text-xs font-medium flex items-center gap-2">
              <span className="w-3.5 h-3.5 shrink-0 text-[var(--danger)]" aria-hidden="true">!</span>
              <span>{errorMessage}</span>
            </div>
          )}

          {feedback && (
            <div
              id="registro-feedback"
              role="status"
              className={`p-3 rounded-[var(--r-sm)] text-xs font-semibold flex items-center gap-2 border ${
                feedback.provisional
                  ? 'border-[var(--warn)]/40 bg-[var(--warn)]/10 text-[var(--warn)]'
                  : 'border-[var(--ok)]/40 bg-[var(--ok)]/10 text-[var(--ok)]'
              }`}
            >
              <CheckCircle2 className="w-4 h-4 shrink-0" aria-hidden="true" />
              <span>{feedback.text}</span>
            </div>
          )}

          {/* Ação principal — pill */}
          <Button
            type="submit"
            id="btn-registrar-ponto"
            size="lg"
            disabled={loading || !senha}
            className="w-full"
          >
            <Fingerprint className={`w-5 h-5 ${loading ? 'animate-pulse' : ''}`} aria-hidden="true" />
            {loading ? 'Registrando…' : 'Registrar ponto'}
          </Button>
          </form>
        </Card>

        {/* Comprovante pós-batida (aparece após registro bem-sucedido) */}
        {comprovante && (
          <Card className="p-6 space-y-4 border-[var(--p-line-strong)]">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="relative flex h-3 w-3">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#5FBF8A] opacity-75 dark:bg-[#5FBF8A]"></span>
                  <span className="relative inline-flex rounded-full h-3 w-3 bg-[#5FBF8A] dark:bg-[#5FBF8A]"></span>
                </span>
                <span className="t-label font-semibold text-[var(--p-ink)]">Comprovante de batida</span>
              </div>
              <Badge variant="seal" className="text-[10px]">
                Selado
              </Badge>
            </div>

            <div className="grid gap-2 text-xs">
              <div className="flex justify-between">
                <span className="t-micro text-[var(--p-muted)]">NSR</span>
                <span className="t-mono text-[var(--p-ink)] font-medium">#{comprovante.nsr}</span>
              </div>
              <div className="flex justify-between">
                <span className="t-micro text-[var(--p-muted)]">Hash SHA-256</span>
                <div className="flex items-center gap-2">
                  <span className="t-mono text-[var(--p-ink)] truncate max-w-[140px]">
                    {hashCurto(comprovante.hash_sha256)}
                  </span>
                  <Button variant="ghost" size="sm" onClick={() => copiarHash(comprovante.hash_sha256)} className="p-1">
                    <Copy className="w-3 h-3" aria-hidden="true" />
                  </Button>
                </div>
              </div>
              <div className="flex justify-between">
                <span className="t-micro text-[var(--p-muted)]">Modo</span>
                <span className="t-mono text-[var(--p-muted)]">{comprovante.modo}</span>
              </div>
              <div className="flex justify-between">
                <span className="t-micro text-[var(--p-muted)]">Coletor</span>
                <span className="t-mono text-[var(--p-muted)]">{comprovante.coletor}</span>
              </div>
            </div>

            {comprovante.alerta_auditoria && (
              <div className="p-3 rounded-[var(--r-sm)] border border-[var(--warn)]/40 bg-[var(--warn)]/10 text-[var(--warn)] text-xs font-medium flex items-center gap-2">
                <span className="w-3.5 h-3.5 shrink-0 text-[var(--warn)]" aria-hidden="true">!</span>
                <div>
                  <span className="font-semibold">Ocorrência registrada em auditoria:</span>
                  <p className="mt-0.5 leading-snug">{comprovante.alerta_auditoria}</p>
                </div>
              </div>
            )}

            {/* Observação voluntária — oferecida SOMENTE após o registro */}
            {mostrarObservacao && (
              <form onSubmit={handleObservacao} className="space-y-2">
                <label className="t-label text-[var(--p-ink)]">Observação (opcional — Portaria 671)</label>
                <textarea
                  rows={2}
                  value={justificativa}
                  onChange={(e) => setJustificativa(e.target.value)}
                  placeholder="Descreva qualquer contexto para o seu gestor…"
                  className="w-full rounded-[var(--r-sm)] border border-[var(--p-line)] bg-[var(--p-card)] px-3 py-2 text-[var(--p-ink)] focus:outline-none focus:ring-1 focus:ring-[var(--p-accent)]"
                />
                <div className="flex items-center justify-end gap-2">
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => setMostrarObservacao(false)}
                    className="w-auto"
                  >
                    Pular
                  </Button>
                  <Button type="submit" size="sm" disabled={loading} className="w-auto seal">
                    Salvar observação
                  </Button>
                </div>
              </form>
            )}
          </Card>
        )}

        {/* Rodapé */}
        <div className="text-center text-[11px] font-mono uppercase tracking-[0.12em] text-[var(--p-muted)]">
          Registro Eletrônico de Ponto por Programa · Portaria MTP nº 671/2021
        </div>
      </div>
    </div>
  );
};
