import React, { useState } from 'react';

interface DayActivity {
  dia: string;
  realizado: number; // em horas (ex: 8.5)
  previsto: number;  // em horas (ex: 8.0)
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
    { dia: 'Sáb', realizado: 3.5, previsto: 0.0 },
    { dia: 'Dom', realizado: 0.0, previsto: 0.0 },
  ];

  const items = data || defaultData;
  const maxHours = 12; // escala máxima do gráfico

  return (
    <div className="rounded-2xl bg-white dark:bg-slate-900 p-6 shadow-sm border border-slate-200/90 dark:border-slate-800 flex flex-col justify-between">
      {/* Header com Título e Legenda estilo BankDash */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 gap-2 border-b border-slate-100 dark:border-slate-800/80">
        <div>
          <h3 className="font-display font-bold text-base text-slate-900 dark:text-white">
            Atividade Semanal de Jornada
          </h3>
          <p className="text-xs text-slate-400">
            Comparativo de horas realizadas vs escala prevista
          </p>
        </div>

        {/* Legendas coloridas */}
        <div className="flex items-center gap-4 text-xs font-semibold">
          <div className="flex items-center gap-1.5">
            <span className="w-3 h-3 rounded-full bg-[#141CC9] dark:bg-blue-500" />
            <span className="text-slate-600 dark:text-slate-300">Horas Trabalhadas</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-3 h-3 rounded-full bg-[#46C655]" />
            <span className="text-slate-600 dark:text-slate-300">Escala Prevista</span>
          </div>
        </div>
      </div>

      {/* Área do Gráfico de Barras Duplas SVG */}
      <div className="pt-6 pb-2">
        <div className="relative h-48 flex items-end justify-between gap-2 sm:gap-6 px-2">
          {/* Linhas de grade horizontais */}
          <div className="absolute inset-0 flex flex-col justify-between pointer-events-none opacity-40">
            <div className="border-b border-dashed border-slate-200 dark:border-slate-800 w-full" />
            <div className="border-b border-dashed border-slate-200 dark:border-slate-800 w-full" />
            <div className="border-b border-dashed border-slate-200 dark:border-slate-800 w-full" />
            <div className="border-b border-slate-200 dark:border-slate-800 w-full" />
          </div>

          {/* Colunas do gráfico */}
          {items.map((item, idx) => {
            const hRealizado = Math.min(100, (item.realizado / maxHours) * 100);
            const hPrevisto = Math.min(100, (item.previsto / maxHours) * 100);
            const isHovered = hoveredIdx === idx;

            return (
              <div
                key={item.dia}
                onMouseEnter={() => setHoveredIdx(idx)}
                onMouseLeave={() => setHoveredIdx(null)}
                className="relative z-10 flex-1 flex flex-col items-center h-full justify-end group cursor-pointer"
              >
                {/* Tooltip no Hover */}
                {isHovered && (
                  <div className="absolute -top-12 z-20 bg-slate-900 text-white text-[11px] font-mono py-1 px-2.5 rounded-lg shadow-lg whitespace-nowrap pointer-events-none border border-slate-700">
                    <div>Realizado: <strong>{item.realizado}h</strong></div>
                    <div>Previsto: <strong>{item.previsto}h</strong></div>
                  </div>
                )}

                {/* Duas barras lado a lado estilo BankDash */}
                <div className="flex items-end gap-1.5 h-full w-full justify-center">
                  {/* Barra Realizada (Royal Blue) */}
                  <div
                    style={{ height: `${hRealizado}%` }}
                    className="w-3 sm:w-4 rounded-full bg-gradient-to-t from-[#141CC9] to-[#2D45E0] transition-all duration-300 group-hover:brightness-110"
                  />
                  {/* Barra Prevista (Mint Emerald) */}
                  <div
                    style={{ height: `${hPrevisto}%` }}
                    className="w-3 sm:w-4 rounded-full bg-[#46C655]/90 transition-all duration-300 group-hover:brightness-110"
                  />
                </div>

                {/* Nome do Dia */}
                <span className="mt-3 text-xs font-semibold text-slate-500 dark:text-slate-400 group-hover:text-slate-900 dark:group-hover:text-white transition-colors">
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
