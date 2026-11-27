import { cn } from '@/lib/utils';

interface StatusChipProps {
  variant: 'ok' | 'warn' | 'danger' | 'info' | 'neutral' | 'offline';
  label: string;
  className?: string;
}

/**
 * Status nunca comunicado só por cor: ícone + rótulo obrigatórios.
 */
export function StatusChip({ variant, label, className }: StatusChipProps) {
  const tone: Record<StatusChipProps['variant'], string> = {
    ok: 'var(--ok)',
    warn: 'var(--warn)',
    danger: 'var(--danger)',
    info: 'var(--info)',
    neutral: 'var(--p-muted)',
    offline: 'var(--p-muted)',
  };
  const mark: Record<StatusChipProps['variant'], string> = {
    ok: '●',
    warn: '!',
    danger: '!',
    info: 'i',
    neutral: '·',
    offline: '⏚',
  };

  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-[var(--r-sm)] border px-2.5 py-0.5 font-mono text-[10px] font-medium tracking-[0.08em] uppercase',
        'border-[var(--p-line)]/40 bg-[var(--p-surface)]/50',
        'text-[var(--p-ink)]/90',
        className
      )}
      style={{ color: tone[variant] }}
    >
      <span className="text-[var(--p-ink)]/60" style={{ borderColor: tone[variant] }} aria-hidden="true">
        {mark[variant]}
      </span>
      {label}
    </span>
  );
}
