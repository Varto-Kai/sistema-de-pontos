import React, { useState, useEffect, useCallback } from 'react';
import {
  Fingerprint,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  Copy,
} from 'lucide-react';
import { useAuthStore, loadOfflineCredential } from '@/core/auth/auth-store';
import { useOfflineQueueStore, nextMonotonicSequence } from '@/core/offline/offline-queue-store';
import { apiClient, ApiError } from '@/core/api/client';
import { getOrCreateDeviceId } from '@/core/offline/device-id';
import {
  openSecret,
  canonicalOfflineMessage,
  signOfflineMessage,
} from '@/core/offline/offline-crypto';

import {
  CollectorType,
  StatusDiaResponse,
  RegistroPontoResponse,
} from '../types';
import { useGpsLocation } from '../hooks/useGpsLocation';
import { useNtpClock } from '../hooks/useNtpClock';
import { GeofenceRadar } from '../components/GeofenceRadar';
import { CollectorSelector } from '../components/CollectorSelector';
import { NtpDigitalClock } from '../components/NtpDigitalClock';
import { StageChips } from '../components/StageChips';
import { PasswordConfirmModal } from '../components/PasswordConfirmModal';
import { OfflineContingencyPanel } from '../components/OfflineContingencyPanel';
import { ColaboradorProfileCard } from '../components/ColaboradorProfileCard';

export const PunchClockPage: React.FC = () => {
  const user = useAuthStore((s) => s.user);
  const provisionOfflineCredential = useAuthStore((s) => s.provisionOfflineCredential);

  // Estado do Relógio NTP institucional
  const { currentDate, timeString, dateString, isSynced, isSkewed, offsetMs } =
    useNtpClock();

  // Estado do GPS e Perímetro 200m
  const { location, setMode: setGpsMode } = useGpsLocation('sede');

  // Coletor ativo da Portaria 671 ('01' App, '02' Web, '03' Desk)
  const [collector, setCollector] = useState<CollectorType>('02');

  // Estado de contingência offline
  const { isOfflineMode, addOfflinePunch, syncQueue } = useOfflineQueueStore();
  const storedCredential = user?.colaborador_id
    ? loadOfflineCredential(user.colaborador_id)
    : null;

  // Status da Jornada do Colaborador (4 Etapas diárias)
  const [statusDia, setStatusDia] = useState<StatusDiaResponse | null>(null);
  const [isLoadingStatus, setIsLoadingStatus] = useState<boolean>(false);

  // Modal de Não-Repúdio (Confirmação por Senha)
  const [isModalOpen, setIsModalOpen] = useState<boolean>(false);
  const [modalLoading, setModalLoading] = useState<boolean>(false);
  const [modalError, setModalError] = useState<string | null>(null);

  // Recibo do Último Registro / Feedback em Tela
  const [lastReceipt, setLastReceipt] = useState<{
    nsr?: number;
    timestamp: string;
    hash?: string;
    isOffline: boolean;
    alerta?: string | null;
    mensagem: string;
  } | null>(null);

  const [copiedHash, setCopiedHash] = useState<boolean>(false);

  // Carrega status da jornada a partir do backend
  const carregarStatusDia = useCallback(async () => {
    if (!user?.colaborador_id) return;
    setIsLoadingStatus(true);
    try {
      const data = await apiClient<StatusDiaResponse>(
        `/api/ponto/status-dia/${user.colaborador_id}`
      );
      setStatusDia(data);
    } catch (err) {
      console.warn('Não foi possível carregar status-dia do servidor:', err);
    } finally {
      setIsLoadingStatus(false);
    }
  }, [user?.colaborador_id]);

  useEffect(() => {
    carregarStatusDia();
  }, [carregarStatusDia]);

  // Sincronização automática quando a rede é restaurada
  useEffect(() => {
    const handleOnline = () => {
      syncQueue().then((res) => {
        if (res.success && res.synced > 0) {
          carregarStatusDia();
        }
      });
    };
    window.addEventListener('online', handleOnline);
    return () => window.removeEventListener('online', handleOnline);
  }, [syncQueue, carregarStatusDia]);

  // Abrir modal de não-repúdio
  const handleOpenPunchModal = () => {
    setModalError(null);
    setIsModalOpen(true);
  };

  // Enfileiramento offline com envelopamento e assinatura HMAC
  const handlePunchOffline = async (senha: string, justificativa?: string) => {
    if (!user?.colaborador_id) {
      throw new Error('Usuário sem identificador de colaborador ativo.');
    }

    const cred = loadOfflineCredential(user.colaborador_id);
    if (!cred) {
      throw new Error(
        'Dispositivo não provisionado para bater ponto offline. Conecte-se à internet uma vez para ativar a credencial.'
      );
    }

    // Tenta decifrar o segredo via WebCrypto AES-GCM (ADR-004)
    // Se a senha estiver errada, openSecret lança erro imediatamente
    const hmacKey = await openSecret(senha, cred.sealed);

    const pad = (n: number) => String(n).padStart(2, '0');
    const agora = currentDate;
    const isoLocal = `${agora.getFullYear()}-${pad(agora.getMonth() + 1)}-${pad(
      agora.getDate()
    )}T${pad(agora.getHours())}:${pad(agora.getMinutes())}:${pad(agora.getSeconds())}-03:00`;

    const deviceId = getOrCreateDeviceId();
    const idempotencyKey = `punch_${Date.now()}_${Math.random().toString(36).substring(2, 9)}`;
    const marcadorMonotonico = nextMonotonicSequence();

    const batidaBase = {
      colaborador_id: user.colaborador_id,
      tipo_coletor: collector,
      tipo_marcador: collector,
      indicador_conexao: '1',
      latitude: location.lat,
      longitude: location.lng,
      precisao_gps: location.accuracy,
      foto_base64: null,
      justificativa: justificativa || null,
      idempotency_key: idempotencyKey,
      marcador_monotonico: marcadorMonotonico,
      data_hora_marcacao: isoLocal,
      device_id: cred.device_id || deviceId,
    };

    const canonical = canonicalOfflineMessage(cred.credencial_id, batidaBase);
    const assinatura = await signOfflineMessage(hmacKey, canonical);

    addOfflinePunch({
      ...batidaBase,
      credencial_offline_id: cred.credencial_id,
      assinatura_offline: assinatura,
    });

    setLastReceipt({
      timestamp: timeString,
      isOffline: true,
      alerta: !location.isInsidePerimeter ? 'FORA_GEOFENCE' : null,
      mensagem: `Marcação retida em contingência offline e assinada digitalmente com HMAC-SHA256 (sequencial ${marcadorMonotonico}).`,
    });

    setIsModalOpen(false);
  };

  // Submissão da confirmação de senha do modal
  const handleConfirmPunch = async (senha: string, justificativa?: string) => {
    setModalLoading(true);
    setModalError(null);

    const isEffectivelyOffline = isOfflineMode || (typeof navigator !== 'undefined' && !navigator.onLine);

    if (isEffectivelyOffline) {
      try {
        await handlePunchOffline(senha, justificativa);
      } catch (err: any) {
        setModalError(err.message || 'Falha ao autenticar batida offline.');
      } finally {
        setModalLoading(false);
      }
      return;
    }

    // Fluxo Online Oficial
    try {
      const pad = (n: number) => String(n).padStart(2, '0');
      const agora = currentDate;
      const isoLocal = `${agora.getFullYear()}-${pad(agora.getMonth() + 1)}-${pad(
        agora.getDate()
      )}T${pad(agora.getHours())}:${pad(agora.getMinutes())}:${pad(agora.getSeconds())}-03:00`;

      const deviceId = getOrCreateDeviceId();
      const idempotencyKey = `punch_${Date.now()}_${Math.random().toString(36).substring(2, 9)}`;
      const marcadorMonotonico = nextMonotonicSequence();

      const response = await apiClient<RegistroPontoResponse>('/api/ponto/registrar', {
        method: 'POST',
        body: JSON.stringify({
          colaborador_id: user?.colaborador_id ?? null,
          senha,
          tipo_coletor: collector,
          tipo_marcador: collector,
          indicador_conexao: '0',
          latitude: location.lat,
          longitude: location.lng,
          precisao_gps: location.accuracy,
          foto_base64: null,
          idempotency_key: idempotencyKey,
          marcador_monotonico: marcadorMonotonico,
          data_hora_marcacao: isoLocal,
          justificativa: justificativa || null,
          device_id: deviceId,
        }),
      });

      // Renova / atualiza credencial offline em background com a senha autorizada
      provisionOfflineCredential(senha).catch(() => {});

      // Atualiza status do dia
      await carregarStatusDia();

      const recibo = response.recibo;
      setLastReceipt({
        nsr: recibo?.nsr,
        timestamp: timeString,
        hash: recibo?.hash_registro_sha256,
        isOffline: false,
        alerta: response.alerta_auditoria || recibo?.alerta_auditoria,
        mensagem: 'Marcação registrada e selada com sucesso no razão REP-P Tipo 7!',
      });

      setIsModalOpen(false);
    } catch (err: any) {
      const isNetworkFailure =
        !(err instanceof ApiError) || [502, 503, 504].includes(err.status);

      if (isNetworkFailure) {
        try {
          await handlePunchOffline(senha, justificativa);
        } catch (offlineErr: any) {
          setModalError(offlineErr.message || 'Falha de rede e impossibilidade de assinar offline.');
        }
      } else {
        setModalError(
          err.message || 'Senha incorreta. Confirme suas credenciais para registrar o ponto.'
        );
      }
    } finally {
      setModalLoading(false);
    }
  };

  const copyHashToClipboard = () => {
    if (lastReceipt?.hash) {
      navigator.clipboard.writeText(lastReceipt.hash);
      setCopiedHash(true);
      setTimeout(() => setCopiedHash(false), 2000);
    }
  };

  const batidasRealizadasCount = statusDia?.batidas_realizadas ?? 0;
  const isOnline = typeof navigator !== 'undefined' ? navigator.onLine && !isOfflineMode : true;

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 py-8 px-4 sm:px-6 lg:px-8">
      <div className="max-w-7xl mx-auto space-y-8">
        {/* Header da Página */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-6 border-b border-slate-200/80 dark:border-slate-800">
          <div>
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-2xl bg-gradient-to-tr from-[#FF4800] to-[#FF671C] flex items-center justify-center text-white font-black text-xl shadow-lg shadow-orange-500/20">
                <Fingerprint className="w-5 h-5" />
              </div>
              <div>
                <h1 className="font-display font-extrabold text-2xl sm:text-3xl tracking-tight text-slate-900 dark:text-white">
                  Terminal de Ponto & Portaria 671
                </h1>
                <p className="text-xs sm:text-sm text-slate-500 font-mono mt-0.5">
                  REP-P Homologado • Telemetria Criptográfica SHA-256 • Art. 74 CLT
                </p>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={carregarStatusDia}
              disabled={isLoadingStatus}
              title="Atualizar status diário"
              className="p-2 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 hover:text-[#FF4800] transition cursor-pointer"
            >
              <RefreshCw className={`w-4 h-4 ${isLoadingStatus ? 'animate-spin' : ''}`} />
            </button>
          </div>
        </div>

        {/* Bento Grid Principal (12 Colunas) */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          {/* Coluna Esquerda: Perfil, Coletores 671 & Radar Geofence 200m (5 colunas) */}
          <div className="lg:col-span-5 space-y-6">
            {/* Card de Identificação Funcional do Colaborador */}
            <ColaboradorProfileCard
              nome={user?.colaborador_nome || user?.email || 'Colaborador'}
              email={user?.email || 'colaborador@kairos.local'}
              colaboradorId={user?.colaborador_id}
              cargo="Desenvolvedor de Software"
              escalaTipo={statusDia?.escala_tipo || '5x2 (44h Semanais)'}
              lgpdAceito={user?.termo_lgpd_aceito}
            />

            {/* Seletor de Coletores da Portaria 671 (01-App, 02-Web, 03-Desk) */}
            <CollectorSelector selected={collector} onChange={setCollector} />

            {/* Radar Geofence SVG com Perímetro de 200m da Sede */}
            <GeofenceRadar location={location} onSelectMode={setGpsMode} />
          </div>

          {/* Coluna Direita: Cronógrafo NTP, 4 Etapas, Ação de Batida & Contingência Offline (7 colunas) */}
          <div className="lg:col-span-7 space-y-6">
            {/* Banner Institucional do Relógio Digital NTP */}
            <NtpDigitalClock
              timeString={timeString}
              dateString={dateString}
              isOnline={isOnline}
              isSynced={isSynced}
              isSkewed={isSkewed}
              offsetMs={offsetMs}
              batidasRealizadasCount={batidasRealizadasCount}
            />

            {/* Grade dos 4 Chips de Etapas Contratuais Diárias */}
            <StageChips
              etapas={statusDia?.etapas}
              proximaEtapa={statusDia?.proxima_etapa}
              batidasRealizadasCount={batidasRealizadasCount}
            />

            {/* Card de Ação Principal de Registro (Bater Ponto) */}
            <div className="rounded-2xl bg-white dark:bg-slate-900/90 border border-slate-200/80 dark:border-slate-800 p-6 sm:p-7 shadow-sm backdrop-blur-sm">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
                <div>
                  <h3 className="font-display font-bold text-lg text-slate-900 dark:text-white">
                    Registro de Ponto Eletrônico
                  </h3>
                  <p className="text-xs text-slate-500 font-mono mt-0.5">
                    Coletor ativo: <strong className="text-[#FF4800]">Tipo {collector}</strong> •
                    Localização:{' '}
                    <strong
                      className={location.isInsidePerimeter ? 'text-[#46C655]' : 'text-amber-600'}
                    >
                      {location.isInsidePerimeter
                        ? 'Sede (200m)'
                        : `Externo (${location.distanceToSede ? `${location.distanceToSede}m` : '6km'})`}
                    </strong>
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  <span className="text-xs font-mono px-3 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                    {timeString} BRT
                  </span>
                </div>
              </div>

              {/* Botão de Destaque Máximo para Bater Ponto */}
              <button
                id="btn-registrar-ponto"
                type="button"
                onClick={handleOpenPunchModal}
                className="w-full py-4 px-6 rounded-2xl bg-gradient-to-r from-[#FF4800] via-[#FF671C] to-[#FF4800] text-white font-display font-black text-base sm:text-lg tracking-wide uppercase shadow-xl shadow-orange-500/25 hover:shadow-orange-500/40 hover:scale-[1.01] active:scale-[0.99] transition-all cursor-pointer flex items-center justify-center gap-3 border border-orange-400/30 group"
              >
                <div className="w-8 h-8 rounded-xl bg-white/20 flex items-center justify-center group-hover:rotate-12 transition-transform">
                  <Fingerprint className="w-5 h-5 text-white" />
                </div>
                <span>
                  {isOnline ? 'REGISTRAR MARCAÇÃO OFICIAL' : 'REGISTRAR PONTO (CONTINGÊNCIA OFFLINE)'}
                </span>
              </button>

              <p className="text-center text-[11px] text-slate-400 font-mono mt-3">
                Ao clicar, você confirmará sua senha pessoal para gerar a prova fiscal irrefutável de
                não-repúdio.
              </p>

              {/* Feedback do Último Recibo Emitido (se houver) */}
              {lastReceipt && (
                <div
                  className={`mt-6 p-4 rounded-xl border animate-in fade-in slide-in-from-top-2 duration-300 ${
                    lastReceipt.isOffline
                      ? 'bg-amber-500/10 border-amber-500/30 text-amber-900 dark:text-amber-200'
                      : 'bg-[#46C655]/10 border-[#46C655]/30 text-slate-900 dark:text-slate-100'
                  }`}
                >
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <CheckCircle2
                        className={`w-4 h-4 ${
                          lastReceipt.isOffline ? 'text-amber-500' : 'text-[#46C655]'
                        }`}
                      />
                      <span className="font-display font-bold text-xs uppercase tracking-wider">
                        {lastReceipt.isOffline
                          ? 'Comprovante Provisório de Contingência'
                          : 'Comprovante Fiscal Oficial REP-P (Tipo 7)'}
                      </span>
                    </div>

                    <span className="text-xs font-mono font-bold">
                      {lastReceipt.nsr ? `NSR #${lastReceipt.nsr}` : 'Offline Retido'}
                    </span>
                  </div>

                  <p className="text-xs mb-3 font-sans text-slate-700 dark:text-slate-300">
                    {lastReceipt.mensagem}
                  </p>

                  {/* Hash SHA-256 */}
                  {lastReceipt.hash && (
                    <div className="p-2.5 rounded-lg bg-slate-900 text-white font-mono text-[11px] flex items-center justify-between gap-2 overflow-hidden">
                      <div className="truncate">
                        <span className="text-slate-400 mr-1.5">SHA-256:</span>
                        <span className="text-orange-400 select-all">{lastReceipt.hash}</span>
                      </div>
                      <button
                        type="button"
                        onClick={copyHashToClipboard}
                        className="shrink-0 p-1 rounded hover:bg-slate-800 text-slate-400 hover:text-white transition cursor-pointer"
                        title="Copiar hash SHA-256"
                      >
                        {copiedHash ? (
                          <CheckCircle2 className="w-3.5 h-3.5 text-[#46C655]" />
                        ) : (
                          <Copy className="w-3.5 h-3.5" />
                        )}
                      </button>
                    </div>
                  )}

                  {/* Alerta de Auditoria se houver */}
                  {lastReceipt.alerta && (
                    <div className="mt-2 text-[10px] font-mono text-amber-700 dark:text-amber-400 flex items-center gap-1">
                      <AlertTriangle className="w-3 h-3" />
                      <span>Tag fiscal associada: {lastReceipt.alerta}</span>
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Painel de Contingência Offline & Sincronização em Lote */}
            <OfflineContingencyPanel
              storedCredential={storedCredential}
              onProvisionCredential={handleOpenPunchModal}
            />
          </div>
        </div>
      </div>

      {/* Modal de Confirmação por Senha (Princípio de Não-Repúdio Portaria 671) */}
      <PasswordConfirmModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        onConfirm={handleConfirmPunch}
        colaboradorNome={user?.colaborador_nome || user?.email || 'Colaborador'}
        colaboradorCpf={user?.colaborador_id ? `ID #${user.colaborador_id}` : null}
        collector={collector}
        timeString={timeString}
        isInsidePerimeter={location.isInsidePerimeter}
        distanceMeters={location.distanceToSede}
        isSkewed={isSkewed}
        loading={modalLoading}
        error={modalError}
      />
    </div>
  );
};
