import React, { useState } from 'react';
import { X, PlusCircle, AlertTriangle } from 'lucide-react';
import { Button } from '@/components/ui/Button';

export interface AjusteFormModalProps {
  isOpen: boolean;
  onClose: () => void;
  colaboradores: Array<{ id: number; nome: string; matricula?: string }>;
  defaultColaboradorId?: number;
  defaultData?: string;
  onSubmit: (data: {
    colaborador_id: number;
    data_ajuste: string;
    hora_ajuste: string;
    tipo_ajuste: string;
    justificativa: string;
    motivo_legal: string;
  }) => Promise<void>;
  isLoading?: boolean;
}

export const AjusteFormModal: React.FC<AjusteFormModalProps> = ({
  isOpen,
  onClose,
  colaboradores,
  defaultColaboradorId,
  defaultData,
  onSubmit,
  isLoading = false,
}) => {
  const [colaboradorId, setColaboradorId] = useState<number>(
    defaultColaboradorId || (colaboradores[0]?.id ?? 1)
  );
  const [dataAjuste, setDataAjuste] = useState(defaultData || new Date().toISOString().slice(0, 10));
  const [horaAjuste, setHoraAjuste] = useState('08:00');
  const [tipoAjuste, setTipoAjuste] = useState('INCLUSAO_PONTO');
  const [justificativa, setJustificativa] = useState('');
  const [motivoLegal, setMotivoLegal] = useState('Artigo 473 CLT / Solicitação do Colaborador');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!justificativa.trim()) {
      setErrorMsg('A justificativa é obrigatória (mínimo 5 caracteres).');
      return;
    }
    setErrorMsg(null);
    try {
      await onSubmit({
        colaborador_id: colaboradorId,
        data_ajuste: dataAjuste,
        hora_ajuste: horaAjuste,
        tipo_ajuste: tipoAjuste,
        justificativa: justificativa.trim(),
        motivo_legal: motivoLegal,
      });
      onClose();
    } catch (err: any) {
      setErrorMsg(err.message || 'Erro ao submeter solicitação de ajuste.');
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm animate-in fade-in duration-200"
      onClick={onClose}
    >
      <div
        className="relative w-full max-w-lg bg-white dark:bg-slate-900 rounded-3xl shadow-2xl overflow-hidden border border-slate-200/80 dark:border-slate-800 transition-all select-text"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="px-6 py-5 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
          <div>
            <h3 className="font-display font-bold text-base text-slate-900 dark:text-white">
              Nova Solicitação de Ajuste / Atestado
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              Protocolo PTRP Portaria 671 &bull; Inclusão ou abono de batida
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-full hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4 text-xs">
          {errorMsg && (
            <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-rose-800 dark:text-rose-300 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}

          <div className="space-y-3">
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                Colaborador:
              </label>
              <select
                value={colaboradorId}
                onChange={(e) => setColaboradorId(Number(e.target.value))}
                className="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white focus:outline-none focus:border-[#FF4800]"
              >
                {colaboradores.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.nome} {c.matricula ? `(${c.matricula})` : ''}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                  Data:
                </label>
                <input
                  type="date"
                  value={dataAjuste}
                  onChange={(e) => setDataAjuste(e.target.value)}
                  required
                  className="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white font-mono focus:outline-none focus:border-[#FF4800]"
                />
              </div>
              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                  Horário Previsto:
                </label>
                <input
                  type="time"
                  value={horaAjuste}
                  onChange={(e) => setHoraAjuste(e.target.value)}
                  required
                  className="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white font-mono focus:outline-none focus:border-[#FF4800]"
                />
              </div>
            </div>

            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                Tipo de Ajuste:
              </label>
              <select
                value={tipoAjuste}
                onChange={(e) => setTipoAjuste(e.target.value)}
                className="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white focus:outline-none focus:border-[#FF4800]"
              >
                <option value="INCLUSAO_PONTO">Inclusão de Marcação Omitida</option>
                <option value="ATESTADO_MEDICO">Atestado Médico (Abono Legal)</option>
                <option value="ABONO">Abono de Faltas / DSR</option>
                <option value="DECLARACAO_HORAS">Declaração de Comparecimento / Horas</option>
              </select>
            </div>

            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                Justificativa Obrigatória:
              </label>
              <textarea
                rows={2}
                value={justificativa}
                onChange={(e) => setJustificativa(e.target.value)}
                placeholder="Ex: Esquecimento de registro na entrada, comparecimento a consulta..."
                required
                className="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-[#FF4800]"
              />
            </div>

            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                Motivo Legal / Referência:
              </label>
              <input
                type="text"
                value={motivoLegal}
                onChange={(e) => setMotivoLegal(e.target.value)}
                className="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white focus:outline-none focus:border-[#FF4800]"
              />
            </div>
          </div>

          <div className="pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-end gap-3">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={onClose}
              disabled={isLoading}
              className="cursor-pointer"
            >
              Cancelar
            </Button>
            <Button
              type="submit"
              variant="primary"
              size="sm"
              disabled={isLoading}
              className="bg-[#FF4800] hover:bg-[#E03E00] text-white border-0 cursor-pointer"
            >
              <PlusCircle className="w-4 h-4 mr-1 inline" />
              Submeter Solicitação
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
};
