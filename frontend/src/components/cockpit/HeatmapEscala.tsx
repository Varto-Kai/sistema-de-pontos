import React from 'react';
import { cn } from '@/lib/utils';

interface HeatmapCellProps {
  dia: string; // 'Seg' … 'Dom'
  horas: number;
  turno?: string;
  onClick?: () => void;
  className?: string;
}

/**
 * Célula do heatmap de escala: 32–40px, focoável, tooltip com turno/horas.
 */
export function HeatmapCell({
  dia,
  horas,
  turno,
  onClick,
  className,
}: HeatmapCellProps) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={`${dia}: ${horas}h${turno ? ` · ${turno}` : ''}`}
      className={cn(
        'flex flex-col items-center justify-center gap-0.5 rounded-[var(--r-md)] border border-[var(--p-line)] bg-[var(--p-card)] p-1.5 text-center transition-colors duration-[var(--m-in)]',
        'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]',
        onClick ? 'cursor-pointer hover:bg-[var(--p-bg)]' : '',
        className
      )}
    >
      <span className="t-micro text-[var(--p-muted)] uppercase">{dia}</span>
      <span className="t-stat-sm font-mono text-[var(--p-ink)] tabular-nums">{horas}h</span>
      {turno && <span className="t-micro text-[var(--p-accent)]">{turno}</span>}
    </button>
  );
}

interface HeatmapEscalaProps {
  /** Dias da semana × turno. cells[col][row]. */
  dias: string[];
  turnos: string[];
  cells: Record<string, Record<string, { horas: number; turno?: string }>>;
  className?: string;
}

/**
 * Heatmap alto (7×N) + card pequeno de legenda ao lado (família tall-small).
 * Células 32–40px.
 */
export function HeatmapEscala({
  dias,
  turnos,
  cells,
  className,
}: HeatmapEscalaProps) {
  return (
    <div className={cn('grid gap-2', className)}>
      <div className="flex flex-col gap-1">
        {dias.map((dia) => (
          <div key={dia} className="t-micro text-[var(--p-muted)] text-right w-12">
            {dia}
          </div>
        ))}
      </div>
      <div className="flex-1 grid grid-cols-[repeat(7,minmax(0,1fr))] gap-1">
        {turnos.map((turno) => (
          <React.Fragment key={turno}>
            {dias.map((dia) => {
              const cell = cells[dia]?.[turno];
              return (
                <HeatmapCell
                  key={dia}
                  dia={dia}
                  horas={cell?.horas ?? 0}
                  turno={cell?.turno}
                />
              );
            })}
          </React.Fragment>
        ))}
      </div>
    </div>
  );
}
