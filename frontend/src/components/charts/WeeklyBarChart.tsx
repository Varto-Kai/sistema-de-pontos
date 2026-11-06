import React from 'react';
import { Card } from '@/components/ui/Card';

export interface DayBarData {
  label: string; // 'Seg' | 'Ter' | 'Qua' | 'Qui' | 'Sex' | 'Sáb' | 'Dom' or 'S' | 'T' | 'Q' ...
  dayName?: string;
  dayLabel?: string;
  dateStr?: string;
  minutesWorked?: number;
  expectedMinutes?: number;
  percentage?: number;
  isToday?: boolean;
  isWeekend?: boolean;
  hoursFormatted?: string;
  tooltip?: string;
}

export interface WeeklyBarChartProps {
  days?: DayBarData[];
  totalWorkedFormatted?: string;
  expectedHoursFormatted?: string;
  totalMinutes?: number;
  totalFormatted?: {
    hours: number | string;
    minutes: number | string;
  };
  badgeText?: string;
  title?: string;
  isLoading?: boolean;
  onDayClick?: (day: DayBarData, index: number) => void;
  className?: string;
}

export const CANONICAL_WEEKLY_DAYS: DayBarData[] = [
  { label: 'S', dayName: 'Segunda', minutesWorked: 480, percentage: 78, tooltip: 'Segunda: 08h00' },
  { label: 'T', dayName: 'Terça', minutesWorked: 495, percentage: 85, tooltip: 'Terça: 08h15' },
  { label: 'Q', dayName: 'Quarta', minutesWorked: 520, percentage: 92, isToday: true, tooltip: 'Quarta (Hoje)' },
  { label: 'Q', dayName: 'Quinta', minutesWorked: 480, percentage: 76, tooltip: 'Quinta: 08h00' },
  { label: 'S', dayName: 'Sexta', minutesWorked: 450, percentage: 70, tooltip: 'Sexta: 08h00' },
  { label: 'S', dayName: 'Sábado', minutesWorked: 0, percentage: 18, isWeekend: true, tooltip: 'Sábado: DSR' },
  { label: 'D', dayName: 'Domingo', minutesWorked: 0, percentage: 18, isWeekend: true, tooltip: 'Domingo: DSR' },
];

export const WeeklyBarChart: React.FC<WeeklyBarChartProps> = ({
  days,
  totalWorkedFormatted,
  expectedHoursFormatted: _expectedHoursFormatted,
  totalMinutes,
  totalFormatted,
  badgeText = 'Esta Semana',
  title = 'Horas Registradas na Semana',
  isLoading: _isLoading = false,
  onDayClick,
  className = '',
}) => {
  // Se days não foi fornecido ou está vazio, usa o mock canônico
  const barDays = (days && days.length > 0) ? days : CANONICAL_WEEKLY_DAYS;

  // Extração das horas e minutos totais
  let displayHours: string | number = '34';
  let displayMinutes: string | number = '30';

  if (totalWorkedFormatted && totalWorkedFormatted.includes(':')) {
    const parts = totalWorkedFormatted.split(':');
    displayHours = parts[0] || '00';
    displayMinutes = parts[1] || '00';
  } else if (totalFormatted) {
    displayHours = totalFormatted.hours;
    displayMinutes = totalFormatted.minutes;
  } else if (totalMinutes !== undefined) {
    displayHours = Math.floor(totalMinutes / 60);
    displayMinutes = String(totalMinutes % 60).padStart(2, '0');
  }

  return (
    <Card className={`p-5 flex flex-col justify-between space-y-4 ${className}`.trim()}>
      {/* Header do Card */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold font-display text-slate-900 dark:text-slate-100">
            {title}
          </h3>
          <p className="text-2xl font-extrabold font-display tracking-tight mt-1 text-slate-900 dark:text-white">
            {displayHours}
            <span className="text-sm font-normal text-slate-400 ml-0.5 font-sans">h</span>{' '}
            {displayMinutes}
            <span className="text-sm font-normal text-slate-400 ml-0.5 font-sans">m</span>
          </p>
        </div>
        <span className="px-3 py-1 rounded-full text-[11px] font-semibold bg-[#46C655]/15 text-[#217a2d] dark:bg-[#46C655]/20 dark:text-[#46C655] border border-[#46C655]/30">
          {badgeText}
        </span>
      </div>

      {/* Grade de 7 Colunas de Barras */}
      <div
        className="grid grid-cols-7 gap-2.5 items-end h-32 pt-4 px-1"
        role="region"
        aria-label="Gráfico de horas da semana"
      >
        {barDays.map((item, index) => {
          // Normalização do label de 1 caractere ou abreviação
          const rawLabel = item.label || item.dayLabel || ['S', 'T', 'Q', 'Q', 'S', 'S', 'D'][index];
          const shortLabel = rawLabel.length > 1 ? rawLabel.charAt(0).toUpperCase() : rawLabel;

          // Altura percentual (clamp mínimo de 8% para visibilidade das curvas das pílulas)
          const barHeight = Math.max(
            item.percentage ?? (item.minutesWorked ? Math.min(Math.round((item.minutesWorked / 480) * 80), 100) : 0),
            item.isWeekend ? 18 : 8
          );

          // Quarta-feira / Hoje destacado em Laranja GBSN #FF4800 com glow
          const isToday = Boolean(item.isToday || (index === 2 && !days));
          const isFriday = index === 4;
          const isWeekend = Boolean(item.isWeekend || index >= 5);

          let barBgClasses = 'bg-[#46C655]/75 hover:bg-[#46C655]';
          let labelClasses = 'text-[10px] font-semibold text-slate-400 dark:text-slate-500';

          if (isToday) {
            barBgClasses =
              'bg-[#FF4800] hover:bg-[#FF671C] shadow-[0_0_12px_rgba(255,72,0,0.35)]';
            labelClasses = 'text-[10px] font-bold text-[#FF4800]';
          } else if (isWeekend) {
            barBgClasses =
              'bg-slate-200 dark:bg-slate-700/80 hover:bg-slate-300 dark:hover:bg-slate-600';
          } else if (isFriday) {
            // Sexta-feira: Roxo/Índigo #5646CE
            barBgClasses = 'bg-[#5646CE] hover:bg-[#4839b2]';
          } else if (index === 1) {
            // Terça: 100% mint
            barBgClasses = 'bg-[#46C655] hover:bg-[#3ba848]';
          } else if (index === 3) {
            // Quinta: 65% mint
            barBgClasses = 'bg-[#46C655]/65 hover:bg-[#46C655]';
          }

          const tooltipText =
            item.tooltip ||
            item.hoursFormatted ||
            `${item.dayName || rawLabel}: ${item.minutesWorked ? `${Math.floor(item.minutesWorked / 60)}h${String(item.minutesWorked % 60).padStart(2, '0')}` : isWeekend ? 'DSR' : '00h00'}`;

          return (
            <div
              key={`${shortLabel}-${index}`}
              className="flex flex-col items-center gap-1.5 h-full justify-end group cursor-pointer"
              onClick={() => onDayClick?.(item, index)}
            >
              <div
                className={`w-full rounded-xl transition-all duration-300 ease-out group-hover:scale-y-[1.03] origin-bottom ${barBgClasses}`}
                style={{ height: `${barHeight}%` }}
                title={tooltipText}
                aria-label={tooltipText}
                role="progressbar"
                aria-valuenow={barHeight}
                aria-valuemin={0}
                aria-valuemax={100}
              />
              <span className={labelClasses}>{shortLabel}</span>
            </div>
          );
        })}
      </div>
    </Card>
  );
};
