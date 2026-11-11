import React from 'react';

interface Slice {
  label: string;
  percent: number;
  color: string;
}

export const JourneyDistributionCard: React.FC = () => {
  const slices: Slice[] = [
    { label: 'Jornada Regular', percent: 70, color: '#141CC9' },
    { label: 'Horas Extras', percent: 15, color: '#FF4800' },
    { label: 'Intervalos', percent: 10, color: '#5646CE' },
    { label: 'Compensado', percent: 5, color: '#46C655' },
  ];

  // Cálculo de segmentos para Donut SVG (raio = 40, circunferência = 2 * PI * 40 = 251.32)
  const radius = 40;
  const circumference = 2 * Math.PI * radius;
  let accumulatedOffset = 0;

  return (
    <div className="rounded-2xl bg-white dark:bg-slate-900 p-6 shadow-sm border border-slate-200/90 dark:border-slate-800 flex flex-col justify-between">
      <div className="pb-3 border-b border-slate-100 dark:border-slate-800/80">
        <h3 className="font-display font-bold text-base text-slate-900 dark:text-white">
          Composição da Jornada
        </h3>
        <p className="text-xs text-slate-400">
          Distribuição proporcional do ciclo atual
        </p>
      </div>

      <div className="my-auto py-2 flex flex-col sm:flex-row items-center justify-around gap-4">
        {/* Gráfico Donut SVG */}
        <div className="relative w-36 h-36 flex items-center justify-center shrink-0">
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
                  strokeWidth="16"
                  strokeDasharray={strokeDasharray}
                  strokeDashoffset={strokeDashoffset}
                  className="transition-all duration-500 hover:opacity-80"
                />
              );
            })}
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
            <span className="font-display font-black text-xl text-slate-900 dark:text-white">
              100%
            </span>
            <span className="text-[9px] font-mono text-slate-400 uppercase tracking-wider">
              Apurado
            </span>
          </div>
        </div>

        {/* Legendas com porcentagem estilo BankDash */}
        <div className="space-y-2 w-full sm:w-auto">
          {slices.map((slice, idx) => (
            <div key={idx} className="flex items-center justify-between gap-4 text-xs">
              <div className="flex items-center gap-2">
                <span
                  className="w-2.5 h-2.5 rounded-full shrink-0"
                  style={{ backgroundColor: slice.color }}
                />
                <span className="text-slate-600 dark:text-slate-300 font-medium">
                  {slice.label}
                </span>
              </div>
              <span className="font-mono font-bold text-slate-900 dark:text-white">
                {slice.percent}%
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
