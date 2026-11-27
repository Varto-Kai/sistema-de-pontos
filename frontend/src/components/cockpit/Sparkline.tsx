import { cn } from '@/lib/utils';

interface SparklineProps {
  data: number[];
  className?: string;
}

/**
 * Sparkline sem eixos: polyline 1.5px, área 8% opacity. Tooltip no hover/foco.
 */
export function Sparkline({ data, className }: SparklineProps) {
  if (data.length < 2) {
    return <div className={cn('h-8 w-24', className)} />;
  }

  const min = Math.min(...data);
  const max = Math.max(...data);
  const range = max - min || 1;
  const points = data
    .map((v, i) => {
      const x = (i / (data.length - 1)) * 100;
      const y = 100 - ((v - min) / range) * 100;
      return `${x},${y}`;
    })
    .join(' ');

  return (
    <div className={cn('h-8 w-24 relative', className)}>
      <svg className="w-full h-full" viewBox="0 0 100 100" preserveAspectRatio="none">
        <polyline
          points={points}
          className="fill-transparent stroke-[var(--p-accent)] stroke-[1.5px] stroke-linecap-round stroke-linejoin-round"
        />
        <polygon
          points={`0,100 ${points} 100,100`}
          className="fill-[var(--p-accent)] fill-opacity-8"
        />
      </svg>
    </div>
  );
}
