import React, { useState } from 'react';

interface Slice {
  label: string;
  regime: string;
  percent: number;
  color: string;
  horas: string;
}

export const JourneyDistributionCard: React.FC = () => {
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);

  const slices: Slice[] = [
    {
      label: 'Jornada Regular',
      regime: 'Escala Contratual CLT',
      percent: 70,
      color: '#0284C7',
      horas: '122.1h',
    },
    {
      label: 'Horas Extras',
      regime: 'Adicional 50% / 100%',
      percent: 15,
      color: '#38BDF8',
      horas: '26.2h',
    },
    {
      label: 'Intervalos CLT',
      regime: 'Intrajornada Art. 71',
      percent: 10,
      color: '#10B981',
      horas: '17.4h',
    },
    {
      label: 'Compensado',
      regime: 'Banco de Horas',
      percent: 5,
      color: '#F59E0B',
      horas: '8.8h',
    },
  ];

  return (
    <div className="card-taste rounded-2xl bg-white dark:bg-[#111622] p-5 sm:p-6 shadow-xs border border-slate-200/90 dark:border-slate-800 flex flex-col justify-between h-full">
      {/* Cabeçalho com Total Consolidado */}
      <div className="pb-3.5 border-b border-slate-100 dark:border-slate-800/80 flex items-start justify-between gap-3">
        <div>
          <h3 className="font-display font-bold text-base text-slate-900 dark:text-white tracking-tight">
            Composição da Jornada
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Distribuição proporcional do ciclo atual
          </p>
        </div>
        <div className="text-right shrink-0">
          <span className="font-mono font-bold text-lg text-slate-900 dark:text-white tracking-tight tabular-nums block leading-none">
            174.5h
          </span>
          <span className="text-[10px] font-mono text-slate-500 dark:text-slate-400 uppercase tracking-wider mt-1 block">
            Total Mês
          </span>
        </div>
      </div>

      <div className="my-auto py-4 flex flex-col gap-4">
        {/* Barra de Composição Segmentada (Padrão Linear/Flit) */}
        <div className="space-y-1.5">
          <div
            className="h-3.5 w-full rounded-lg bg-slate-100 dark:bg-[#0A101D] p-0.5 flex items-center gap-1 border border-slate-200/80 dark:border-[#1E2D44]"
            role="img"
            aria-label="Barra de composição proporcional da jornada mensal: 70% Jornada Regular, 15% Horas Extras, 10% Intervalos CLT, 5% Compensado"
          >
            {slices.map((slice, idx) => {
              const isDimmed = hoveredIdx !== null && hoveredIdx !== idx;
              return (
                <div
                  key={slice.label}
                  style={{
                    width: `${slice.percent}%`,
                    backgroundColor: slice.color,
                  }}
                  onMouseEnter={() => setHoveredIdx(idx)}
                  onMouseLeave={() => setHoveredIdx(null)}
                  title={`${slice.label}: ${slice.horas} (${slice.percent}%)`}
                  className={`h-full first:rounded-l-[5px] last:rounded-r-[5px] rounded-[3px] transition-opacity duration-150 cursor-default ${
                    isDimmed ? 'opacity-35' : 'opacity-100'
                  }`}
                />
              );
            })}
          </div>
          <div className="flex items-center justify-between text-[10px] font-mono text-slate-400 dark:text-slate-500 tabular-nums px-0.5">
            <span>0%</span>
            <span>50%</span>
            <span>100%</span>
          </div>
        </div>

        {/* Lista de Telemetria de Alta Precisão */}
        <div className="space-y-1.5 w-full">
          {slices.map((slice, idx) => {
            const isHighlighted = hoveredIdx === idx;
            const isDimmed = hoveredIdx !== null && hoveredIdx !== idx;

            return (
              <div
                key={slice.label}
                onMouseEnter={() => setHoveredIdx(idx)}
                onMouseLeave={() => setHoveredIdx(null)}
                className={`flex items-center justify-between text-xs gap-2 px-2.5 py-2 rounded-xl border transition-all duration-150 ${
                  isHighlighted
                    ? 'bg-slate-50 dark:bg-[#131E33] border-slate-300/80 dark:border-sky-500/40'
                    : 'bg-transparent border-transparent hover:bg-slate-50/70 dark:hover:bg-[#131E33]/60'
                } ${isDimmed ? 'opacity-55' : 'opacity-100'}`}
              >
                <div className="flex items-center gap-2.5 min-w-0">
                  <span
                    className="w-2.5 h-2.5 rounded-xs shrink-0"
                    style={{ backgroundColor: slice.color }}
                  />
                  <div className="min-w-0">
                    <span className="text-slate-800 dark:text-slate-200 font-semibold truncate block leading-tight">
                      {slice.label}
                    </span>
                    <span className="text-[10px] text-slate-500 dark:text-slate-400 font-mono truncate block mt-0.5">
                      {slice.regime}
                    </span>
                  </div>
                </div>
                <div className="flex items-center gap-2.5 shrink-0">
                  <span className="font-mono text-slate-600 dark:text-slate-300 text-xs font-medium tabular-nums">
                    {slice.horas}
                  </span>
                  <span className="font-mono font-bold text-slate-900 dark:text-white text-xs px-2 py-0.5 rounded-md bg-slate-100 dark:bg-[#0D1524] border border-slate-200/70 dark:border-[#1E2D44] min-w-[44px] text-right tabular-nums">
                    {slice.percent}%
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};

