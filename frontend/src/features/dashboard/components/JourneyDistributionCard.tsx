import React from 'react';

interface Slice {
  label: string;
  percent: number;
  color: string;
  horas: string;
}

export const JourneyDistributionCard: React.FC = () => {
  const slices: Slice[] = [
    { label: 'Jornada Regular', percent: 70, color: '#0284C7', horas: '122.1h' },
    { label: 'Horas Extras', percent: 15, color: '#38BDF8', horas: '26.2h' },
    { label: 'Intervalos CLT', percent: 10, color: '#10B981', horas: '17.4h' },
    { label: 'Compensado', percent: 5, color: '#64748B', horas: '8.8h' },
  ];

  const radius = 38;
  const circumference = 2 * Math.PI * radius;
  let accumulatedOffset = 0;

  return (
    <div className="card-taste rounded-2xl bg-white dark:bg-[#111622] p-5 sm:p-6 shadow-xs border border-slate-200/90 dark:border-slate-800 flex flex-col justify-between h-full">
      <div className="pb-3 border-b border-slate-100 dark:border-slate-800/80">
        <h3 className="font-display font-bold text-base text-slate-900 dark:text-white tracking-tight">
          Composição da Jornada
        </h3>
        <p className="text-xs text-slate-400">
          Distribuição proporcional do ciclo atual
        </p>
      </div>

      <div className="my-auto py-3 flex flex-col items-center justify-center gap-4">
        {/* Gráfico Donut de Alta Precisão */}
        <div className="relative w-32 h-32 sm:w-36 sm:h-36 flex items-center justify-center shrink-0">
          <svg className="w-full h-full -rotate-90 transform" viewBox="0 0 100 100">
            {slices.map((slice, i) => {
              const strokeLength = (slice.percent / 100) * circumference;
              const strokeDasharray = `${strokeLength} ${circumference - strokeLength}`;
              const strokeDashoffset = -accumulatedOffset;
              accumulatedOffset += strokeLength;

              return (
                <circle
                  key={i}
                  cx="50"
                  cy="50"
                  r={radius}
                  fill="transparent"
                  stroke={slice.color}
                  strokeWidth="11"
                  strokeDasharray={strokeDasharray}
                  strokeDashoffset={strokeDashoffset}
                  className="transition-opacity duration-150 hover:opacity-85 cursor-pointer"
                />
              );
            })}
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
            <span className="font-mono font-bold text-base sm:text-lg text-slate-900 dark:text-white tracking-tight tabular-nums">
              174.5h
            </span>
            <span className="text-[8px] sm:text-[9px] font-mono text-slate-400 uppercase tracking-widest">
              Total Mês
            </span>
          </div>
        </div>

        {/* Legendas de telemetria alinhadas em lista limpa */}
        <div className="space-y-2 w-full pt-1">
          {slices.map((slice, idx) => (
            <div key={idx} className="flex items-center justify-between text-xs gap-2">
              <div className="flex items-center gap-2 min-w-0">
                <span
                  className="w-2.5 h-2.5 rounded-xs shrink-0"
                  style={{ backgroundColor: slice.color }}
                />
                <span className="text-slate-700 dark:text-slate-300 font-medium truncate">
                  {slice.label}
                </span>
              </div>
              <div className="flex items-center gap-2.5 shrink-0">
                <span className="font-mono text-slate-400 text-[11px] tabular-nums">{slice.horas}</span>
                <span className="font-mono font-bold text-slate-900 dark:text-white w-9 text-right tabular-nums">
                  {slice.percent}%
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
