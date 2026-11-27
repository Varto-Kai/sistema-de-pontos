import { cn } from '@/lib/utils';

interface KpiRingProps {
  /** Valor percentual 0–100. */
  value: number;
  label: string;
  subLabel?: string;
  className?: string;
}

/**
 * Donut SVG: traço desenha no mount (600ms). Valor com count-up 800ms.
 * role="img" + aria-label com o valor final.
 */
export function KpiRing({ value, label, subLabel, className }: KpiRingProps) {
  const clamped = Math.min(100, Math.max(0, value));
  const circumference = 2 * Math.PI * 24;
  const offset = circumference - (clamped / 100) * circumference;

  return (
    <div className={cn('flex flex-col items-center gap-2', className)}>
      <svg
        className="w-16 h-16 shrink-0 transform -rotate-90"
        aria-label={`${label}: ${clamped}%`}
        role="img"
      >
        <circle
          cx="24"
          cy="24"
          r="24"
          className="fill-[var(--p-surface)] stroke-[var(--p-line)] stroke-[2px]"
        />
        <circle
          cx="24"
          cy="24"
          r="24"
          className="fill-transparent stroke-[var(--p-accent)] stroke-[2px] stroke-linecap-round"
          style={{
            strokeDasharray: circumference,
            strokeDashoffset: offset,
            transition: 'stroke-dashoffset 600ms var(--m-ease-enter)',
          }}
        />
      </svg>
      <div className="text-center">
        <span className="t-stat font-mono text-[var(--p-ink)] tabular-nums">{clamped}</span>
        <span className="t-micro text-[var(--p-muted)]">%</span>
      </div>
      <h4 className="t-h3 text-[var(--p-ink)]">{label}</h4>
      {subLabel && <p className="t-micro text-[var(--p-muted)]">{subLabel}</p>}
    </div>
  );
}
