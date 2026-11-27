import React, { useState } from 'react';
import {
  Calendar as CalendarIcon,
  ChevronLeft,
  ChevronRight,
  Users,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { StatusChip } from '@/components/cockpit/StatusChip';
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

  const primeiroDia = data.dias[0];
  const espacosInicio = primeiroDia ? primeiroDia.dia_semana : 0;

  const totalCriticos = data.dias.reduce(
    (acc, d) => acc + d.turnos.filter((t) => t.status_quorum === 'CRITICO').length,
    0
  );

  const totalAtencao = data.dias.reduce(
    (acc, d) => acc + d.turnos.filter((t) => t.status_quorum === 'ATENCAO').length,
    0
  );

  return (
    <div className="space-y-6">
      {/* Barra de Controles & Métricas Executivas */}
      <Card className="flex flex-col lg:flex-row items-start lg:items-center justify-between gap-4 bg-[var(--p-card)] p-4 sm:p-5 rounded-[var(--r-xl)] border-[var(--p-line)]">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)] text-[var(--p-accent)] shrink-0">
            <CalendarIcon className="w-5 h-5" />
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handlePrevMonth}
              aria-label="Mês anterior"
              className="p-2 rounded-[var(--r-md)] border border-[var(--p-line)] hover:bg-[var(--p-surface)] text-[var(--p-muted)] hover:text-[var(--p-ink)] transition-colors cursor-pointer"
              title="Mês anterior"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <span className="text-base font-semibold text-[var(--p-ink)] min-w-36 text-center capitalize">
              {new Date(currentMonth + '-02').toLocaleDateString('pt-BR', {
                month: 'long',
                year: 'numeric',
              })}
            </span>
            <button
              type="button"
              onClick={handleNextMonth}
              aria-label="Próximo mês"
              className="p-2 rounded-[var(--r-md)] border border-[var(--p-line)] hover:bg-[var(--p-surface)] text-[var(--p-muted)] hover:text-[var(--p-ink)] transition-colors cursor-pointer"
              title="Próximo mês"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Filtro por Turno */}
        <div className="flex items-center gap-2 flex-wrap">
          <span className="t-label text-[var(--p-muted)]">Turno:</span>
          <button
            type="button"
            onClick={() => onSelectTurnoId(undefined)}
            className={`px-3.5 py-1.5 text-xs font-medium rounded-[var(--r-btn)] border transition-colors cursor-pointer ${
              selectedTurnoId === undefined
                ? 'bg-[var(--p-action)] text-[var(--p-action-ink)] border-[var(--p-action)]'
                : 'bg-[var(--p-surface)] text-[var(--p-ink)] hover:bg-[var(--p-bg)] border-[var(--p-line)]'
            }`}
          >
            Todos os Turnos
          </button>
          {data.turnos_configurados.map((turno) => (
            <button
              key={turno.id}
              type="button"
              onClick={() => onSelectTurnoId(turno.id)}
              className={`px-3.5 py-1.5 text-xs font-medium rounded-[var(--r-btn)] border transition-colors cursor-pointer ${
                selectedTurnoId === turno.id
                  ? 'bg-[var(--p-action)] text-[var(--p-action-ink)] border-[var(--p-action)]'
                  : 'bg-[var(--p-surface)] text-[var(--p-ink)] hover:bg-[var(--p-bg)] border-[var(--p-line)]'
              }`}
            >
              {turno.nome}
            </button>
          ))}
        </div>

        {/* Pílulas de Quórum */}
        <div className="flex items-center gap-2.5">
          <StatusChip variant="danger" label={`${totalCriticos} Déficit`} />
          <StatusChip variant="warn" label={`${totalAtencao} Atenção`} />
        </div>
      </Card>

      {/* Grade do Calendário (Heatmap) */}
      <Card className="bg-[var(--p-card)] rounded-[var(--r-xl)] border-[var(--p-line)] p-4 sm:p-6 overflow-x-auto">
        <div className="grid grid-cols-7 gap-2.5 mb-3 min-w-[720px]">
          {DIAS_SEMANA_HEADERS.map((dia, idx) => (
            <div
              key={dia}
              className={`text-center py-2.5 t-label ${
                idx === 6
                  ? 'text-[var(--danger)] bg-[var(--danger)]/10 rounded-[var(--r-md)] border border-[var(--danger)]/25'
                  : 'text-[var(--p-muted)]'
              }`}
            >
              {dia}
            </div>
          ))}
        </div>

        <div className="grid grid-cols-7 gap-2.5 min-w-[720px]">
          {Array.from({ length: espacosInicio }).map((_, i) => (
            <div
              key={`empty-${i}`}
              className="min-h-[115px] rounded-[var(--r-lg)] bg-[var(--p-surface)]/50 border border-dashed border-[var(--p-line)]"
            />
          ))}

          {data.dias.map((dia) => {
            const isSelected = selectedDay?.data === dia.data;
            const hasCritico = dia.turnos.some((t) => t.status_quorum === 'CRITICO');
            const hasAtencao = dia.turnos.some((t) => t.status_quorum === 'ATENCAO');

            let cardStyle = 'border-[var(--p-line)] bg-[var(--p-card)]';
            if (isSelected) {
              cardStyle =
                'ring-2 ring-[var(--p-accent)] border-[var(--p-accent)] bg-[var(--p-surface)]';
            } else if (hasCritico) {
              cardStyle = 'border-[var(--danger)]/50 bg-[var(--danger)]/5';
            } else if (hasAtencao) {
              cardStyle = 'border-[var(--warn)]/50 bg-[var(--warn)]/5';
            } else if (dia.is_domingo) {
              cardStyle = 'border-[var(--p-line)] bg-[var(--p-surface)]';
            }

            return (
              <div
                key={dia.data}
                onClick={() => setSelectedDay(dia)}
                className={`min-h-[115px] p-3 rounded-[var(--r-lg)] border transition-colors cursor-pointer flex flex-col justify-between hover:border-[var(--p-line-strong)] ${cardStyle}`}
              >
                <div className="flex items-center justify-between">
                  <span
                    className={`t-mono text-xs font-semibold ${
                      dia.is_domingo ? 'text-[var(--danger)]' : 'text-[var(--p-ink)]'
                    }`}
                  >
                    {dia.dia_mes}
                  </span>
                  {dia.is_domingo && (
                    <span className="t-micro px-1.5 py-0.5 rounded-[var(--r-btn)] bg-[var(--danger)]/10 text-[var(--danger)] border border-[var(--danger)]/25">
                      DOM · 386
                    </span>
                  )}
                </div>

                <div className="space-y-1.5 my-1.5">
                  {dia.turnos.map((t) => {
                    const statusColors = {
                      OK: 'bg-[var(--ok)]/10 text-[var(--ok)] border-[var(--ok)]/30',
                      ATENCAO: 'bg-[var(--warn)]/10 text-[var(--warn)] border-[var(--warn)]/30',
                      CRITICO: 'bg-[var(--danger)]/10 text-[var(--danger)] border-[var(--danger)]/40 font-semibold',
                    };

                    return (
                      <div
                        key={t.turno_id}
                        className={`px-2 py-0.5 rounded-[var(--r-sm)] text-[10px] t-mono flex items-center justify-between border ${statusColors[t.status_quorum]}`}
                        title={`${t.turno_nome} (${t.horario_inicio}-${t.horario_fim}): ${t.total_escalado}/${t.minimo_operacional} operadores`}
                      >
                        <span className="truncate max-w-[55px]">
                          {t.turno_nome.split(' ')[0]}
                        </span>
                        <span>
                          {t.total_escalado}/{t.minimo_operacional}
                        </span>
                      </div>
                    );
                  })}
                </div>

                <div className="flex items-center justify-between t-micro text-[var(--p-muted)]">
                  <span className="truncate">
                    {dia.turnos.reduce((acc, t) => acc + t.total_escalado, 0)} op
                  </span>
                  {hasCritico && (
                    <span className="text-[var(--danger)] font-semibold" title="Déficit Crítico de Quórum">
                      !
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </Card>

      {/* Inspetor do Dia Selecionado */}
      {selectedDay && (
        <Card className="bg-[var(--p-card)] rounded-[var(--r-xl)] border-[var(--p-accent)] p-6 sm:p-7 space-y-6">
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-4 border-b border-[var(--p-line)]">
            <div className="flex items-center gap-3">
              <span className="p-2.5 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)] text-[var(--p-accent)] shrink-0">
                <Users className="w-5 h-5" />
              </span>
              <div>
                <h3 className="t-h3 text-[var(--p-ink)]">
                  Detalhamento Operacional: {selectedDay.dia_mes} de{' '}
                  {new Date(selectedDay.data + 'T00:00:00').toLocaleDateString('pt-BR', {
                    month: 'long',
                    year: 'numeric',
                  })}
                </h3>
                <p className="text-xs text-[var(--p-muted)] mt-0.5">
                  {selectedDay.is_domingo
                    ? 'Domingo de escala especial (Proteção Art. 386 CLT e Lei 10.101/2000)'
                    : 'Dia útil regular de atendimento ao cliente / Call Center ISP'}
                </p>
              </div>
            </div>

            <Button type="button" variant="outline" size="sm" onClick={() => setSelectedDay(null)}>
              Fechar Detalhes
            </Button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {selectedDay.turnos.map((turno) => (
              <div
                key={turno.turno_id}
                className="bg-[var(--p-surface)] rounded-[var(--r-lg)] p-4 sm:p-5 border border-[var(--p-line)] flex flex-col justify-between space-y-4"
              >
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <h4 className="text-sm font-semibold text-[var(--p-ink)]">
                      {turno.turno_nome}
                    </h4>
                    <span className="t-micro text-[var(--p-muted)]">
                      {turno.horario_inicio} - {turno.horario_fim}
                    </span>
                  </div>

                  <div className="mb-3.5">
                    <StatusChip
                      variant={
                        turno.status_quorum === 'OK'
                          ? 'ok'
                          : turno.status_quorum === 'ATENCAO'
                          ? 'warn'
                          : 'danger'
                      }
                      label={`Quórum: ${turno.total_escalado} / ${turno.minimo_operacional} mín`}
                    />
                  </div>

                  <div className="space-y-2 mb-4">
                    <span className="t-label text-[var(--p-muted)] block">
                      Operadores Alocados ({turno.colaboradores.length}):
                    </span>
                    {turno.colaboradores.length === 0 ? (
                      <p className="text-xs text-[var(--danger)] italic">
                        Nenhum operador alocado. Turno desguarnecido!
                      </p>
                    ) : (
                      turno.colaboradores.map((colab) => (
                        <div
                          key={colab.colaborador_id}
                          className="flex items-center justify-between text-xs py-1.5 px-3 rounded-[var(--r-md)] bg-[var(--p-card)] border border-[var(--p-line)]"
                        >
                          <span className="font-medium text-[var(--p-ink)]">{colab.nome}</span>
                          <span className="t-micro text-[var(--p-accent)]">
                            {colab.origem_escala}
                          </span>
                        </div>
                      ))
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-2 pt-3 border-t border-[var(--p-line)]">
                  {isGestor && (
                    <Button
                      type="button"
                      variant="destructive"
                      size="sm"
                      className="flex-1"
                      onClick={() => onOpenEmergencia(selectedDay.data, turno.turno_id)}
                    >
                      Alocar Emergência
                    </Button>
                  )}
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    className="flex-1"
                    onClick={() => onOpenNovaSolicitacao(selectedDay.data, turno.turno_id)}
                  >
                    Solicitar Permuta
                  </Button>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
};
