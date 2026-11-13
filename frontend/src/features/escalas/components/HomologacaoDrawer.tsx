import React, { useState, useEffect } from 'react';
import {
  Check,
  X,
  UserCheck,
  Calendar,
  AlertTriangle,
  Sparkles,
  RefreshCw,
} from 'lucide-react';
import { LegalTooltip } from './LegalTooltip';
import { escalasApi } from '../api';
import type { SolicitacaoEscala, SubstitutosResponse, SubstitutoCandidato } from '../types';

interface HomologacaoDrawerProps {
  solicitacao: SolicitacaoEscala | null;
  onClose: () => void;
  onSuccess: () => void;
}

export const HomologacaoDrawer: React.FC<HomologacaoDrawerProps> = ({
  solicitacao,
  onClose,
  onSuccess,
}) => {
  const [loading, setLoading] = useState(false);
  const [substitutosData, setSubstitutosData] = useState<SubstitutosResponse | null>(null);
  const [selectedSubstitutoId, setSelectedSubstitutoId] = useState<number | null>(null);
  const [dataFolgaCompensatoria, setDataFolgaCompensatoria] = useState<string>('');
  const [justificativa, setJustificativa] = useState<string>('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    if (!solicitacao) return;

    setLoading(true);
    setErrorMessage(null);
    setSelectedSubstitutoId(null);
    setDataFolgaCompensatoria('');

    escalasApi
      .getSubstitutosElegiveis(
        solicitacao.colaborador_id,
        solicitacao.data_solicitada,
        solicitacao.turno_solicitado_id
      )
      .then((res) => {
        setSubstitutosData(res);
        // Pre-selecionar o primeiro elegível sugerido pelo motor
        const primeiroElegivel = res.candidatos.find((c) => c.elegivel);
        if (primeiroElegivel) {
          setSelectedSubstitutoId(primeiroElegivel.colaborador_id);
          if (primeiroElegivel.dia_sugerido_folga_compensatoria) {
            setDataFolgaCompensatoria(primeiroElegivel.dia_sugerido_folga_compensatoria);
          }
        }
      })
      .catch((err) => {
        setErrorMessage(err.message || 'Erro ao carregar substitutos elegíveis.');
      })
      .finally(() => setLoading(false));
  }, [solicitacao]);

  if (!solicitacao) return null;

  const handleSubstitutoChange = (candidato: SubstitutoCandidato) => {
    setSelectedSubstitutoId(candidato.colaborador_id);
    if (candidato.dia_sugerido_folga_compensatoria) {
      setDataFolgaCompensatoria(candidato.dia_sugerido_folga_compensatoria);
    }
  };

  const handleHomologar = async () => {
    if (!selectedSubstitutoId) {
      setErrorMessage('Por favor, selecione um substituto para assumir o plantão.');
      return;
    }

    setIsSubmitting(true);
    setErrorMessage(null);

    try {
      await escalasApi.homologarSolicitacao(solicitacao.id, {
        status: 'APROVADA',
        substituto_id: selectedSubstitutoId,
        data_folga_compensatoria: dataFolgaCompensatoria || undefined,
        justificativa_supervisor: justificativa || 'Homologação operacional autorizada pelo supervisor.',
        expected_version: solicitacao.stream_version,
      });
      onSuccess();
      onClose();
    } catch (err: any) {
      if (err.status === 409) {
        setErrorMessage(
          'Conflito de concorrência: a solicitação foi modificada por outro usuário. Recarregue a página.'
        );
      } else {
        setErrorMessage(err.message || 'Erro ao homologar solicitação.');
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleRecusar = async () => {
    if (!window.confirm('Tem certeza que deseja recusar esta solicitação de escala?')) return;

    setIsSubmitting(true);
    setErrorMessage(null);

    try {
      await escalasApi.homologarSolicitacao(solicitacao.id, {
        status: 'RECUSADA',
        justificativa_supervisor: justificativa || 'Recusada por conveniência da operação do ISP.',
        expected_version: solicitacao.stream_version,
      });
      onSuccess();
      onClose();
    } catch (err: any) {
      setErrorMessage(err.message || 'Erro ao recusar solicitação.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-xs flex justify-end">
      <div className="w-full max-w-2xl bg-white dark:bg-[#0D1524] h-full shadow-2xl flex flex-col border-l border-slate-200 dark:border-[#1E2D44] animate-in slide-in-from-right duration-200 overflow-hidden">
        
        {/* Header do Drawer */}
        <div className="p-6 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between bg-slate-50/50 dark:bg-[#131E33]/50">
          <div className="flex items-center gap-3">
            <span className="p-2.5 rounded-2xl bg-sky-500/10 text-sky-600 dark:text-sky-400">
              <UserCheck className="w-6 h-6" />
            </span>
            <div>
              <h2 className="text-lg font-display font-bold text-slate-800 dark:text-slate-100">
                Homologação de Permuta Operacional
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400 font-sans">
                Motor Decisório com validação estrita da CLT, TST e Portaria 671/2021
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-xl text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Conteúdo com Scroll */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          
          {/* Card da Solicitação Original */}
          <div className="p-4 rounded-2xl bg-slate-50 dark:bg-[#131E33] border border-slate-200/80 dark:border-slate-800 space-y-3">
            <div className="flex items-center justify-between text-xs">
              <span className="font-mono text-slate-400">ID #{solicitacao.id}</span>
              <span className="px-2.5 py-0.5 rounded-full bg-amber-500/10 text-amber-600 dark:text-amber-400 font-semibold font-mono">
                PENDENTE AVALIAÇÃO
              </span>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <span className="text-slate-400 block mb-0.5">Colaborador Solicitante:</span>
                <span className="font-semibold text-slate-800 dark:text-slate-100">
                  {solicitacao.colaborador_nome || `Colaborador #${solicitacao.colaborador_id}`}
                </span>
              </div>
              <div>
                <span className="text-slate-400 block mb-0.5">Data do Plantão:</span>
                <span className="font-semibold text-slate-800 dark:text-slate-100 flex items-center gap-1 font-mono">
                  <Calendar className="w-3.5 h-3.5 text-sky-500" />
                  {solicitacao.data_solicitada}
                </span>
              </div>
              <div>
                <span className="text-slate-400 block mb-0.5">Tipo da Solicitação:</span>
                <span className="font-semibold text-sky-600 dark:text-sky-400">
                  {solicitacao.tipo_solicitacao}
                </span>
              </div>
              <div>
                <span className="text-slate-400 block mb-0.5">Motivo Informado:</span>
                <span className="text-slate-600 dark:text-slate-300 italic">
                  "{solicitacao.motivo || 'Sem justificativa descrita'}"
                </span>
              </div>
            </div>
          </div>

          {/* Mensagens de Alerta ou Erro */}
          {errorMessage && (
            <div className="p-3.5 rounded-2xl bg-rose-500/10 border border-rose-500/30 text-rose-600 dark:text-rose-400 text-xs flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>{errorMessage}</span>
            </div>
          )}

          {/* Ranking de Substitutos Elegíveis pelo Motor */}
          <div>
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-sky-500" />
                <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-100">
                  Substitutos Ranqueados pelo Motor Operacional
                </h3>
              </div>
              {substitutosData && (
                <span className="text-xs font-mono text-slate-400">
                  {substitutosData.total_elegiveis} elegíveis de {substitutosData.total_avaliados}
                </span>
              )}
            </div>

            {loading ? (
              <div className="py-12 flex flex-col items-center justify-center gap-3 text-slate-400">
                <RefreshCw className="w-6 h-6 animate-spin text-sky-500" />
                <span className="text-xs font-mono">Validando regras CLT / TST nos eventos...</span>
              </div>
            ) : substitutosData && substitutosData.candidatos.length === 0 ? (
              <p className="text-xs text-slate-500 italic py-4">Nenhum operador cadastrado para o time.</p>
            ) : (
              <div className="space-y-2.5">
                {substitutosData?.candidatos.map((cand) => {
                  const isSelected = selectedSubstitutoId === cand.colaborador_id;

                  return (
                    <div
                      key={cand.colaborador_id}
                      onClick={() => cand.elegivel && handleSubstitutoChange(cand)}
                      className={`p-3.5 rounded-2xl border transition-all ${
                        cand.elegivel
                          ? isSelected
                            ? 'border-sky-500 ring-2 ring-sky-500/30 bg-sky-50/50 dark:bg-sky-950/20 cursor-pointer shadow-xs'
                            : 'border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700 bg-white dark:bg-[#131E33] cursor-pointer'
                          : 'border-slate-200/50 dark:border-slate-800/40 bg-slate-50/50 dark:bg-slate-900/40 opacity-70 cursor-not-allowed'
                      }`}
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div className="flex items-start gap-2.5">
                          <input
                            type="radio"
                            name="substituto"
                            checked={isSelected}
                            disabled={!cand.elegivel}
                            onChange={() => handleSubstitutoChange(cand)}
                            className="mt-1 text-sky-600 focus:ring-sky-500"
                          />
                          <div>
                            <div className="flex items-center gap-2">
                              <span className="text-xs font-bold text-slate-800 dark:text-slate-100">
                                {cand.nome}
                              </span>
                              <span className="text-[11px] text-slate-400 font-sans">
                                ({cand.cargo})
                              </span>
                            </div>

                            {/* Detalhe de carga horária / plantões no mês */}
                            <span className="text-[11px] font-mono text-slate-500 dark:text-slate-400 block mt-0.5">
                              {cand.plantões_no_mes} plantões realizados neste mês
                            </span>

                            {/* Sugestão de Folga Compensatória para Elegíveis */}
                            {cand.elegivel && cand.dia_sugerido_folga_compensatoria && (
                              <div className="mt-2 text-[11px] flex items-center gap-1.5 text-emerald-600 dark:text-emerald-400 font-medium">
                                <Check className="w-3.5 h-3.5" />
                                <span>
                                  Folga compensatória sugerida na semana civil:{' '}
                                  <strong className="font-mono">
                                    {cand.dia_sugerido_folga_compensatoria}
                                  </strong>
                                </span>
                              </div>
                            )}

                            {/* Badges de Ineligibilidade com Tooltips Legais Interativos */}
                            {!cand.elegivel && (
                              <div className="mt-2 flex flex-wrap gap-1.5">
                                {cand.explicacoes_legais.map((lei) => (
                                  <LegalTooltip
                                    key={lei.artigo}
                                    info={lei}
                                    badgeLabel={lei.artigo.split(' ')[0] + ' ' + lei.artigo.split(' ')[1]}
                                    variant="danger"
                                  />
                                ))}
                              </div>
                            )}
                          </div>
                        </div>

                        {cand.elegivel ? (
                          <span className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                            Elegível CLT
                          </span>
                        ) : (
                          <span className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded-full bg-rose-500/10 text-rose-600 dark:text-rose-400 border border-rose-500/20">
                            Bloqueado
                          </span>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Ajuste da Folga Compensatória */}
          {selectedSubstitutoId && (
            <div className="p-4 rounded-2xl bg-sky-500/5 dark:bg-sky-500/10 border border-sky-500/20 space-y-3">
              <div className="flex items-center gap-2">
                <Calendar className="w-4 h-4 text-sky-600 dark:text-sky-400" />
                <h4 className="text-xs font-bold text-slate-800 dark:text-slate-100 uppercase tracking-wider">
                  Agendamento da Folga Compensatória do Substituto (Súmula 146 TST)
                </h4>
              </div>

              <div>
                <label className="block text-xs text-slate-500 dark:text-slate-400 mb-1">
                  Data da folga concedida na mesma semana civil:
                </label>
                <input
                  type="date"
                  value={dataFolgaCompensatoria}
                  onChange={(e) => setDataFolgaCompensatoria(e.target.value)}
                  className="w-full px-3 py-2 text-xs font-mono rounded-xl bg-white dark:bg-[#0D1524] border border-slate-300 dark:border-slate-700 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-sky-500/30"
                />
              </div>

              <div>
                <label className="block text-xs text-slate-500 dark:text-slate-400 mb-1">
                  Parecer do supervisor (opcional):
                </label>
                <textarea
                  rows={2}
                  value={justificativa}
                  onChange={(e) => setJustificativa(e.target.value)}
                  placeholder="Observação da supervisão técnica para o registro histórico..."
                  className="w-full px-3 py-2 text-xs rounded-xl bg-white dark:bg-[#0D1524] border border-slate-300 dark:border-slate-700 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-sky-500/30"
                />
              </div>
            </div>
          )}
        </div>

        {/* Footer com Ações */}
        <div className="p-4 sm:p-6 border-t border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-[#131E33]/50 flex items-center justify-between gap-3">
          <button
            onClick={handleRecusar}
            disabled={isSubmitting}
            className="px-4 py-2.5 text-xs font-semibold rounded-xl border border-rose-500/30 text-rose-600 dark:text-rose-400 hover:bg-rose-500/10 transition-colors disabled:opacity-50"
          >
            Recusar Solicitação
          </button>

          <div className="flex items-center gap-2">
            <button
              onClick={onClose}
              disabled={isSubmitting}
              className="px-4 py-2.5 text-xs font-medium rounded-xl border border-slate-300 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
            >
              Cancelar
            </button>
            <button
              onClick={handleHomologar}
              disabled={isSubmitting || !selectedSubstitutoId}
              className="px-5 py-2.5 text-xs font-bold rounded-xl bg-sky-600 hover:bg-sky-500 text-white shadow-md transition-all flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isSubmitting ? (
                <>
                  <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                  Homologando...
                </>
              ) : (
                <>
                  <Check className="w-4 h-4" />
                  Homologar em 1 Clique
                </>
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
