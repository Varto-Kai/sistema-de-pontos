import React from 'react';

interface BalancePoint {
  mes: string;
  saldo: number;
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

  const width = 500;
  const height = 150;
  const paddingX = 35;
  const paddingY = 22;

  const minVal = 0;
  const maxVal = 12;

  const getX = (idx: number) => paddingX + (idx / (points.length - 1)) * (width - 2 * paddingX);
  const getY = (val: number) => height - paddingY - ((val - minVal) / (maxVal - minVal)) * (height - 2 * paddingY);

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
    <div className="card-taste rounded-2xl bg-white dark:bg-[#111622] p-6 shadow-xs border border-slate-200/90 dark:border-slate-800 flex flex-col justify-between">
      <div className="pb-3 border-b border-slate-100 dark:border-slate-800/80 flex items-center justify-between">
        <div>
          <h3 className="font-display font-bold text-base text-slate-900 dark:text-white tracking-tight">
            Evolução do Banco de Horas
          </h3>
          <p className="text-xs text-slate-400">
            Histórico semestral de saldo acumulado (horas apuradas)
          </p>
        </div>
        <span className="text-xs font-mono font-medium text-sky-700 dark:text-sky-300 bg-sky-50 dark:bg-sky-950/40 px-2.5 py-0.5 rounded-full border border-sky-200 dark:border-sky-800/60">
          +10.0h atual
        </span>
      </div>

      <div className="my-auto pt-2">
        <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-36 overflow-visible">
          <defs>
            <linearGradient id="balanceHistoryGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#0284C7" stopOpacity="0.18" />
              <stop offset="100%" stopColor="#0284C7" stopOpacity="0.0" />
            </linearGradient>
          </defs>

          {/* Linhas de Grade Técnicas */}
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

          {/* Rótulos dos eixos */}
          <text x={paddingX - 10} y={getY(0) + 3} textAnchor="end" className="text-[9px] fill-slate-400 font-mono">
            0h
          </text>
          <text x={paddingX - 10} y={getY(6) + 3} textAnchor="end" className="text-[9px] fill-slate-400 font-mono">
            6h
          </text>
          <text x={paddingX - 10} y={getY(12) + 3} textAnchor="end" className="text-[9px] fill-slate-400 font-mono">
            12h
          </text>

          {/* Área sombreada suave */}
          <path d={fillD} fill="url(#balanceHistoryGrad)" />

          {/* Linha principal com tom Nordic Cyan */}
          <path d={pathD} fill="none" stroke="#0284C7" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />

          {/* Pontos de dados com geometria SVG pura (sem CSS transform/scale para garantir ancoragem absoluta em cx/cy) */}
          {points.map((p, idx) => {
            const cx = getX(idx);
            const cy = getY(p.saldo);
            const isLast = idx === points.length - 1;

            return (
              <g key={p.mes} className="cursor-pointer group">
                {/* Hit area invisível estável para ancorar o cursor */}
                <circle cx={cx} cy={cy} r="14" fill="transparent" />
                {/* Halo concêntrico de hover ancorado na mesma coordenada (cx, cy) */}
                <circle
                  cx={cx}
                  cy={cy}
                  r={isLast ? 8 : 6.5}
                  fill="#0284C7"
                  className="opacity-0 group-hover:opacity-15 transition-opacity duration-150 pointer-events-none"
                />
                {/* Ponto principal sem CSS transform/scale para nunca deslocar do eixo */}
                <circle
                  cx={cx}
                  cy={cy}
                  r={isLast ? 4.5 : 3}
                  fill={isLast ? '#0284C7' : '#FFFFFF'}
                  stroke="#0284C7"
                  strokeWidth="2"
                  className="transition-[stroke-width] duration-150 group-hover:stroke-[3px] pointer-events-none"
                />
                <text
                  x={cx}
                  y={height - 4}
                  textAnchor="middle"
                  className="text-[10px] font-mono fill-slate-400 dark:fill-slate-500 pointer-events-none"
                >
                  {p.mes}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
};
