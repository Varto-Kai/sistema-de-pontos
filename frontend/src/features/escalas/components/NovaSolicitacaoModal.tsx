import React, { useState } from 'react';
import { Calendar, Clock, X, AlertCircle, RefreshCw, Send } from 'lucide-react';
import { escalasApi } from '../api';
import type { TurnoTrabalho } from '../types';

interface NovaSolicitacaoModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
  colaboradorId: number;
  initialData?: string;
  initialTurnoId?: number;
  turnos: TurnoTrabalho[];
}

export const NovaSolicitacaoModal: React.FC<NovaSolicitacaoModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
  colaboradorId,
  initialData,
  initialTurnoId,
  turnos,
}) => {
  const [dataOriginal, setDataOriginal] = useState(initialData || '');
  const [turnoId, setTurnoId] = useState<number>(initialTurnoId || (turnos[0]?.id ?? 1));
  const [tipoSolicitacao, setTipoSolicitacao] = useState<'PERMUTA' | 'FOLGA' | 'DISPENSA'>('PERMUTA');
  const [motivo, setMotivo] = useState('');
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  if (!isOpen) return null;

  // Cálculo da antecedência
  const calcularAntecedenciaHoras = (): number => {
    if (!dataOriginal) return 48;
    const dataAlvo = new Date(dataOriginal + 'T08:00:00');
    const agora = new Date();
    const diffMs = dataAlvo.getTime() - agora.getTime();
    return Math.max(0, Math.round(diffMs / (1000 * 60 * 60)));
  };

  const antecedenciaHoras = calcularAntecedenciaHoras();
  const avisoAntecedencia = antecedenciaHoras < 48;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!dataOriginal) {
      setErrorMessage('Por favor, selecione a data do plantão.');
      return;
    }

    setLoading(true);
    setErrorMessage(null);

    try {
      await escalasApi.submeterSolicitacao({
        colaborador_id: colaboradorId,
        data_original: dataOriginal,
        turno_id: turnoId,
        tipo_solicitacao: tipoSolicitacao,
        motivo: motivo.trim() || undefined,
        antecedencia_horas: antecedenciaHoras,
      });
      onSuccess();
      onClose();
    } catch (err: any) {
      setErrorMessage(err.message || 'Erro ao submeter solicitação.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="w-full max-w-lg bg-white dark:bg-[#0D1524] rounded-3xl shadow-2xl border border-sky-500/30 overflow-hidden animate-in fade-in zoom-in-95">
        
        {/* Header */}
        <div className="p-5 bg-sky-500/10 border-b border-sky-500/20 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="p-2 rounded-xl bg-sky-600 text-white shadow-xs">
              <Calendar className="w-5 h-5" />
            </span>
            <div>
              <h3 className="text-sm font-display font-bold text-slate-800 dark:text-slate-100">
                Nova Solicitação de Permuta ou Folga
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400 font-sans">
                Submete o pedido para validação e ranking de substituição pelo supervisor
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
                value={dataOriginal}
                onChange={(e) => setDataOriginal(e.target.value)}
                className="w-full px-3 py-2 text-xs font-mono rounded-xl bg-slate-50 dark:bg-[#131E33] border border-slate-300 dark:border-slate-700 text-slate-800 dark:text-slate-100"
              />
            </div>

            <div>
              <label className="block text-xs text-slate-500 dark:text-slate-400 mb-1">
                Turno Escalado:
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
              Tipo de Solicitação:
            </label>
            <div className="grid grid-cols-3 gap-2">
              {(['PERMUTA', 'FOLGA', 'DISPENSA'] as const).map((tipo) => (
                <button
                  key={tipo}
                  type="button"
                  onClick={() => setTipoSolicitacao(tipo)}
                  className={`py-2 px-3 text-xs font-semibold rounded-xl border transition-all ${
                    tipoSolicitacao === tipo
                      ? 'bg-sky-600 text-white border-sky-600 shadow-xs'
                      : 'bg-slate-50 dark:bg-[#131E33] border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
                  }`}
                >
                  {tipo}
                </button>
              ))}
            </div>
          </div>

          {/* Aviso de Antecedência */}
          <div
            className={`p-3 rounded-xl border text-xs flex items-center justify-between ${
              avisoAntecedencia
                ? 'bg-amber-500/10 border-amber-500/20 text-amber-700 dark:text-amber-400'
                : 'bg-emerald-500/10 border-emerald-500/20 text-emerald-700 dark:text-emerald-400'
            }`}
          >
            <span className="flex items-center gap-1.5 font-medium">
              <Clock className="w-3.5 h-3.5" />
              Antecedência calculada: {antecedenciaHoras} horas
            </span>
            <span className="font-mono text-[11px]">
              {avisoAntecedencia ? 'Abaixo do recomendado (48h)' : 'Dentro do prazo'}
            </span>
          </div>

          <div>
            <label className="block text-xs text-slate-500 dark:text-slate-400 mb-1">
              Justificativa / Motivo:
            </label>
            <textarea
              rows={2}
              value={motivo}
              onChange={(e) => setMotivo(e.target.value)}
              placeholder="Ex: Consulta médica agendada / Compromisso pessoal inadiável..."
              className="w-full px-3 py-2 text-xs rounded-xl bg-slate-50 dark:bg-[#131E33] border border-slate-300 dark:border-slate-700 text-slate-800 dark:text-slate-100"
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
              className="px-5 py-2 text-xs font-bold rounded-xl bg-sky-600 hover:bg-sky-500 text-white shadow-md flex items-center gap-2"
            >
              {loading ? (
                <RefreshCw className="w-3.5 h-3.5 animate-spin" />
              ) : (
                <Send className="w-3.5 h-3.5" />
              )}
              Submeter Solicitação
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
