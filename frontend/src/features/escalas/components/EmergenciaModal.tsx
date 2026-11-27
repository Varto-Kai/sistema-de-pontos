import React, { useState } from 'react';
import { AlertCircle, X, ShieldAlert, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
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

  const inputClass =
    'w-full px-3.5 py-2.5 text-xs rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)] text-[var(--p-ink)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]';

  return (
    <div
      className="fixed inset-0 z-50 bg-[var(--p-ink)]/60 backdrop-blur-xs flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
    >
      <div className="w-full max-w-lg bg-[var(--p-card)] rounded-[var(--r-xl)] shadow-[var(--shadow-float)] border border-[var(--danger)]/45 overflow-hidden text-[var(--p-ink)]">
        <div className="p-6 bg-[var(--danger)]/10 border-b border-[var(--danger)]/25 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="p-2.5 rounded-[var(--r-md)] bg-[var(--danger)] text-[var(--destructive-foreground)]">
              <ShieldAlert className="w-5 h-5" />
            </span>
            <div>
              <h3 className="t-h3 text-[var(--danger)]">
                Alocação de Plantão Emergencial
              </h3>
              <p className="text-xs text-[var(--p-muted)] mt-0.5">
                Recomposição de quórum mínimo operacional diante de incidentes de rede ISP.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Fechar"
            className="p-2 rounded-[var(--r-sm)] text-[var(--p-muted)] hover:text-[var(--p-ink)] hover:bg-[var(--danger)]/10 cursor-pointer"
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
                value={dataPlantao}
                onChange={(e) => setDataPlantao(e.target.value)}
                className={`${inputClass} t-mono`}
              />
            </div>

            <div>
              <label className="block t-label text-[var(--p-muted)] mb-1">
                Turno de Trabalho:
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
              Operador Acionado:
            </label>
            <select
              value={colaboradorId}
              onChange={(e) => setColaboradorId(Number(e.target.value))}
              className={`${inputClass} font-medium`}
            >
              {colaboradores.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.nome}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block t-label text-[var(--p-muted)] mb-1">
              Motivo do Acionamento Emergencial:
            </label>
            <textarea
              required
              rows={2}
              value={motivo}
              onChange={(e) => setMotivo(e.target.value)}
              placeholder="Ex: Rompimento de tronco de fibra óptica na Região Central / Falta não programada de operador..."
              className={inputClass}
            />
          </div>

          <div className="p-4 rounded-[var(--r-lg)] bg-[var(--p-surface)] border border-[var(--p-line)] space-y-1.5">
            <label className="block t-label text-[var(--p-accent)]">
              Folga Compensatória Programada (Súmula 146 TST):
            </label>
            <input
              type="date"
              value={dataFolgaCompensatoria}
              onChange={(e) => setDataFolgaCompensatoria(e.target.value)}
              className={`${inputClass} bg-[var(--p-card)] t-mono`}
            />
          </div>

          <div className="pt-3 border-t border-[var(--p-line)] flex items-center justify-end gap-2.5">
            <Button type="button" variant="outline" size="sm" onClick={onClose} disabled={loading}>
              Cancelar
            </Button>
            <Button type="submit" variant="destructive" size="sm" disabled={loading}>
              {loading && <RefreshCw className="w-3.5 h-3.5 mr-1.5 animate-spin" />}
              Alocar Plantão
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
};
