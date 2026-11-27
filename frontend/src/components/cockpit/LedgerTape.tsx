import { cn } from '@/lib/utils';

interface LedgerTapeProps {
  /** Eventos da fita: { nsr, hora, matriculaMascarada, hashCurto, tipo }. */
  items: Array<{
    nsr: number | string;
    hora: string;
    matriculaMascarada: string;
    hashCurto: string;
    tipo: string;
  }>;
  paused?: boolean;
  onPauseToggle?: () => void;
  className?: string;
}

/**
 * Fita do ledger em largura total, loop 3.2s, pausa em hover/foco e botão explícito.
 * Cópia duplicada aria-hidden para o marquee contínuo.
 */
export function LedgerTape({
  items,
  paused = false,
  onPauseToggle,
  className,
}: LedgerTapeProps) {
  if (items.length === 0) return null;

  const duplicated = [...items, ...items];

  return (
    <div className={cn('overflow-hidden', className)}>
      <div
        className={cn(
          'flex items-center gap-6 animate-[marquee_3200ms_linear_infinite]',
          paused && 'paused',
          'whitespace-nowrap'
        )}
        style={{ animationPlayState: paused ? 'paused' : 'running' }}
      >
        {duplicated.map((item, i) => (
          <div
            key={`${item.nsr}-${i}`}
            className="flex items-center gap-3 px-4 py-2.5 rounded-[var(--r-md)] border border-[var(--p-line)] bg-[var(--p-surface)]"
          >
            <span className="t-mono text-[10px] font-semibold text-[var(--p-muted)]">
              #{item.nsr}
            </span>
            <span className="t-mono text-[10px] text-[var(--p-ink)]">{item.hora}</span>
            <span className="t-mono text-[10px] text-[var(--p-muted)]">{item.matriculaMascarada}</span>
            <span className="t-mono text-[10px] text-[var(--p-accent)]">{item.hashCurto}</span>
            <BadgeText variant={item.tipo}>{item.tipo}</BadgeText>
          </div>
        ))}
      </div>

      <div className="mt-3 flex items-center justify-end gap-2">
        <span className="t-micro text-[var(--p-muted)]">Ledger REP-P · NSR em sequência estrita</span>
        {onPauseToggle && (
          <button
            type="button"
            onClick={onPauseToggle}
            className="rounded-[var(--r-sm)] border border-[var(--p-line)] px-2 py-1 font-mono text-[10px] text-[var(--p-ink)] transition-colors hover:bg-[var(--p-bg)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]"
            aria-label={paused ? 'Retomar fita do ledger' : 'Pausar fita do ledger'}
          >
            {paused ? '▶ Retomar' : '⏸ Pausar'}
          </button>
        )}
      </div>
    </div>
  );
}

function BadgeText({ variant, children }: { variant: string; children: React.ReactNode }) {
  return (
    <span
      className={cn(
        'rounded-[var(--r-sm)] border px-2 py-0.5 font-mono text-[9px]',
        'border-transparent bg-[var(--p-surface)]',
        variant === 'ATRASO' || variant === 'DIVERGENTE'
          ? 'border-[var(--danger)]/40 bg-[var(--danger)]/10 text-[var(--danger)]'
          : 'border-[var(--ok)]/40 bg-[var(--ok)]/10 text-[var(--ok)]'
      )}
    >
      {children}
    </span>
  );
}
