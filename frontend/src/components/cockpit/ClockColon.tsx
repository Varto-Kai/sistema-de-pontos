import { cn } from '@/lib/utils';

interface ClockColonProps {
  /** Hora formatada HH:MM:SS (pt-BR). */
  time: string;
  className?: string;
  size?: 'sm' | 'md' | 'lg';
}

const SIZES: Record<NonNullable<ClockColonProps['size']>, string> = {
  sm: 'text-xs',
  md: 'text-sm',
  lg: 'text-base',
};

/**
 * Relógio mono tabular com pulso no ":" — 1s, apenas o separador.
 * Respeita `prefers-reduced-motion` (regra global em index.css).
 */
export function ClockColon({ time, className, size = 'md' }: ClockColonProps) {
  const parts = time.split(':');
  return (
    <span
      className={cn(
        'font-mono tabular-nums tracking-[0.04em] text-[var(--p-ink)]',
        SIZES[size],
        className
      )}
      role="timer"
      aria-live="off"
      aria-label={`Hora atual ${time}, relógio do dispositivo`}
    >
      {parts.map((part, index) => (
        <span key={`${part}-${index}`}>
          {part}
          {index < parts.length - 1 && (
            <span className="clock-colon" aria-hidden="true">
              :
            </span>
          )}
        </span>
      ))}
    </span>
  );
}
