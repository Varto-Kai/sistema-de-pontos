import React from 'react';

interface BalancePoint {
  mes: string;
  saldo: number; // em horas
}

export const BalanceHistoryCard: React.FC = () => {
  const points: BalancePoint[] = [
    { mes: 'Jul', saldo: 2 },
    { mes: 'Ago', saldo: 4 },
    { mes: 'Set', saldo: 3 },
    { mes: 'Out', saldo: 9 },
    { mes: 'Nov', saldo: 5 },
    { mes: 'Dez', saldo: 8 },
    { mes: 'Jan', saldo: 10 },
  ];

  // SVG dimensions
  const width = 500;
  const height = 150;
  const paddingX = 30;
  const paddingY = 20;

  const minVal = 0;
  const maxVal = 12;

  const getX = (idx: number) => paddingX + (idx / (points.length - 1)) * (width - 2 * paddingX);
  const getY = (val: number) => height - paddingY - ((val - minVal) / (maxVal - minVal)) * (height - 2 * paddingY);

  // Construção do path suave com curvas cúbicas
  let pathD = `M ${getX(0)} ${getY(points[0].saldo)}`;
  for (let i = 0; i < points.length - 1; i++) {
    const x0 = getX(i);
    const y0 = getY(points[i].saldo);
    const x1 = getX(i + 1);
    const y1 = getY(points[i + 1].saldo);
    const cx0 = x0 + (x1 - x0) / 2;
    const cy0 = y0;
    const cx1 = x0 + (x1 - x0) / 2;
    const cy1 = y1;
    pathD += ` C ${cx0} ${cy0}, ${cx1} ${cy1}, ${x1} ${y1}`;
  }

  const fillD = `${pathD} L ${getX(points.length - 1)} ${height - paddingY} L ${getX(0)} ${height - paddingY} Z`;

  return (
    <div className="rounded-2xl bg-white dark:bg-slate-900 p-6 shadow-sm border border-slate-200/90 dark:border-slate-800 flex flex-col justify-between">
      <div className="pb-3 border-b border-slate-100 dark:border-slate-800/80 flex items-center justify-between">
        <div>
          <h3 className="font-display font-bold text-base text-slate-900 dark:text-white">
            Evolução do Banco de Horas
          </h3>
          <p className="text-xs text-slate-400">
            Histórico semestral de saldo acumulado (horas)
          </p>
        </div>
        <span className="text-xs font-mono font-bold text-emerald-600 dark:text-emerald-400">
          +10h atual
        </span>
      </div>

      <div className="my-auto pt-2">
        <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-36 overflow-visible">
          <defs>
            <linearGradient id="balanceGradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#141CC9" stopOpacity="0.25" />
              <stop offset="100%" stopColor="#141CC9" stopOpacity="0.0" />
            </linearGradient>
          </defs>

          {/* Linhas de Grade de Fundo */}
          <line
            x1={paddingX}
            y1={getY(0)}
            x2={width - paddingX}
            y2={getY(0)}
            stroke="currentColor"
            className="text-slate-200 dark:text-slate-800"
            strokeDasharray="4 4"
          />
          <line
            x1={paddingX}
            y1={getY(6)}
            x2={width - paddingX}
            y2={getY(6)}
            stroke="currentColor"
            className="text-slate-200 dark:text-slate-800"
            strokeDasharray="4 4"
          />
          <line
            x1={paddingX}
            y1={getY(12)}
            x2={width - paddingX}
            y2={getY(12)}
            stroke="currentColor"
            className="text-slate-200 dark:text-slate-800"
            strokeDasharray="4 4"
          />

          {/* Área preenchida */}
          <path d={fillD} fill="url(#balanceGradient)" />

          {/* Linha de contorno spline */}
          <path
            d={pathD}
            fill="none"
            stroke="#141CC9"
            strokeWidth="3.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          {/* Pontos nas coordenadas */}
          {points.map((p, idx) => (
            <g key={p.mes}>
              <circle
                cx={getX(idx)}
                cy={getY(p.saldo)}
                r="4.5"
                className="fill-white dark:fill-slate-900 stroke-[#141CC9]"
                strokeWidth="2.5"
              />
              <text
                x={getX(idx)}
                y={height - 4}
                textAnchor="middle"
                className="text-[11px] font-semibold fill-slate-500 font-sans"
              >
                {p.mes}
              </text>
            </g>
          ))}
        </svg>
      </div>
    </div>
  );
};
