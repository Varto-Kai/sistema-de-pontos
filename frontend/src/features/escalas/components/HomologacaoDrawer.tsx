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
import { Button } from '@/components/ui/button';
import { StatusChip } from '@/components/cockpit/StatusChip';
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

  const inputClass =
    'w-full px-3 py-2 text-xs rounded-[var(--r-md)] bg-[var(--p-card)] border border-[var(--p-line)] text-[var(--p-ink)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]';

  return (
    <div
      className="fixed inset-0 z-50 bg-[var(--p-ink)]/60 backdrop-blur-xs flex justify-end"
      role="dialog"
      aria-modal="true"
    >
      <div className="w-full max-w-2xl bg-[var(--p-card)] h-full shadow-[var(--shadow-float)] flex flex-col border-l border-[var(--p-line)] overflow-hidden text-[var(--p-ink)]">
        {/* Header do Drawer */}
        <div className="p-6 border-b border-[var(--p-line)] flex items-center justify-between bg-[var(--p-surface)]">
          <div className="flex items-center gap-3">
            <span className="p-2.5 rounded-[var(--r-md)] bg-[var(--p-card)] border border-[var(--p-line)] text-[var(--p-accent)] shrink-0">
              <UserCheck className="w-6 h-6" />
            </span>
            <div>
              <h2 className="t-h3 text-[var(--p-ink)]">
                Homologação de Permuta Operacional
              </h2>
              <p className="text-xs text-[var(--p-muted)] mt-0.5">
                Motor Decisório com validação estrita da CLT, TST e Portaria MTP nº 671/2021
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

        {/* Conteúdo com Scroll */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          <div className="p-4 sm:p-5 rounded-[var(--r-lg)] bg-[var(--p-surface)] border border-[var(--p-line)] space-y-3">
            <div className="flex items-center justify-between text-xs">
              <span className="t-mono text-[var(--p-muted)]">ID #{solicitacao.id}</span>
              <StatusChip variant="warn" label="PENDENTE AVALIAÇÃO" />
            </div>

            <div className="grid grid-cols-2 gap-3.5 text-xs">
              <div>
                <span className="t-micro text-[var(--p-muted)] block mb-0.5">
                  Colaborador Solicitante:
                </span>
                <span className="font-semibold text-[var(--p-ink)]">
                  {solicitacao.colaborador_nome || `Colaborador #${solicitacao.colaborador_id}`}
                </span>
              </div>
              <div>
                <span className="t-micro text-[var(--p-muted)] block mb-0.5">
                  Data do Plantão:
                </span>
                <span className="font-medium text-[var(--p-ink)] flex items-center gap-1 t-mono">
                  <Calendar className="w-3.5 h-3.5 text-[var(--p-accent)]" />
                  {solicitacao.data_solicitada}
                </span>
              </div>
              <div>
                <span className="t-micro text-[var(--p-muted)] block mb-0.5">
                  Tipo da Solicitação:
                </span>
                <span className="t-mono font-medium text-[var(--p-accent)]">
                  {solicitacao.tipo_solicitacao}
                </span>
              </div>
              <div>
                <span className="t-micro text-[var(--p-muted)] block mb-0.5">
                  Motivo Informado:
                </span>
                <span className="text-[var(--p-muted)] italic">
                  &ldquo;{solicitacao.motivo || 'Sem justificativa descrita'}&rdquo;
                </span>
              </div>
            </div>
          </div>

          {errorMessage && (
            <div className="p-3.5 rounded-[var(--r-md)] bg-[var(--danger)]/10 border border-[var(--danger)]/35 text-[var(--danger)] text-xs flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>{errorMessage}</span>
            </div>
          )}

          <div>
            <div className="flex items-center justify-between mb-3.5">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-[var(--p-accent)]" />
                <h3 className="text-sm font-semibold text-[var(--p-ink)]">
                  Substitutos Ranqueados pelo Motor Operacional
                </h3>
              </div>
              {substitutosData && (
                <span className="t-micro text-[var(--p-muted)]">
                  {substitutosData.total_elegiveis} elegíveis de {substitutosData.total_avaliados}
                </span>
              )}
            </div>

            {loading ? (
              <div className="py-12 flex flex-col items-center justify-center gap-3 text-[var(--p-muted)]">
                <RefreshCw className="w-6 h-6 animate-spin text-[var(--p-accent)]" />
                <span className="t-micro">Validando regras CLT / TST nos eventos...</span>
              </div>
            ) : substitutosData && substitutosData.candidatos.length === 0 ? (
              <p className="text-xs text-[var(--p-muted)] italic py-4">
                Nenhum operador cadastrado para o time.
              </p>
            ) : (
              <div className="space-y-2.5">
                {substitutosData?.candidatos.map((cand) => {
                  const isSelected = selectedSubstitutoId === cand.colaborador_id;

                  return (
                    <div
                      key={cand.colaborador_id}
                      onClick={() => cand.elegivel && handleSubstitutoChange(cand)}
                      className={`p-4 rounded-[var(--r-lg)] border transition-colors ${
                        cand.elegivel
                          ? isSelected
                            ? 'border-[var(--p-accent)] ring-2 ring-[var(--p-accent)]/25 bg-[var(--p-surface)] cursor-pointer'
                            : 'border-[var(--p-line)] hover:border-[var(--p-line-strong)] bg-[var(--p-card)] cursor-pointer'
                          : 'border-[var(--p-line)] bg-[var(--p-surface)]/50 opacity-65 cursor-not-allowed'
                      }`}
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div className="flex items-start gap-3">
                          <input
                            type="radio"
                            name="substituto"
                            checked={isSelected}
                            disabled={!cand.elegivel}
                            onChange={() => handleSubstitutoChange(cand)}
                            className="mt-1 accent-[var(--p-accent)]"
                          />
                          <div>
                            <div className="flex items-center gap-2 flex-wrap">
                              <span className="text-xs font-semibold text-[var(--p-ink)]">
                                {cand.nome}
                              </span>
                              <span className="text-[11px] text-[var(--p-muted)]">
                                ({cand.cargo})
                              </span>
                            </div>

                            <span className="t-micro text-[var(--p-muted)] block mt-0.5">
                              {cand.plantões_no_mes} plantões realizados neste mês
                            </span>

                            {cand.elegivel && cand.dia_sugerido_folga_compensatoria && (
                              <div className="mt-2 text-[11px] flex items-center gap-1.5 text-[var(--ok)] font-medium t-mono">
                                <Check className="w-3.5 h-3.5" />
                                <span>
                                  Folga sugerida na semana:{' '}
                                  <strong>{cand.dia_sugerido_folga_compensatoria}</strong>
                                </span>
                              </div>
                            )}

                            {!cand.elegivel && (
                              <div className="mt-2 flex flex-wrap gap-1.5">
                                {cand.explicacoes_legais.map((lei) => (
                                  <LegalTooltip
                                    key={lei.artigo}
                                    info={lei}
                                    badgeLabel={
                                      lei.artigo.split(' ')[0] + ' ' + lei.artigo.split(' ')[1]
                                    }
                                    variant="danger"
                                  />
                                ))}
                              </div>
                            )}
                          </div>
                        </div>

                        <StatusChip
                          variant={cand.elegivel ? 'ok' : 'danger'}
                          label={cand.elegivel ? 'Elegível CLT' : 'Bloqueado'}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {selectedSubstitutoId && (
            <div className="p-4 sm:p-5 rounded-[var(--r-lg)] bg-[var(--p-surface)] border border-[var(--p-line)] space-y-3">
              <div className="flex items-center gap-2">
                <Calendar className="w-4 h-4 text-[var(--p-accent)]" />
                <h4 className="t-label text-[var(--p-ink)]">
                  Agendamento da Folga Compensatória (Súmula 146 TST)
                </h4>
              </div>

              <div>
                <label className="block text-xs text-[var(--p-muted)] mb-1">
                  Data da folga concedida na mesma semana civil:
                </label>
                <input
                  type="date"
                  value={dataFolgaCompensatoria}
                  onChange={(e) => setDataFolgaCompensatoria(e.target.value)}
                  className={`${inputClass} t-mono`}
                />
              </div>

              <div>
                <label className="block text-xs text-[var(--p-muted)] mb-1">
                  Parecer do supervisor (opcional):
                </label>
                <textarea
                  rows={2}
                  value={justificativa}
                  onChange={(e) => setJustificativa(e.target.value)}
                  placeholder="Observação da supervisão técnica para o registro histórico..."
                  className={inputClass}
                />
              </div>
            </div>
          )}
        </div>

        {/* Footer com Ações */}
        <div className="p-4 sm:p-6 border-t border-[var(--p-line)] bg-[var(--p-surface)] flex items-center justify-between gap-3">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={handleRecusar}
            disabled={isSubmitting}
            className="border-[var(--danger)]/40 text-[var(--danger)] hover:bg-[var(--danger)]/10"
          >
            Recusar Solicitação
          </Button>

          <div className="flex items-center gap-2.5">
            <Button type="button" variant="outline" size="sm" onClick={onClose} disabled={isSubmitting}>
              Cancelar
            </Button>
            <Button
              type="button"
              size="sm"
              onClick={handleHomologar}
              disabled={isSubmitting || !selectedSubstitutoId}
            >
              {isSubmitting ? (
                <>
                  <RefreshCw className="w-3.5 h-3.5 mr-1.5 animate-spin" />
                  Homologando...
                </>
              ) : (
                <>
                  <Check className="w-4 h-4 mr-1.5" />
                  Homologar em 1 Clique
                </>
              )}
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
};
