import React, { useState } from 'react';
import { X, Calendar, Clock, UserCheck, Layers, AlertCircle, Sparkles } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { escalasApi } from '../api';
import type { TurnoTrabalho } from '../types';

interface ElaborarEscalaModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
  turnos: TurnoTrabalho[];
  colaboradores: Array<{ id: number; nome: string }>;
}

export const ElaborarEscalaModal: React.FC<ElaborarEscalaModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
  turnos,
  colaboradores,
}) => {
  const hojeStr = new Date().toISOString().split('T')[0];
  const [colaboradorId, setColaboradorId] = useState<number>(() => colaboradores[0]?.id || 1);
  const [turnoId, setTurnoId] = useState<number>(() => turnos[0]?.id || 1);
  const [dataInicio, setDataInicio] = useState(hojeStr);
  const [dataFim, setDataFim] = useState(() => {
    const d = new Date();
    d.setDate(d.getDate() + 6);
    return d.toISOString().split('T')[0];
  });
  const [tipoDia, setTipoDia] = useState<'TRABALHO' | 'FOLGA_COMPENSATORIA' | 'DSR'>('TRABALHO');
  const [ignorarFinaisDeSemana, setIgnorarFinaisDeSemana] = useState(true);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!dataInicio || !dataFim) {
      setErrorMsg('Informe as datas de início e término.');
      return;
    }
    if (new Date(dataInicio) > new Date(dataFim)) {
      setErrorMsg('A data inicial não pode ser superior à data final.');
      return;
    }

    const datas: string[] = [];
    const curr = new Date(dataInicio + 'T00:00:00');
    const end = new Date(dataFim + 'T00:00:00');

    while (curr <= end) {
      const dayOfWeek = curr.getDay();
      if (ignorarFinaisDeSemana && (dayOfWeek === 0 || dayOfWeek === 6) && tipoDia === 'TRABALHO') {
        // Pula fins de semana para trabalho regular caso marcado
      } else {
        datas.push(curr.toISOString().split('T')[0]);
      }
      curr.setDate(curr.getDate() + 1);
    }

    if (datas.length === 0) {
      setErrorMsg('Nenhuma data válida encontrada no período selecionado.');
      return;
    }

    setLoading(true);
    setErrorMsg(null);

    try {
      await escalasApi.planejarEscala({
        colaborador_id: Number(colaboradorId),
        turno_id: Number(turnoId),
        datas,
        tipo_dia: tipoDia,
      });

      onSuccess();
    } catch (err: any) {
      setErrorMsg(err.message || 'Erro ao elaborar escala da equipe.');
    } finally {
      setLoading(false);
    }
  };

  const turnoSelecionado = turnos.find((t) => t.id === Number(turnoId)) || turnos[0];

  const inputClass =
    'w-full px-3.5 py-2.5 rounded-[var(--r-md)] border border-[var(--p-line)] bg-[var(--p-surface)] text-sm text-[var(--p-ink)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)] cursor-pointer';

  return (
    <div
      className="fixed inset-0 z-50 bg-[var(--p-ink)]/60 backdrop-blur-xs flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
    >
      <div className="bg-[var(--p-card)] rounded-[var(--r-xl)] border border-[var(--p-line)] shadow-[var(--shadow-float)] w-full max-w-lg overflow-hidden text-[var(--p-ink)]">
        <div className="flex items-center justify-between p-6 border-b border-[var(--p-line)] bg-[var(--p-surface)]">
          <div className="flex items-center gap-3">
            <span className="p-2 rounded-[var(--r-md)] bg-[var(--p-card)] border border-[var(--p-line)] text-[var(--p-accent)]">
              <Calendar className="w-5 h-5" />
            </span>
            <div>
              <h2 className="t-h3 text-[var(--p-ink)]">
                Elaborar Escala do Time
              </h2>
              <p className="text-xs text-[var(--p-muted)]">
                Atribua turnos de trabalho e folgas aos membros da sua equipe.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Fechar"
            className="p-2 rounded-[var(--r-sm)] text-[var(--p-muted)] hover:text-[var(--p-ink)] hover:bg-[var(--p-card)] transition-colors cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {errorMsg && (
            <div className="p-3.5 rounded-[var(--r-md)] bg-[var(--danger)]/10 border border-[var(--danger)]/35 text-[var(--danger)] text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}

          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-[var(--p-ink)] flex items-center gap-1.5">
              <UserCheck className="w-3.5 h-3.5 text-[var(--p-accent)]" />
              Colaborador da Equipe
            </label>
            <select
              value={colaboradorId}
              onChange={(e) => setColaboradorId(Number(e.target.value))}
              className={inputClass}
            >
              {colaboradores.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.nome}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-[var(--p-ink)] flex items-center gap-1.5">
              <Layers className="w-3.5 h-3.5 text-[var(--p-accent)]" />
              Turno Designado
            </label>
            <select
              value={turnoId}
              onChange={(e) => setTurnoId(Number(e.target.value))}
              className={inputClass}
            >
              {turnos.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.nome} ({t.horario_inicio} às {t.horario_fim} • Quórum Mín: {t.quorum_minimo})
                </option>
              ))}
            </select>
            {turnoSelecionado && (
              <div className="p-2.5 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)] t-micro text-[var(--p-muted)] flex justify-between">
                <span>
                  Horário:{' '}
                  <strong className="text-[var(--p-ink)]">
                    {turnoSelecionado.horario_inicio} - {turnoSelecionado.horario_fim}
                  </strong>
                </span>
                <span>
                  Quórum Mínimo:{' '}
                  <strong className="text-[var(--p-accent)]">
                    {turnoSelecionado.quorum_minimo} operadores
                  </strong>
                </span>
              </div>
            )}
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-[var(--p-ink)] flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-[var(--p-accent)]" />
                Data Inicial
              </label>
              <input
                type="date"
                required
                value={dataInicio}
                onChange={(e) => setDataInicio(e.target.value)}
                className={`${inputClass} t-mono`}
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-[var(--p-ink)] flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-[var(--p-accent)]" />
                Data Final
              </label>
              <input
                type="date"
                required
                value={dataFim}
                onChange={(e) => setDataFim(e.target.value)}
                className={`${inputClass} t-mono`}
              />
            </div>
          </div>

          <div className="space-y-2">
            <label className="text-xs font-semibold text-[var(--p-ink)]">
              Tipo do Período
            </label>
            <div className="grid grid-cols-3 gap-2">
              {[
                { id: 'TRABALHO', label: 'Trabalho Regular' },
                { id: 'FOLGA_COMPENSATORIA', label: 'Folga Compensatória' },
                { id: 'DSR', label: 'DSR / Repouso' },
              ].map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => setTipoDia(opt.id as any)}
                  className={`p-2.5 rounded-[var(--r-md)] text-xs font-medium border transition-colors cursor-pointer ${
                    tipoDia === opt.id
                      ? 'bg-[var(--p-action)] text-[var(--p-action-ink)] border-[var(--p-action)]'
                      : 'bg-[var(--p-surface)] border-[var(--p-line)] text-[var(--p-muted)] hover:text-[var(--p-ink)]'
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          {tipoDia === 'TRABALHO' && (
            <label className="flex items-center gap-2 pt-1 text-xs text-[var(--p-muted)] cursor-pointer">
              <input
                type="checkbox"
                checked={ignorarFinaisDeSemana}
                onChange={(e) => setIgnorarFinaisDeSemana(e.target.checked)}
                className="rounded border-[var(--p-line-strong)] accent-[var(--p-accent)]"
              />
              <span>Manter Sábados e Domingos como folga (escala padrão 5x2)</span>
            </label>
          )}

          <div className="flex items-center justify-end gap-3 pt-4 border-t border-[var(--p-line)]">
            <Button type="button" variant="outline" size="sm" onClick={onClose} disabled={loading}>
              Cancelar
            </Button>
            <Button type="submit" size="sm" disabled={loading}>
              <Sparkles className="w-4 h-4 mr-1.5" />
              {loading ? 'Processando...' : 'Atribuir Escala da Equipe'}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
};
