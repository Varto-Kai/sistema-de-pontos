import React, { useState } from 'react';
import { X, CheckCircle, XCircle, AlertTriangle, ShieldAlert } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { AjusteItem } from '../types';

export interface AdjustmentApprovalModalProps {
  isOpen: boolean;
  onClose: () => void;
  ajuste: AjusteItem | null;
  currentUserId?: number | null;
  onDecidir: (id: number, acao: 'APROVADO' | 'REJEITADO', justificativa: string, motivo?: string) => Promise<void>;
  isLoading?: boolean;
}

export const AdjustmentApprovalModal: React.FC<AdjustmentApprovalModalProps> = ({
  isOpen,
  onClose,
  ajuste,
  currentUserId,
  onDecidir,
  isLoading = false,
}) => {
  const [justificativa, setJustificativa] = useState('');
  const [motivo, setMotivo] = useState('');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  if (!isOpen || !ajuste) return null;

  // Governança EC-002: Não auto-aprovação
  const isOwnAdjustment = currentUserId && ajuste.colaborador_id === currentUserId;

  const handleAction = async (acao: 'APROVADO' | 'REJEITADO') => {
    if (isOwnAdjustment) {
      setErrorMsg('Violação de Governança (EC-002): Você não pode aprovar ou rejeitar seu próprio ajuste.');
      return;
    }
    setErrorMsg(null);
    try {
      await onDecidir(ajuste.id, acao, justificativa || (acao === 'APROVADO' ? 'Aprovado pelo gestor.' : 'Recusado.'), motivo);
      onClose();
    } catch (err: any) {
      setErrorMsg(err.message || 'Erro ao processar deliberação.');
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
        {/* Cabeçalho */}
        <div className="px-6 py-5 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
          <div>
            <h3 className="font-display font-bold text-base text-slate-900 dark:text-white">
              Deliberação de Solicitação de Ajuste
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              Protocolo PTRP Portaria 671 &bull; Solicitação #{ajuste.id}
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

        {/* Corpo com Informações do Ajuste */}
        <div className="p-6 space-y-4 max-h-[75vh] overflow-y-auto text-xs">
          {errorMsg && (
            <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-rose-800 dark:text-rose-300 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}

          {isOwnAdjustment && (
            <div className="p-3.5 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-300 dark:border-amber-800 text-amber-900 dark:text-amber-200 flex items-center gap-2.5">
              <ShieldAlert className="w-5 h-5 text-amber-600 shrink-0" />
              <span>
                <strong>Alerta de Governança EC-002:</strong> Esta solicitação pertence ao seu próprio cadastro. Gestores não podem deliberar sobre os próprios apontamentos de ponto.
              </span>
            </div>
          )}

          {/* Dados do Pedido */}
          <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200/60 dark:border-slate-800 space-y-2.5">
            <div className="grid grid-cols-2 gap-2">
              <div>
                <span className="text-slate-400 block text-[11px]">Colaborador:</span>
                <span className="font-semibold text-slate-900 dark:text-white">
                  {ajuste.colaborador_nome || `Colaborador #${ajuste.colaborador_id}`}
                </span>
              </div>
              <div>
                <span className="text-slate-400 block text-[11px]">Data da Ocorrência:</span>
                <span className="font-mono font-medium text-slate-800 dark:text-slate-200">
                  {ajuste.data_ajuste} {ajuste.horario_ajuste ? `às ${ajuste.horario_ajuste}` : ''}
                </span>
              </div>
              <div>
                <span className="text-slate-400 block text-[11px]">Tipo de Ajuste:</span>
                <span className="font-mono font-semibold text-[#FF4800]">
                  {ajuste.tipo_ajuste}
                </span>
              </div>
              <div>
                <span className="text-slate-400 block text-[11px]">Status Atual:</span>
                <span className="font-bold text-amber-600 dark:text-amber-400">
                  {ajuste.status}
                </span>
              </div>
            </div>

            <div className="pt-2 border-t border-slate-200/60 dark:border-slate-700/60">
              <span className="text-slate-400 block text-[11px]">Justificativa do Trabalhador:</span>
              <p className="mt-0.5 text-slate-700 dark:text-slate-300 italic">
                "{ajuste.justificativa || ajuste.motivo || 'Sem justificativa preenchida.'}"
              </p>
            </div>
          </div>

          {/* Formulário de Parecer do Gestor */}
          <div className="space-y-3">
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                Justificativa da Deliberação do Gestor:
              </label>
              <textarea
                rows={2}
                value={justificativa}
                onChange={(e) => setJustificativa(e.target.value)}
                placeholder="Ex: Documentação apresentada em conformidade com o Art. 84..."
                disabled={isOwnAdjustment || isLoading}
                className="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-[#FF4800]"
              />
            </div>

            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                Motivo / Categoria (Obrigatório em caso de Rejeição):
              </label>
              <input
                type="text"
                value={motivo}
                onChange={(e) => setMotivo(e.target.value)}
                placeholder="Ex: Horário incompatível com a jornada contratual"
                disabled={isOwnAdjustment || isLoading}
                className="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-[#FF4800]"
              />
            </div>
          </div>
        </div>

        {/* Rodapé com Botões de Ação */}
        <div className="px-6 py-4 border-t border-slate-100 dark:border-slate-800 flex items-center justify-end gap-3 bg-slate-50/50 dark:bg-slate-900/50">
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
            type="button"
            variant="outline"
            size="sm"
            onClick={() => handleAction('REJEITADO')}
            disabled={isOwnAdjustment || isLoading}
            className="text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40 border-rose-200 dark:border-rose-800 cursor-pointer"
          >
            <XCircle className="w-4 h-4 mr-1 inline" />
            Recusar / Rejeitar
          </Button>
          <Button
            type="button"
            variant="primary"
            size="sm"
            onClick={() => handleAction('APROVADO')}
            disabled={isOwnAdjustment || isLoading}
            className="bg-[#46C655] hover:bg-[#3bb349] text-white border-0 cursor-pointer"
          >
            <CheckCircle className="w-4 h-4 mr-1 inline" />
            Aprovar Ajuste
          </Button>
        </div>
      </div>
    </div>
  );
};
