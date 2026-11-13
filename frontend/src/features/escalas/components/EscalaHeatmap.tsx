import React, { useState } from 'react';
import {
  Calendar as CalendarIcon,
  ChevronLeft,
  ChevronRight,
  AlertTriangle,
  AlertCircle,
  Users,
} from 'lucide-react';
import type { HeatmapResponse, HeatmapDia } from '../types';

interface EscalaHeatmapProps {
  data: HeatmapResponse;
  currentMonth: string;
  onMonthChange: (newMonth: string) => void;
  selectedTurnoId?: number;
  onSelectTurnoId: (turnoId?: number) => void;
  onOpenEmergencia: (dia: string, turnoId: number) => void;
  onOpenNovaSolicitacao: (dia: string, turnoId: number) => void;
  isGestor: boolean;
}

const DIAS_SEMANA_HEADERS = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom'];

export const EscalaHeatmap: React.FC<EscalaHeatmapProps> = ({
  data,
  currentMonth,
  onMonthChange,
  selectedTurnoId,
  onSelectTurnoId,
  onOpenEmergencia,
  onOpenNovaSolicitacao,
  isGestor,
}) => {
  const [selectedDay, setSelectedDay] = useState<HeatmapDia | null>(null);

  // Navegação de mês
  const handlePrevMonth = () => {
    const [ano, mes] = currentMonth.split('-').map(Number);
    const d = new Date(ano, mes - 2, 1);
    onMonthChange(`${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`);
  };

  const handleNextMonth = () => {
    const [ano, mes] = currentMonth.split('-').map(Number);
    const d = new Date(ano, mes, 1);
    onMonthChange(`${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`);
  };

  // Cálculo de dias vazios no início para alinhar com segunda-feira (0 = Seg, 6 = Dom)
  const primeiroDia = data.dias[0];
  const espacosInicio = primeiroDia ? primeiroDia.dia_semana : 0;

  // Métricas rápidas
  const totalCriticos = data.dias.reduce((acc, d) => {
    return acc + d.turnos.filter((t) => t.status_quorum === 'CRITICO').length;
  }, 0);

  const totalAtencao = data.dias.reduce((acc, d) => {
    return acc + d.turnos.filter((t) => t.status_quorum === 'ATENCAO').length;
  }, 0);

  return (
    <div className="space-y-6">
      {/* Barra de Controles & Métricas Executivas */}
      <div className="card-taste flex flex-col lg:flex-row items-start lg:items-center justify-between gap-4 bg-white dark:bg-[#0D1524] p-4 sm:p-5 rounded-2xl border border-slate-200/90 dark:border-[#1E2D44] shadow-xs">
        
        {/* Navegador de Mês */}
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-sky-500/10 text-sky-600 dark:text-sky-400 shrink-0">
            <CalendarIcon className="w-5 h-5" />
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={handlePrevMonth}
              className="btn-pressable p-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300 transition-colors"
              title="Mês anterior"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <span className="font-display font-extrabold text-base text-slate-900 dark:text-white min-w-36 text-center capitalize">
              {new Date(currentMonth + '-02').toLocaleDateString('pt-BR', { month: 'long', year: 'numeric' })}
            </span>
            <button
              onClick={handleNextMonth}
              className="btn-pressable p-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300 transition-colors"
              title="Próximo mês"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Filtro por Turno */}
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-xs text-slate-500 dark:text-slate-400 font-mono uppercase tracking-wider">Turno:</span>
          <button
            onClick={() => onSelectTurnoId(undefined)}
            className={`btn-pressable px-3.5 py-1.5 text-xs font-bold rounded-xl transition-all ${
              selectedTurnoId === undefined
                ? 'bg-sky-600 text-white shadow-xs shadow-sky-600/20'
                : 'bg-slate-100 dark:bg-slate-800/80 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700 border border-slate-200/80 dark:border-slate-700'
            }`}
          >
            Todos os Turnos
          </button>
          {data.turnos_configurados.map((turno) => (
            <button
              key={turno.id}
              onClick={() => onSelectTurnoId(turno.id)}
              className={`btn-pressable px-3.5 py-1.5 text-xs font-bold rounded-xl transition-all ${
                selectedTurnoId === turno.id
                  ? 'bg-sky-600 text-white shadow-xs shadow-sky-600/20'
                  : 'bg-slate-100 dark:bg-slate-800/80 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700 border border-slate-200/80 dark:border-slate-700'
              }`}
            >
              {turno.nome}
            </button>
          ))}
        </div>

        {/* Pílulas de Quórum Telemetria */}
        <div className="flex items-center gap-2.5 text-xs font-mono">
          <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-rose-500/10 text-rose-600 dark:text-rose-400 border border-rose-500/30 font-bold tabular-nums">
            <AlertCircle className="w-3.5 h-3.5" />
            <span>{totalCriticos} Déficit</span>
          </div>
          <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/30 font-bold tabular-nums">
            <AlertTriangle className="w-3.5 h-3.5" />
            <span>{totalAtencao} Atenção</span>
          </div>
        </div>
      </div>

      {/* Grade do Calendário (Heatmap) */}
      <div className="card-taste bg-white dark:bg-[#0D1524] rounded-3xl border border-slate-200/90 dark:border-[#1E2D44] p-4 sm:p-6 shadow-xs overflow-x-auto">
        
        {/* Cabeçalho dos Dias da Semana */}
        <div className="grid grid-cols-7 gap-2.5 mb-3 min-w-[720px]">
          {DIAS_SEMANA_HEADERS.map((dia, idx) => (
            <div
              key={dia}
              className={`text-center py-2.5 text-xs font-mono font-bold uppercase tracking-wider ${
                idx === 6
                  ? 'text-rose-600 dark:text-rose-400 bg-rose-500/10 rounded-xl border border-rose-500/20'
                  : 'text-slate-500 dark:text-slate-400'
              }`}
            >
              {dia}
            </div>
          ))}
        </div>

        {/* Grade de Dias */}
        <div className="grid grid-cols-7 gap-2.5 min-w-[720px]">
          {/* Espaços vazios no início do mês */}
          {Array.from({ length: espacosInicio }).map((_, i) => (
            <div
              key={`empty-${i}`}
              className="min-h-[115px] rounded-2xl bg-slate-50/40 dark:bg-[#0A101D]/40 border border-dashed border-slate-200/60 dark:border-slate-800/60"
            />
          ))}

          {/* Células dos Dias Reais */}
          {data.dias.map((dia) => {
            const isSelected = selectedDay?.data === dia.data;
            const hasCritico = dia.turnos.some((t) => t.status_quorum === 'CRITICO');
            const hasAtencao = dia.turnos.some((t) => t.status_quorum === 'ATENCAO');

            let cardBorder = 'border-slate-200/90 dark:border-[#1E2D44]';
            if (isSelected) {
              cardBorder = 'ring-2 ring-sky-500 border-sky-500 shadow-md bg-sky-500/[0.04] dark:bg-sky-500/[0.06]';
            } else if (hasCritico) {
              cardBorder = 'border-rose-500/50 dark:border-rose-500/50 bg-rose-500/[0.03] dark:bg-rose-950/20';
            } else if (hasAtencao) {
              cardBorder = 'border-amber-500/50 dark:border-amber-500/50 bg-amber-500/[0.02]';
            }

            return (
              <div
                key={dia.data}
                onClick={() => setSelectedDay(dia)}
                className={`min-h-[115px] p-3 rounded-2xl border transition-all cursor-pointer flex flex-col justify-between hover:-translate-y-0.5 hover:shadow-md ${cardBorder} ${
                  dia.is_domingo && !hasCritico
                    ? 'bg-rose-50/20 dark:bg-rose-950/15'
                    : !isSelected && !hasCritico
                    ? 'bg-white dark:bg-[#131E33]'
                    : ''
                }`}
              >
                {/* Topo do Card de Dia */}
                <div className="flex items-center justify-between">
                  <span
                    className={`text-xs font-display font-extrabold ${
                      dia.is_domingo
                        ? 'text-rose-600 dark:text-rose-400'
                        : 'text-slate-900 dark:text-white'
                    }`}
                  >
                    {dia.dia_mes}
                  </span>
                  {dia.is_domingo && (
                    <span className="text-[9px] font-mono px-1.5 py-0.2 rounded-full bg-rose-500/10 text-rose-600 dark:text-rose-400 font-bold border border-rose-500/20">
                      DOM • ART. 386
                    </span>
                  )}
                </div>

                {/* Chips de Quórum dos Turnos */}
                <div className="space-y-1.5 my-1.5">
                  {dia.turnos.map((t) => {
                    const statusColors = {
                      OK: 'bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border-emerald-500/30',
                      ATENCAO: 'bg-amber-500/10 text-amber-700 dark:text-amber-300 border-amber-500/30',
                      CRITICO: 'bg-rose-500/10 text-rose-700 dark:text-rose-300 border-rose-500/30 font-bold animate-pulse',
                    };

                    return (
                      <div
                        key={t.turno_id}
                        className={`px-2 py-0.5 rounded-lg text-[10px] font-mono flex items-center justify-between border ${statusColors[t.status_quorum]} tabular-nums`}
                        title={`${t.turno_nome} (${t.horario_inicio}-${t.horario_fim}): ${t.total_escalado}/${t.minimo_operacional} operadores`}
                      >
                        <span className="truncate max-w-[55px] font-medium">{t.turno_nome.split(' ')[0]}</span>
                        <span className="font-bold">
                          {t.total_escalado}/{t.minimo_operacional}
                        </span>
                      </div>
                    );
                  })}
                </div>

                {/* Footer do Card com Indicador Visual */}
                <div className="flex items-center justify-between text-[10px] text-slate-400 font-mono">
                  <span className="truncate text-[10px] tabular-nums">
                    {dia.turnos.reduce((acc, t) => acc + t.total_escalado, 0)} op
                  </span>
                  {hasCritico && <span className="text-rose-500 font-bold text-xs" title="Déficit Crítico de Quórum">🚨</span>}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Inspetor Lateral / Drawer do Dia Selecionado */}
      {selectedDay && (
        <div className="card-taste bg-white dark:bg-[#0D1524] rounded-3xl border border-sky-500/40 dark:border-sky-500/40 p-6 sm:p-7 shadow-xl animate-in fade-in slide-in-from-bottom-2 space-y-6">
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-4 border-b border-slate-100 dark:border-[#1E2D44]">
            <div className="flex items-center gap-3">
              <span className="p-2.5 rounded-2xl bg-sky-500/10 text-sky-600 dark:text-sky-400 shrink-0">
                <Users className="w-5 h-5" />
              </span>
              <div>
                <h3 className="text-base sm:text-lg font-display font-extrabold text-slate-900 dark:text-white">
                  Detalhamento Operacional: {selectedDay.dia_mes} de{' '}
                  {new Date(selectedDay.data + 'T00:00:00').toLocaleDateString('pt-BR', { month: 'long', year: 'numeric' })}
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400 font-sans mt-0.5">
                  {selectedDay.is_domingo
                    ? 'Domingo de escala especial (Proteção Art. 386 CLT e Lei 10.101/2000)'
                    : 'Dia útil regular de atendimento ao cliente / Call Center ISP'}
                </p>
              </div>
            </div>

            <button
              onClick={() => setSelectedDay(null)}
              className="btn-pressable px-3 py-1.5 rounded-xl border border-slate-200 dark:border-[#1E2D44] text-xs font-semibold text-slate-500 hover:text-slate-800 dark:hover:text-slate-200"
            >
              Fechar Detalhes ✕
            </button>
          </div>

          {/* Cards dos Turnos do Dia */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {selectedDay.turnos.map((turno) => (
              <div
                key={turno.turno_id}
                className="bg-slate-50/80 dark:bg-[#131E33] rounded-2xl p-4 sm:p-5 border border-slate-200/90 dark:border-[#1E2D44] flex flex-col justify-between space-y-4"
              >
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <h4 className="text-sm font-display font-bold text-slate-900 dark:text-white">
                      {turno.turno_nome}
                    </h4>
                    <span className="text-xs font-mono font-bold text-slate-500 dark:text-slate-400">
                      {turno.horario_inicio} - {turno.horario_fim}
                    </span>
                  </div>

                  <div className="flex items-center gap-2 mb-3.5 text-xs font-mono">
                    <span
                      className={`px-2.5 py-0.5 rounded-full border ${
                        turno.status_quorum === 'OK'
                          ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20'
                          : turno.status_quorum === 'ATENCAO'
                          ? 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/20'
                          : 'bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/20 font-bold'
                      }`}
                    >
                      Quórum: {turno.total_escalado} / {turno.minimo_operacional} mín
                    </span>
                  </div>

                  {/* Operadores Escalados */}
                  <div className="space-y-2 mb-4">
                    <span className="text-[10px] font-mono font-bold text-slate-400 uppercase tracking-wider block">
                      Operadores Alocados ({turno.colaboradores.length}):
                    </span>
                    {turno.colaboradores.length === 0 ? (
                      <p className="text-xs text-rose-500 dark:text-rose-400 italic">
                        Nenhum operador alocado. Turno desguarnecido!
                      </p>
                    ) : (
                      turno.colaboradores.map((colab) => (
                        <div
                          key={colab.colaborador_id}
                          className="flex items-center justify-between text-xs py-1.5 px-3 rounded-xl bg-white dark:bg-[#0D1524] border border-slate-200/80 dark:border-[#1E2D44]"
                        >
                          <span className="font-semibold text-slate-800 dark:text-slate-200">
                            {colab.nome}
                          </span>
                          <span className="text-[10px] font-mono font-bold text-sky-600 dark:text-sky-400">
                            {colab.origem_escala}
                          </span>
                        </div>
                      ))
                    )}
                  </div>
                </div>

                {/* Ações Rápidas por Turno */}
                <div className="flex items-center gap-2 pt-3 border-t border-slate-200/70 dark:border-[#1E2D44]">
                  {isGestor && (
                    <button
                      onClick={() => onOpenEmergencia(selectedDay.data, turno.turno_id)}
                      className="btn-pressable flex-1 px-3 py-2 text-xs font-bold rounded-xl bg-rose-600 hover:bg-rose-500 text-white shadow-xs transition-all"
                    >
                      Alocar Emergência
                    </button>
                  )}
                  <button
                    onClick={() => onOpenNovaSolicitacao(selectedDay.data, turno.turno_id)}
                    className="btn-pressable flex-1 px-3 py-2 text-xs font-bold rounded-xl border border-sky-500/40 text-sky-600 dark:text-sky-400 hover:bg-sky-500/10 transition-all"
                  >
                    Solicitar Permuta
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
