import type { ReactNode } from 'react';
import { Clock3, CloudOff, Database, ShieldAlert, ShieldCheck, Wifi } from 'lucide-react';
import { ClockColon } from '@/components/cockpit/ClockColon';
import type { IntegrityState } from '@/core/hooks/useIntegrityStatus';
import { cn } from '@/lib/utils';

interface StatusStripProps {
  clock: string;
  queueLength: number;
  isSyncing: boolean;
  isOfflineMode: boolean;
  syncError: string | null;
  lastSyncedCount: number;
  integrity: IntegrityState;
}

/**
 * Faixa de telemetria do cockpit. Cada chip declara sua fonte real.
 * Nunca exibe "NTP sincronizado" ou "cadeia íntegra" sem instrumentação.
 */
export function StatusStrip({
  clock,
  queueLength,
  isSyncing,
  isOfflineMode,
  syncError,
  lastSyncedCount,
  integrity,
}: StatusStripProps) {
  const online = typeof navigator === 'undefined' ? true : navigator.onLine;
  const connectionTone = !online || isOfflineMode ? 'warn' : 'ok';

  return (
    <div
      aria-label="Status do sistema"
      className="border-b border-[var(--p-line)] bg-[var(--p-surface)]"
    >
      <div className="mx-auto flex items-center gap-5 overflow-x-auto px-4 py-2 md:px-6 lg:px-8">
        <Chip label="RELÓGIO" title="Relógio do dispositivo (sem integração NTP comprovada)">
          <Clock3 className="size-3" aria-hidden="true" />
          <ClockColon time={clock} size="sm" />
        </Chip>

        <Chip
          label="FILA"
          title={queueLength > 0 ? 'Marcações offline aguardando sincronização' : 'Nenhuma marcação pendente'}
        >
          <Database className="size-3" aria-hidden="true" />
          <span className="t-mono">{isSyncing ? 'sincronizando' : `${queueLength}`}</span>
        </Chip>

        <Chip label="CONEXÃO" title={isOfflineMode ? 'Modo offline ativado manualmente' : 'Estado da conexão'}>
          {connectionTone === 'ok' ? (
            <Wifi className="size-3 text-[var(--ok)]" aria-hidden="true" />
          ) : (
            <CloudOff className="size-3 text-[var(--warn)]" aria-hidden="true" />
          )}
          <span className={cn('t-mono', connectionTone === 'warn' && 'text-[var(--warn)]')}>
            {!online ? 'offline' : isOfflineMode ? 'offline manual' : 'online'}
          </span>
        </Chip>

        <Chip
          label="SYNC"
          title={syncError ? `Último erro: ${syncError}` : 'Última sincronização da fila'}
        >
          <span className={cn('t-mono', syncError && 'text-[var(--danger)]')}>
            {syncError ? 'falhou' : lastSyncedCount > 0 ? `${lastSyncedCount} enviada(s)` : 'sem eventos'}
          </span>
        </Chip>

        <Chip
          label="CADEIA"
          title={
            integrity.status === 'INDISPONIVEL'
              ? 'Leitura de integridade indisponível para este perfil'
              : 'Resultado real de /api/fiscal/verificar-integridade'
          }
        >
          {integrity.status === 'INTEGRO' ? (
            <ShieldCheck className="size-3 text-[var(--ok)]" aria-hidden="true" />
          ) : (
            <ShieldAlert
              className={cn(
                'size-3',
                integrity.status === 'DIVERGENTE' ? 'text-[var(--danger)]' : 'text-[var(--p-muted)]'
              )}
              aria-hidden="true"
            />
          )}
          <span
            className={cn(
              't-mono',
              integrity.status === 'DIVERGENTE' && 'text-[var(--danger)]',
              integrity.status === 'INDISPONIVEL' && 'text-[var(--p-muted)]'
            )}
          >
            {integrity.status === 'INTEGRO'
              ? 'íntegra'
              : integrity.status === 'DIVERGENTE'
                ? 'divergente'
                : 'n/d'}
          </span>
        </Chip>
      </div>
    </div>
  );
}

function Chip({
  label,
  title,
  children,
}: {
  label: string;
  title: string;
  children: ReactNode;
}) {
  return (
    <div
      title={title}
      className="flex shrink-0 items-center gap-1.5 whitespace-nowrap"
    >
      <span className="t-micro text-[var(--p-muted)]">{label}</span>
      <span className="flex items-center gap-1 text-[var(--p-ink)]">{children}</span>
    </div>
  );
}
