import React, { useState } from 'react';
import { Calendar, Clock, X, AlertCircle, RefreshCw, Send } from 'lucide-react';
import { Button } from '@/components/ui/button';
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

  const inputClass =
    'w-full px-3.5 py-2.5 text-xs rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)] text-[var(--p-ink)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]';

  return (
    <div
      className="fixed inset-0 z-50 bg-[var(--p-ink)]/60 backdrop-blur-xs flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
    >
      <div className="w-full max-w-lg bg-[var(--p-card)] rounded-[var(--r-xl)] shadow-[var(--shadow-float)] border border-[var(--p-line)] overflow-hidden text-[var(--p-ink)]">
        <div className="p-6 bg-[var(--p-surface)] border-b border-[var(--p-line)] flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="p-2.5 rounded-[var(--r-md)] bg-[var(--p-card)] border border-[var(--p-line)] text-[var(--p-accent)]">
              <Calendar className="w-5 h-5" />
            </span>
            <div>
              <h3 className="t-h3 text-[var(--p-ink)]">
                Nova Solicitação de Permuta ou Folga
              </h3>
              <p className="text-xs text-[var(--p-muted)] mt-0.5">
                Submete o pedido para validação e ranking de substituição pelo supervisor.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Fechar"
            className="p-2 rounded-[var(--r-sm)] text-[var(--p-muted)] hover:text-[var(--p-ink)] hover:bg-[var(--p-card)] cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {errorMessage && (
            <div className="p-3.5 rounded-[var(--r-md)] bg-[var(--danger)]/10 text-[var(--danger)] text-xs border border-[var(--danger)]/35 flex items-center gap-2 font-medium">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{errorMessage}</span>
            </div>
          )}

          <div className="grid grid-cols-2 gap-3.5">
            <div>
              <label className="block t-label text-[var(--p-muted)] mb-1">
                Data do Plantão:
              </label>
              <input
                type="date"
                required
                value={dataOriginal}
                onChange={(e) => setDataOriginal(e.target.value)}
                className={`${inputClass} t-mono`}
              />
            </div>

            <div>
              <label className="block t-label text-[var(--p-muted)] mb-1">
                Turno Escalado:
              </label>
              <select
                value={turnoId}
                onChange={(e) => setTurnoId(Number(e.target.value))}
                className={inputClass}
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
            <label className="block t-label text-[var(--p-muted)] mb-1">
              Tipo de Solicitação:
            </label>
            <div className="grid grid-cols-3 gap-2.5">
              {(['PERMUTA', 'FOLGA', 'DISPENSA'] as const).map((tipo) => (
                <button
                  key={tipo}
                  type="button"
                  onClick={() => setTipoSolicitacao(tipo)}
                  className={`py-2.5 px-3 text-xs t-mono font-medium rounded-[var(--r-md)] border transition-colors cursor-pointer ${
                    tipoSolicitacao === tipo
                      ? 'bg-[var(--p-action)] text-[var(--p-action-ink)] border-[var(--p-action)]'
                      : 'bg-[var(--p-surface)] border-[var(--p-line)] text-[var(--p-ink)] hover:bg-[var(--p-bg)]'
                  }`}
                >
                  {tipo}
                </button>
              ))}
            </div>
          </div>

          <div
            className={`p-3.5 rounded-[var(--r-lg)] border text-xs flex items-center justify-between t-mono ${
              avisoAntecedencia
                ? 'bg-[var(--warn)]/10 border-[var(--warn)]/35 text-[var(--warn)]'
                : 'bg-[var(--ok)]/10 border-[var(--ok)]/35 text-[var(--ok)]'
            }`}
          >
            <span className="flex items-center gap-2 font-medium">
              <Clock className="w-3.5 h-3.5 shrink-0" />
              Antecedência: <strong>{antecedenciaHoras}h</strong>
            </span>
            <span className="text-[11px] font-semibold">
              {avisoAntecedencia ? 'Abaixo de 48h (Atenção)' : 'Dentro do prazo CLT'}
            </span>
          </div>

          <div>
            <label className="block t-label text-[var(--p-muted)] mb-1">
              Justificativa / Motivo:
            </label>
            <textarea
              rows={2}
              value={motivo}
              onChange={(e) => setMotivo(e.target.value)}
              placeholder="Ex: Consulta médica agendada / Compromisso pessoal inadiável..."
              className={inputClass}
            />
          </div>

          <div className="pt-3 border-t border-[var(--p-line)] flex items-center justify-end gap-2.5">
            <Button type="button" variant="outline" size="sm" onClick={onClose} disabled={loading}>
              Cancelar
            </Button>
            <Button type="submit" size="sm" disabled={loading}>
              {loading ? (
                <RefreshCw className="w-3.5 h-3.5 mr-1.5 animate-spin" />
              ) : (
                <Send className="w-3.5 h-3.5 mr-1.5" />
              )}
              Submeter Solicitação
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
};
