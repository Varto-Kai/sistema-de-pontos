import React, { useState } from 'react';
import { X, Calendar, Clock, UserCheck, Layers, AlertCircle, Sparkles } from 'lucide-react';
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

    // Calcula todas as datas do intervalo
    const datas: string[] = [];
    const curr = new Date(dataInicio + 'T00:00:00');
    const end = new Date(dataFim + 'T00:00:00');

    while (curr <= end) {
      const dayOfWeek = curr.getDay(); // 0 = Domingo, 6 = Sábado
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

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white dark:bg-[#0D1524] rounded-3xl border border-slate-200/90 dark:border-[#1E2D44] shadow-2xl w-full max-w-lg overflow-hidden animate-in fade-in-50 zoom-in-95 duration-200">
        {/* Header do Modal */}
        <div className="flex items-center justify-between p-6 border-b border-slate-100 dark:border-[#1E2D44]">
          <div className="flex items-center gap-3">
            <span className="p-2 rounded-xl bg-sky-500/10 text-sky-600 dark:text-sky-400">
              <Calendar className="w-5 h-5" />
            </span>
            <div>
              <h2 className="text-lg font-display font-bold text-slate-900 dark:text-white">
                Elaborar Escala do Time
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Atribua turnos de trabalho e folgas aos membros da sua equipe.
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-xl text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Formulário */}
        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {errorMsg && (
            <div className="p-3.5 rounded-2xl bg-rose-500/10 border border-rose-500/30 text-rose-600 dark:text-rose-400 text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}

          {/* Seleção do Colaborador */}
          <div className="space-y-1.5">
            <label className="text-xs font-bold text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
              <UserCheck className="w-3.5 h-3.5 text-sky-500" />
              Colaborador da Equipe
            </label>
            <select
              value={colaboradorId}
              onChange={(e) => setColaboradorId(Number(e.target.value))}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#131E33] text-sm text-slate-900 dark:text-white focus:outline-hidden focus:ring-2 focus:ring-sky-500 cursor-pointer"
            >
              {colaboradores.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.nome}
                </option>
              ))}
            </select>
          </div>

          {/* Seleção do Turno & Informações de Quórum */}
          <div className="space-y-1.5">
            <label className="text-xs font-bold text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
              <Layers className="w-3.5 h-3.5 text-sky-500" />
              Turno Designado
            </label>
            <select
              value={turnoId}
              onChange={(e) => setTurnoId(Number(e.target.value))}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#131E33] text-sm text-slate-900 dark:text-white focus:outline-hidden focus:ring-2 focus:ring-sky-500 cursor-pointer"
            >
              {turnos.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.nome} ({t.horario_inicio} às {t.horario_fim} • Quórum Mín: {t.quorum_minimo})
                </option>
              ))}
            </select>
            {turnoSelecionado && (
              <div className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-900/50 border border-slate-200/70 dark:border-slate-800 text-[11px] font-mono text-slate-500 flex justify-between">
                <span>Horário: <strong>{turnoSelecionado.horario_inicio} - {turnoSelecionado.horario_fim}</strong></span>
                <span>Quórum Mínimo: <strong className="text-sky-600 dark:text-sky-400">{turnoSelecionado.quorum_minimo} operadores</strong></span>
              </div>
            )}
          </div>

          {/* Intervalo de Datas */}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="text-xs font-bold text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-sky-500" />
                Data Inicial
              </label>
              <input
                type="date"
                required
                value={dataInicio}
                onChange={(e) => setDataInicio(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#131E33] text-sm font-mono text-slate-900 dark:text-white focus:outline-hidden focus:ring-2 focus:ring-sky-500 cursor-pointer"
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-bold text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-sky-500" />
                Data Final
              </label>
              <input
                type="date"
                required
                value={dataFim}
                onChange={(e) => setDataFim(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#131E33] text-sm font-mono text-slate-900 dark:text-white focus:outline-hidden focus:ring-2 focus:ring-sky-500 cursor-pointer"
              />
            </div>
          </div>

          {/* Tipo de Alocação e Regra */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-slate-700 dark:text-slate-300">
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
                  className={`p-2.5 rounded-xl text-xs font-bold border transition-all cursor-pointer ${
                    tipoDia === opt.id
                      ? 'bg-sky-50 dark:bg-sky-950/40 border-sky-500 text-sky-600 dark:text-sky-400'
                      : 'border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-400'
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          {tipoDia === 'TRABALHO' && (
            <label className="flex items-center gap-2 pt-1 text-xs text-slate-600 dark:text-slate-400 cursor-pointer">
              <input
                type="checkbox"
                checked={ignorarFinaisDeSemana}
                onChange={(e) => setIgnorarFinaisDeSemana(e.target.checked)}
                className="rounded border-slate-300 text-sky-600 focus:ring-sky-500"
              />
              <span>Manter Sábados e Domingos como folga (escala padrão 5x2)</span>
            </label>
          )}

          {/* Rodapé com Ações */}
          <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-100 dark:border-[#1E2D44]">
            <button
              type="button"
              onClick={onClose}
              disabled={loading}
              className="px-4 py-2.5 text-xs font-bold rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors cursor-pointer"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={loading}
              className="btn-pressable px-5 py-2.5 text-xs font-bold rounded-xl bg-sky-600 hover:bg-sky-500 text-white shadow-xs shadow-sky-600/20 flex items-center gap-2 transition-all cursor-pointer disabled:opacity-50"
            >
              <Sparkles className="w-4 h-4" />
              {loading ? 'Processando...' : 'Atribuir Escala da Equipe'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
