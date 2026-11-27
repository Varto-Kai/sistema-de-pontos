import { cn } from '@/lib/utils';

interface SealMarkProps {
  integro: boolean;
  label?: string;
  className?: string;
}

/**
 * Selo de verificação: aparece com traço curto (não pulsa). Exclusivo de
 * comprovação/assinatura/cadeia íntegra — nunca estado ou CTA.
 */
export function SealMark({ integro, label = 'Verificado', className }: SealMarkProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-[var(--r-sm)] border px-2.5 py-0.5 font-mono text-[10px] font-semibold tracking-[0.08em] uppercase',
        integro
          ? 'border-[var(--p-seal)] bg-[var(--p-seal)]/10 text-[var(--p-seal)]'
          : 'border-[var(--p-line)]/40 bg-transparent text-[var(--p-muted)]',
        className
      )}
    >
      <span
        className="relative flex h-3 w-3"
        style={{
          borderColor: integro ? 'var(--p-seal)' : 'var(--p-muted)',
        }}
        aria-hidden="true"
      >
        <span
          className="absolute inset-0 rounded-full"
          style={{
            borderWidth: 2,
            borderStyle: 'solid',
            borderColor: 'inherit',
          }}
        />
        <span
          className="absolute inset-0 rounded-full bg-[var(--p-seal)]"
          style={{
            transform: 'scale(0.55)',
            opacity: integro ? 1 : 0,
          }}
        />
      </span>
      {label}
    </span>
  );
}
