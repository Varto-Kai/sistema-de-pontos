import React, { useState } from 'react';

interface DayActivity {
  dia: string;
  realizado: number;
  previsto: number;
}

interface WeeklyActivityCardProps {
  data?: DayActivity[];
}

export const WeeklyActivityCard: React.FC<WeeklyActivityCardProps> = ({ data }) => {
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);

  const defaultData: DayActivity[] = [
    { dia: 'Seg', realizado: 8.5, previsto: 8.0 },
    { dia: 'Ter', realizado: 9.0, previsto: 8.0 },
    { dia: 'Qua', realizado: 7.5, previsto: 8.0 },
    { dia: 'Qui', realizado: 8.0, previsto: 8.0 },
    { dia: 'Sex', realizado: 8.2, previsto: 8.0 },
    { dia: 'Sáb', realizado: 3.2, previsto: 0.0 },
    { dia: 'Dom', realizado: 0.0, previsto: 0.0 },
  ];

  const items = data || defaultData;
  const maxHours = 12;

  const totalRealizado = items.reduce((acc, curr) => acc + curr.realizado, 0).toFixed(1);
  const totalPrevisto = items.reduce((acc, curr) => acc + curr.previsto, 0).toFixed(1);

  return (
    <div className="card-taste rounded-2xl bg-white dark:bg-[#111622] p-6 shadow-xs border border-slate-200/90 dark:border-slate-800 flex flex-col justify-between">
      {/* Header com Título e Legenda */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 gap-2 border-b border-slate-100 dark:border-slate-800/80">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="font-display font-bold text-base text-slate-900 dark:text-white tracking-tight">
              Atividade Semanal de Jornada
            </h3>
            <span className="font-mono text-[10px] bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 px-2 py-0.5 rounded-md border border-slate-200 dark:border-slate-700/60">
              {totalRealizado}h / {totalPrevisto}h
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-0.5">
            Comparativo de horas realizadas vs escala prevista CLT
          </p>
        </div>

        {/* Legendas harmonizadas */}
        <div className="flex items-center gap-4 text-xs font-medium">
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-xs bg-sky-600 dark:bg-sky-500" />
            <span className="text-slate-700 dark:text-slate-200">Realizado</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-xs bg-slate-200 dark:bg-slate-700" />
            <span className="text-slate-500 dark:text-slate-400">Previsto</span>
          </div>
        </div>
      </div>

      {/* Área do Gráfico de Barras Duplas SVG */}
      <div className="pt-6 pb-2">
        <div className="relative h-48 flex items-end justify-between gap-2 sm:gap-6 px-2">
          {/* Linhas de grade horizontais técnicas */}
          <div className="absolute inset-0 flex flex-col justify-between pointer-events-none opacity-40">
            <div className="border-b border-dashed border-slate-200 dark:border-slate-800 w-full flex justify-end">
              <span className="text-[9px] font-mono text-slate-400 pr-1 -mt-2.5">12h</span>
            </div>
            <div className="border-b border-dashed border-slate-200 dark:border-slate-800 w-full flex justify-end">
              <span className="text-[9px] font-mono text-slate-400 pr-1 -mt-2.5">8h</span>
            </div>
            <div className="border-b border-dashed border-slate-200 dark:border-slate-800 w-full flex justify-end">
              <span className="text-[9px] font-mono text-slate-400 pr-1 -mt-2.5">4h</span>
            </div>
            <div className="border-b border-dashed border-slate-200 dark:border-slate-800 w-full flex justify-end">
              <span className="text-[9px] font-mono text-slate-400 pr-1 -mt-2.5">0h</span>
            </div>
          </div>

          {/* Colunas do gráfico */}
          {items.map((item, idx) => {
            const hRealizado = Math.min(100, (item.realizado / maxHours) * 100);
            const hPrevisto = Math.min(100, (item.previsto / maxHours) * 100);
            const isHovered = hoveredIdx === idx;
            const delta = (item.realizado - item.previsto).toFixed(1);
            const deltaSignal = Number(delta) > 0 ? `+${delta}h` : `${delta}h`;

            return (
              <div
                key={item.dia}
                onMouseEnter={() => setHoveredIdx(idx)}
                onMouseLeave={() => setHoveredIdx(null)}
                className="relative z-10 flex-1 flex flex-col items-center h-full justify-end group cursor-pointer"
              >
                {/* Tooltip de alta telemetria */}
                {isHovered && (
                  <div className="absolute -top-14 z-20 bg-slate-900 text-white text-[11px] font-mono py-1.5 px-3 rounded-lg shadow-xl whitespace-nowrap pointer-events-none border border-slate-700 animate-in fade-in zoom-in-95 duration-150">
                    <div className="text-[10px] text-slate-400 uppercase font-semibold">{item.dia} • Detalhes</div>
                    <div>Real: <strong className="text-white">{item.realizado}h</strong> | Prev: <span className="text-slate-300">{item.previsto}h</span></div>
                    <div className={Number(delta) >= 0 ? 'text-blue-300 font-bold' : 'text-rose-400 font-bold'}>
                      Balanço: {deltaSignal}
                    </div>
                  </div>
                )}

                {/* Duas barras com contraste tonal elegante e sem layout shift */}
                <div className="flex items-end gap-1.5 h-full w-full justify-center">
                  {/* Barra Realizada (Nordic Cyan sólido) */}
                  <div
                    style={{ height: `${hRealizado}%` }}
                    className="w-3 sm:w-4 rounded-t-xs bg-sky-600 dark:bg-sky-500 transition-[filter] duration-150 group-hover:brightness-110"
                  />
                  {/* Barra Prevista (Ardósia estrutural discreta) */}
                  <div
                    style={{ height: `${hPrevisto}%` }}
                    className="w-3 sm:w-4 rounded-t-xs bg-slate-200 dark:bg-slate-700/60 transition-colors duration-150 group-hover:bg-slate-300 dark:group-hover:bg-slate-600"
                  />
                </div>

                {/* Rótulo do dia */}
                <span className="font-mono text-xs font-semibold text-slate-500 dark:text-slate-400 mt-2">
                  {item.dia}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
