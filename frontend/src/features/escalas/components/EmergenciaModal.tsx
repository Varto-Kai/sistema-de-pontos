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
    <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="w-full max-w-lg bg-white dark:bg-[#0D1524] rounded-3xl shadow-2xl border border-rose-500/30 overflow-hidden animate-in fade-in zoom-in-95">
        
        {/* Header de Alerta */}
        <div className="p-5 bg-rose-500/10 border-b border-rose-500/20 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="p-2 rounded-xl bg-rose-500 text-white shadow-xs">
              <ShieldAlert className="w-5 h-5" />
            </span>
            <div>
              <h3 className="text-sm font-display font-bold text-rose-600 dark:text-rose-400">
                Alocação de Plantão Emergencial (Incidente de Rede / Quórum)
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400 font-sans">
                Garante recomposição imediata do quórum mínimo operacional do ISP
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Formulário */}
        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {errorMessage && (
            <div className="p-3 rounded-xl bg-rose-500/10 text-rose-600 dark:text-rose-400 text-xs border border-rose-500/20 flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{errorMessage}</span>
            </div>
          )}

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-slate-500 dark:text-slate-400 mb-1">
                Data do Plantão:
              </label>
              <input
                type="date"
                required
                value={dataPlantao}
                onChange={(e) => setDataPlantao(e.target.value)}
                className="w-full px-3 py-2 text-xs font-mono rounded-xl bg-slate-50 dark:bg-[#131E33] border border-slate-300 dark:border-slate-700 text-slate-800 dark:text-slate-100"
              />
            </div>

            <div>
              <label className="block text-xs text-slate-500 dark:text-slate-400 mb-1">
                Turno de Trabalho:
              </label>
              <select
                value={turnoId}
                onChange={(e) => setTurnoId(Number(e.target.value))}
                className="w-full px-3 py-2 text-xs rounded-xl bg-slate-50 dark:bg-[#131E33] border border-slate-300 dark:border-slate-700 text-slate-800 dark:text-slate-100"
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
            <label className="block text-xs text-slate-500 dark:text-slate-400 mb-1">
              Operador Acionado:
            </label>
            <select
              value={colaboradorId}
              onChange={(e) => setColaboradorId(Number(e.target.value))}
              className="w-full px-3 py-2 text-xs rounded-xl bg-slate-50 dark:bg-[#131E33] border border-slate-300 dark:border-slate-700 text-slate-800 dark:text-slate-100 font-medium"
            >
              {colaboradores.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.nome}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs text-slate-500 dark:text-slate-400 mb-1">
              Motivo do Acionamento Emergencial:
            </label>
            <textarea
              required
              rows={2}
              value={motivo}
              onChange={(e) => setMotivo(e.target.value)}
              placeholder="Ex: Rompimento de tronco de fibra óptica na Região Central / Falta não programada de operador..."
              className="w-full px-3 py-2 text-xs rounded-xl bg-slate-50 dark:bg-[#131E33] border border-slate-300 dark:border-slate-700 text-slate-800 dark:text-slate-100"
            />
          </div>

          <div className="p-3.5 rounded-2xl bg-sky-500/5 dark:bg-sky-500/10 border border-sky-500/20">
            <label className="block text-xs font-semibold text-sky-600 dark:text-sky-400 mb-1">
              Folga Compensatória Programada (Súmula 146 TST):
            </label>
            <input
              type="date"
              value={dataFolgaCompensatoria}
              onChange={(e) => setDataFolgaCompensatoria(e.target.value)}
              className="w-full px-3 py-2 text-xs font-mono rounded-xl bg-white dark:bg-[#0D1524] border border-slate-300 dark:border-slate-700 text-slate-800 dark:text-slate-100"
            />
          </div>

          <div className="pt-3 border-t border-slate-200 dark:border-slate-800 flex items-center justify-end gap-2">
            <button
              type="button"
              onClick={onClose}
              disabled={loading}
              className="px-4 py-2 text-xs font-medium rounded-xl border border-slate-300 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-5 py-2 text-xs font-bold rounded-xl bg-rose-600 hover:bg-rose-700 text-white shadow-md flex items-center gap-2"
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
