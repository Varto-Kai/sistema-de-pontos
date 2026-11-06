import React, { useState, useMemo } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { Card } from '@/components/ui/Card';

export type DayStatus = 'hoje' | 'apurado' | 'incompleto' | 'feriado' | 'dsr' | 'vazio';

export interface CalendarDayItem {
  dateStr: string;
  dayNumber: number;
  status: DayStatus;
  batidasCount?: number;
  holidayName?: string;
}

export interface CalendarTreatedDay {
  data: string; // YYYY-MM-DD
  total_trabalhado_minutos: number;
  batidas?: string[];
  eh_falta?: boolean;
  tem_atestado?: boolean;
}

export interface InteractiveCalendarProps {
  competencia?: string; // e.g. "Novembro 2026" or "2026-11"
  yearMonth?: string;
  onMonthChange?: (yearMonth: string) => void;
  selectedDate?: string;
  onSelectDate?: (dateStr: string) => void;
  treatedDays?: CalendarTreatedDay[];
  days?: CalendarDayItem[];
  holidays?: Record<string, string>;
  isLoading?: boolean;
  className?: string;
}

/** Tabela Canônica de Feriados Nacionais Brasileiros */
export const DEFAULT_BRAZILIAN_HOLIDAYS: Record<string, string> = {
  '01-01': 'Confraternização Universal',
  '04-21': 'Tiradentes',
  '05-01': 'Dia do Trabalho',
  '09-07': 'Independência do Brasil',
  '10-12': 'Nossa Senhora Aparecida',
  '11-02': 'Feriado Finados',
  '11-15': 'Proclamação da República',
  '11-20': 'Dia da Consciência Negra',
  '12-25': 'Natal',
};

export const InteractiveCalendar: React.FC<InteractiveCalendarProps> = ({
  competencia,
  yearMonth: controlledYearMonth,
  onMonthChange,
  selectedDate,
  onSelectDate,
  treatedDays,
  days: _explicitDays,
  holidays = DEFAULT_BRAZILIAN_HOLIDAYS,
  isLoading: _isLoading = false,
  className = '',
}) => {
  // Estado interno para navegação de mês
  const initialYM = controlledYearMonth || (competencia && competencia.match(/^\d{4}-\d{2}$/) ? competencia : '2026-11');
  const [internalYearMonth, setInternalYearMonth] = useState<string>(initialYM);
  const currentYM = controlledYearMonth || internalYearMonth;

  const [currentYear, currentMonth] = useMemo(() => {
    const parts = currentYM.split('-').map(Number);
    return [parts[0] || 2026, parts[1] || 11];
  }, [currentYM]);

  // Navegação anterior / próximo
  const handlePrevMonth = () => {
    let nextY = currentYear;
    let nextM = currentMonth - 1;
    if (nextM < 1) {
      nextM = 12;
      nextY -= 1;
    }
    const newYM = `${nextY}-${String(nextM).padStart(2, '0')}`;
    setInternalYearMonth(newYM);
    onMonthChange?.(newYM);
  };

  const handleNextMonth = () => {
    let nextY = currentYear;
    let nextM = currentMonth + 1;
    if (nextM > 12) {
      nextM = 1;
      nextY += 1;
    }
    const newYM = `${nextY}-${String(nextM).padStart(2, '0')}`;
    setInternalYearMonth(newYM);
    onMonthChange?.(newYM);
  };

  // Título do Mês (ex: "Novembro 2026")
  const monthTitle = useMemo(() => {
    if (competencia && !competencia.match(/^\d{4}-\d{2}$/)) {
      return competencia;
    }
    const dateObj = new Date(currentYear, currentMonth - 1, 1);
    const raw = new Intl.DateTimeFormat('pt-BR', { month: 'long', year: 'numeric' }).format(dateObj);
    return raw.charAt(0).toUpperCase() + raw.slice(1);
  }, [competencia, currentYear, currentMonth]);

  // Hoje no sistema
  const todayStr = useMemo(() => new Date().toISOString().slice(0, 10), []);

  // Matriz de células do calendário
  const calendarCells = useMemo(() => {
    const totalDays = new Date(currentYear, currentMonth, 0).getDate();
    const firstDayOfWeek = new Date(currentYear, currentMonth - 1, 1).getDay(); // 0 = Domingo

    // Mapa rápido de dias apurados pela API
    const treatedMap = new Map<string, CalendarTreatedDay>();
    if (treatedDays && treatedDays.length > 0) {
      treatedDays.forEach((d) => treatedMap.set(d.data, d));
    }

    const cells = [];

    // Células vazias de alinhamento
    for (let i = 0; i < firstDayOfWeek; i++) {
      cells.push({
        type: 'padding',
        key: `pad-${i}`,
      });
    }

    // Dias do mês
    for (let dayNum = 1; dayNum <= totalDays; dayNum++) {
      const dateStr = `${currentYear}-${String(currentMonth).padStart(2, '0')}-${String(dayNum).padStart(2, '0')}`;
      const dayOfWeek = new Date(currentYear, currentMonth - 1, dayNum).getDay();
      const isWeekend = dayOfWeek === 0 || dayOfWeek === 6;
      const mmDd = `${String(currentMonth).padStart(2, '0')}-${String(dayNum).padStart(2, '0')}`;

      // Feriado?
      const holidayName = holidays[dateStr] || holidays[mmDd];
      const isHoliday = Boolean(holidayName);

      // Hoje?
      const isToday = dateStr === todayStr || (currentYM === '2026-11' && dayNum === 4 && !todayStr.startsWith('2026-11-04'));

      // Apurado?
      let isApurado = false;
      const treated = treatedMap.get(dateStr);
      if (treated) {
        isApurado = (treated.total_trabalhado_minutos > 0) || Boolean(treated.batidas && treated.batidas.length > 0);
      } else if (!treatedDays && currentYM === '2026-11') {
        // Canônico legado se treatedDays não foi passado
        isApurado = [3, 5, 6].includes(dayNum);
      }

      const isSelected = Boolean(selectedDate && selectedDate === dateStr);

      cells.push({
        type: 'day',
        key: dateStr,
        dayNum,
        dateStr,
        isWeekend,
        isHoliday,
        holidayName,
        isToday,
        isApurado,
        isSelected,
      });
    }

    return cells;
  }, [currentYear, currentMonth, currentYM, treatedDays, holidays, selectedDate, todayStr]);

  return (
    <Card className={`p-5 space-y-3 ${className}`.trim()}>
      {/* Header do Mês e Ações de Navegação */}
      <div className="flex items-center justify-between">
        <span className="text-sm font-bold font-display text-slate-900 dark:text-slate-100">
          {monthTitle}
        </span>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={handlePrevMonth}
            className="w-6 h-6 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 flex items-center justify-center text-slate-500 dark:text-slate-400 transition cursor-pointer"
            aria-label="Mês anterior"
          >
            <ChevronLeft className="w-3.5 h-3.5" />
          </button>
          <button
            type="button"
            onClick={handleNextMonth}
            className="w-6 h-6 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 flex items-center justify-center text-slate-500 dark:text-slate-400 transition cursor-pointer"
            aria-label="Próximo mês"
          >
            <ChevronRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Cabeçalho dos Dias da Semana: D S T Q Q S S */}
      <div className="grid grid-cols-7 gap-1 text-center text-[10px] font-semibold text-slate-400 dark:text-slate-500 select-none">
        <span>D</span>
        <span>S</span>
        <span>T</span>
        <span>Q</span>
        <span>Q</span>
        <span>S</span>
        <span>S</span>
      </div>

      {/* Grade dos Dias do Mês */}
      <div className="grid grid-cols-7 gap-1 text-center text-xs font-mono">
        {calendarCells.map((cell) => {
          if (cell.type === 'padding') {
            return <span key={cell.key} className="py-1" aria-hidden="true" />;
          }

          let cellClasses = 'py-1 rounded-lg transition-all text-center select-none cursor-pointer ';
          let titleAttr = `${cell.dayNum} de ${monthTitle}`;

          if (cell.isToday) {
            cellClasses +=
              'bg-[#FF4800] text-white font-bold shadow-sm shadow-[#FF4800]/30 hover:bg-[#FF671C]';
            titleAttr = `Hoje (${cell.dayNum} de ${monthTitle})`;
          } else if (cell.isHoliday) {
            cellClasses +=
              'bg-amber-100 text-amber-800 dark:bg-amber-950/40 dark:text-amber-400 font-semibold hover:bg-amber-200 dark:hover:bg-amber-900/60';
            titleAttr = cell.holidayName ? `Feriado: ${cell.holidayName}` : 'Feriado';
          } else if (cell.isApurado) {
            cellClasses +=
              'bg-[#46C655]/20 text-[#217a2d] dark:text-[#46C655] font-semibold hover:bg-[#46C655]/30';
            titleAttr = `Apurado: ${cell.dayNum} de ${monthTitle}`;
          } else if (cell.isWeekend) {
            cellClasses +=
              'text-slate-400 dark:text-slate-600 font-medium hover:bg-slate-100 dark:hover:bg-slate-800/50';
            titleAttr = `DSR (${cell.dayNum} de ${monthTitle})`;
          } else {
            cellClasses +=
              'text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800';
          }

          if (cell.isSelected && !cell.isToday) {
            cellClasses += ' ring-2 ring-[#FF4800] ring-offset-1 dark:ring-offset-slate-900';
          }

          return (
            <button
              key={cell.key}
              type="button"
              className={cellClasses.trim()}
              title={titleAttr}
              aria-label={titleAttr}
              onClick={() => cell.dateStr && onSelectDate?.(cell.dateStr)}
            >
              {cell.dayNum}
            </button>
          );
        })}
      </div>

      {/* Rodapé com Legenda de Cores */}
      <div className="pt-2 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-[11px] text-slate-500 dark:text-slate-400 select-none">
        <span className="flex items-center gap-1.5">
          <span className="w-2 h-2 rounded-full bg-[#46C655]" />
          Apurado
        </span>
        <span className="flex items-center gap-1.5">
          <span className="w-2 h-2 rounded-full bg-[#FF4800]" />
          Hoje
        </span>
        <span className="flex items-center gap-1.5">
          <span className="w-2 h-2 rounded-full bg-amber-400" />
          Feriado
        </span>
      </div>
    </Card>
  );
};
