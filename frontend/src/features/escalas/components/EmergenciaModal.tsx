import React, { useState } from 'react';
import { AlertCircle, X, ShieldAlert, RefreshCw } from 'lucide-react';
import { escalasApi } from '../api';
import type { TurnoTrabalho } from '../types';

interface EmergenciaModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
  initialData?: string;
  initialTurnoId?: number;
  turnos: TurnoTrabalho[];
  colaboradores: Array<{ id: number; nome: string }>;
}

export const EmergenciaModal: React.FC<EmergenciaModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
  initialData,
  initialTurnoId,
  turnos,
  colaboradores,
}) => {
  const [dataPlantao, setDataPlantao] = useState(initialData || '');
  const [turnoId, setTurnoId] = useState<number>(initialTurnoId || (turnos[0]?.id ?? 1));
  const [colaboradorId, setColaboradorId] = useState<number>(colaboradores[0]?.id ?? 1);
  const [motivo, setMotivo] = useState('');
  const [dataFolgaCompensatoria, setDataFolgaCompensatoria] = useState('');
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!motivo.trim()) {
      setErrorMessage('Por favor, informe a justificativa técnica emergencial.');
      return;
    }

    setLoading(true);
    setErrorMessage(null);

    try {
      await escalasApi.alocarEmergencia({
        colaborador_id: colaboradorId,
        data: dataPlantao,
        turno_id: turnoId,
        motivo: motivo.trim(),
        data_folga_compensatoria: dataFolgaCompensatoria || undefined,
      });
      onSuccess();
      onClose();
    } catch (err: any) {
      setErrorMessage(err.message || 'Erro ao alocar plantão emergencial.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="card-taste w-full max-w-lg bg-white dark:bg-[#0D1524] rounded-3xl shadow-2xl border border-rose-500/40 dark:border-rose-500/40 overflow-hidden animate-in fade-in zoom-in-95">
        
        {/* Header de Alerta */}
        <div className="p-6 bg-rose-500/10 border-b border-rose-500/20 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="p-2.5 rounded-2xl bg-rose-500 text-white shadow-xs">
              <ShieldAlert className="w-5 h-5" />
            </span>
            <div>
              <h3 className="text-base font-display font-extrabold text-rose-600 dark:text-rose-400">
                Alocação de Plantão Emergencial
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400 font-sans mt-0.5">
                Recomposição de quórum mínimo operacional diante de incidentes de rede ISP.
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="btn-pressable p-2 rounded-xl text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-rose-500/10"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Formulário */}
        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {errorMessage && (
            <div className="p-3.5 rounded-2xl bg-rose-500/10 text-rose-600 dark:text-rose-400 text-xs border border-rose-500/30 flex items-center gap-2 font-medium">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{errorMessage}</span>
            </div>
          )}

          <div className="grid grid-cols-2 gap-3.5">
            <div>
              <label className="block text-xs font-mono uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1">
                Data do Plantão:
              </label>
              <input
                type="date"
                required
                value={dataPlantao}
                onChange={(e) => setDataPlantao(e.target.value)}
                className="w-full px-3.5 py-2.5 text-xs font-mono rounded-xl bg-white dark:bg-[#0A101D] border border-slate-300 dark:border-[#1E2D44] text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-rose-500/30"
              />
            </div>

            <div>
              <label className="block text-xs font-mono uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1">
                Turno de Trabalho:
              </label>
              <select
                value={turnoId}
                onChange={(e) => setTurnoId(Number(e.target.value))}
                className="w-full px-3.5 py-2.5 text-xs rounded-xl bg-white dark:bg-[#0A101D] border border-slate-300 dark:border-[#1E2D44] text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-rose-500/30"
              >
                {turnos.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.nome} ({t.horario_inicio}-{t.horario_fim})
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-mono uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1">
              Operador Acionado:
            </label>
            <select
              value={colaboradorId}
              onChange={(e) => setColaboradorId(Number(e.target.value))}
              className="w-full px-3.5 py-2.5 text-xs rounded-xl bg-white dark:bg-[#0A101D] border border-slate-300 dark:border-[#1E2D44] text-slate-800 dark:text-slate-100 font-semibold focus:ring-2 focus:ring-rose-500/30"
            >
              {colaboradores.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.nome}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-mono uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1">
              Motivo do Acionamento Emergencial:
            </label>
            <textarea
              required
              rows={2}
              value={motivo}
              onChange={(e) => setMotivo(e.target.value)}
              placeholder="Ex: Rompimento de tronco de fibra óptica na Região Central / Falta não programada de operador..."
              className="w-full px-3.5 py-2.5 text-xs rounded-xl bg-white dark:bg-[#0A101D] border border-slate-300 dark:border-[#1E2D44] text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-rose-500/30 font-sans"
            />
          </div>

          <div className="p-4 rounded-2xl bg-sky-500/5 dark:bg-sky-500/10 border border-sky-500/20 space-y-1.5">
            <label className="block text-xs font-bold font-mono text-sky-600 dark:text-sky-400 uppercase tracking-wider">
              Folga Compensatória Programada (Súmula 146 TST):
            </label>
            <input
              type="date"
              value={dataFolgaCompensatoria}
              onChange={(e) => setDataFolgaCompensatoria(e.target.value)}
              className="w-full px-3.5 py-2 text-xs font-mono rounded-xl bg-white dark:bg-[#0D1524] border border-slate-300 dark:border-[#1E2D44] text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-sky-500/30"
            />
          </div>

          <div className="pt-3 border-t border-slate-100 dark:border-[#1E2D44] flex items-center justify-end gap-2.5">
            <button
              type="button"
              onClick={onClose}
              disabled={loading}
              className="btn-pressable px-4 py-2.5 text-xs font-semibold rounded-xl border border-slate-300 dark:border-[#1E2D44] text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={loading}
              className="btn-pressable px-5 py-2.5 text-xs font-bold rounded-xl bg-rose-600 hover:bg-rose-500 text-white shadow-xs shadow-rose-600/20 flex items-center gap-2"
            >
              {loading && <RefreshCw className="w-3.5 h-3.5 animate-spin" />}
              Alocar Plantão
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
