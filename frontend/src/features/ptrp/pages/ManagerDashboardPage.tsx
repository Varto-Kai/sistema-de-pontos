import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { CheckCircle, XCircle, Users, AlertTriangle, Clock } from 'lucide-react';
import { apiClient } from '@/core/api/client';
import { useAuthStore } from '@/core/auth/auth-store';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { PageMasthead } from '@/components/cockpit/PageMasthead';
import { StatusChip } from '@/components/cockpit/StatusChip';
import { EmptyState } from '@/components/cockpit/EmptyState';
import { Skeleton } from '@/components/cockpit/Skeleton';

interface EscalaMembro {
  id: number;
  nome: string;
  cargo: string;
  escala: string;
  horario_previsto: string;
  status: string;
}

interface GestorSummaryResponse {
  gestor: {
    nome: string;
    role: string;
  };
  pendencias: Array<{
    colaborador_id: number;
    colaborador_nome: string;
    data: string;
    tipo_inconsistencia: string;
  }>;
  banco_horas: {
    positivo: any[];
    negativo: any[];
    normal: any[];
  };
  escala_equipe: EscalaMembro[];
}

interface AjusteItem {
  id: number;
  colaborador_id: number;
  colaborador_nome?: string;
  tipo_ajuste: string;
  data_ajuste: string;
  horario_ajuste?: string;
  justificativa?: string;
  motivo_legal?: string;
  motivo?: string;
  status: 'PENDENTE' | 'APROVADO' | 'REJEITADO';
  criado_em?: string;
}

export const ManagerDashboardPage: React.FC = () => {
  const queryClient = useQueryClient();
  const { user } = useAuthStore();
  const [actionFeedback, setActionFeedback] = useState<string | null>(null);
  const [processingAjusteId, setProcessingAjusteId] = useState<number | null>(null);

  const { data: summary, isLoading: loadingSummary } = useQuery<GestorSummaryResponse>({
    queryKey: ['gestor-dashboard-summary'],
    queryFn: () => apiClient('/api/gestor/dashboard-summary'),
  });

  const { data: ajustes, isLoading: loadingAjustes } = useQuery<AjusteItem[]>({
    queryKey: ['gestor-ajustes-lista'],
    queryFn: () => apiClient('/api/ajustes'),
  });

  const aprovarMutation = useMutation({
    mutationFn: (ajusteId: number) =>
      apiClient(`/api/ajustes/${ajusteId}/aprovar`, {
        method: 'POST',
        body: JSON.stringify({ justificativa: 'Aprovado pelo gestor imediato.' }),
      }),
    onSuccess: () => {
      setActionFeedback('Solicitação de ajuste aprovada e encadeada no ledger PTRP.');
      queryClient.invalidateQueries({ queryKey: ['gestor-ajustes-lista'] });
      queryClient.invalidateQueries({ queryKey: ['gestor-dashboard-summary'] });
    },
    onError: (err: any) => {
      setActionFeedback(`Erro ao aprovar ajuste: ${err.message}`);
    },
    onSettled: () => {
      setProcessingAjusteId(null);
    },
  });

  const rejeitarMutation = useMutation({
    mutationFn: (ajusteId: number) =>
      apiClient(`/api/ajustes/${ajusteId}/rejeitar`, {
        method: 'POST',
        body: JSON.stringify({
          justificativa: 'Horário incompatível com a apuração da jornada.',
          motivo: 'Inconsistência de escala',
        }),
      }),
    onSuccess: () => {
      setActionFeedback('Solicitação de ajuste recusada conforme diretrizes de turno.');
      queryClient.invalidateQueries({ queryKey: ['gestor-ajustes-lista'] });
      queryClient.invalidateQueries({ queryKey: ['gestor-dashboard-summary'] });
    },
    onError: (err: any) => {
      setActionFeedback(`Erro ao rejeitar ajuste: ${err.message}`);
    },
    onSettled: () => {
      setProcessingAjusteId(null);
    },
  });

  const totalEquipe = summary?.escala_equipe?.length ?? 0;
  const pendenciasCount = summary?.pendencias?.length ?? 0;
  const ajustesPendentesList = ajustes?.filter((a) => a.status === 'PENDENTE') ?? [];
  const ajustesPendentes = ajustesPendentesList.length;
  const bancoPositivoCount = summary?.banco_horas?.positivo?.length ?? 0;
  const bancoNegativoCount = summary?.banco_horas?.negativo?.length ?? 0;

  const mastheadVisual = (
    <div className="p-4 space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-[var(--p-line)]">
        <div>
          <p className="t-label text-[var(--p-muted)]">Liderança responsável</p>
          <p className="t-h3 text-[var(--p-ink)] mt-0.5">
            {summary?.gestor?.nome || user?.colaborador_nome || 'Gestão de Operações'}
          </p>
        </div>
        <StatusChip
          variant={ajustesPendentes > 0 ? 'warn' : 'ok'}
          label={ajustesPendentes > 0 ? `${ajustesPendentes} aguardando` : 'Em dia'}
        />
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Equipe Liderada</span>
          <span className="t-stat-sm font-mono text-[var(--p-ink)]">{totalEquipe}</span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Ocorrências</span>
          <span
            className={`t-stat-sm font-mono ${
              pendenciasCount > 0 ? 'text-[var(--warn)]' : 'text-[var(--ok)]'
            }`}
          >
            {pendenciasCount}
          </span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Banco Positivo</span>
          <span className="t-stat-sm font-mono text-[var(--ok)]">{bancoPositivoCount}</span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Banco Negativo</span>
          <span
            className={`t-stat-sm font-mono ${
              bancoNegativoCount > 0 ? 'text-[var(--danger)]' : 'text-[var(--p-muted)]'
            }`}
          >
            {bancoNegativoCount}
          </span>
        </div>
      </div>
    </div>
  );

  return (
    <div id="view-ptrp" className="space-y-8">
      <PageMasthead
        eyebrow="PTRP · Tratamento de Ponto"
        title="Painel de Tratamento & Despacho da Equipe"
        lead="Acompanhamento em tempo real da escala da equipe, ocorrências de jornada e despacho de solicitações de ajuste."
        factLabel="ajustes aguardando despacho"
        factValue={ajustesPendentes}
        action={
          <div className="flex flex-wrap items-center gap-2.5 text-xs text-[var(--p-muted)] t-mono">
            <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[var(--r-btn)] border border-[var(--p-line)] bg-[var(--p-card)]">
              <Users className="w-3.5 h-3.5 text-[var(--p-accent)]" />
              {totalEquipe} liderados
            </span>
            <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[var(--r-btn)] border border-[var(--p-line)] bg-[var(--p-card)]">
              <AlertTriangle className="w-3.5 h-3.5 text-[var(--warn)]" />
              {pendenciasCount} ocorrências
            </span>
          </div>
        }
        visual={mastheadVisual}
      />

      {actionFeedback && (
        <div className="p-4 rounded-[var(--r-lg)] text-xs font-medium bg-[var(--p-inv-bg)] text-[var(--p-inv-ink)] border border-[var(--p-line)] flex items-center justify-between">
          <div className="flex items-center gap-2">
            <CheckCircle className="w-4 h-4 text-[var(--ok)] shrink-0" />
            <span>{actionFeedback}</span>
          </div>
          <button
            type="button"
            onClick={() => setActionFeedback(null)}
            className="t-micro hover:underline cursor-pointer opacity-80"
          >
            Dispensar
          </button>
        </div>
      )}

      {/* Ocorrências abertas da equipe */}
      {summary?.pendencias && summary.pendencias.length > 0 && (
        <section aria-labelledby="section-ocorrencias">
          <Card className="rounded-[var(--r-xl)] bg-[var(--p-card)] p-6 border-[var(--p-line)]">
            <div className="flex items-center justify-between pb-4 border-b border-[var(--p-line)]">
              <div>
                <h2 id="section-ocorrencias" className="t-h3 text-[var(--p-ink)]">
                  Ocorrências de Jornada em Aberto
                </h2>
                <p className="text-xs text-[var(--p-muted)] mt-0.5">
                  Sinalizações passivas da coleta para tratamento no PTRP
                </p>
              </div>
              <StatusChip variant="warn" label={`${pendenciasCount} abertas`} />
            </div>

            <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {summary.pendencias.slice(0, 6).map((p, idx) => (
                <div
                  key={`${p.colaborador_id}-${p.data}-${idx}`}
                  className="p-3.5 rounded-[var(--r-lg)] bg-[var(--p-surface)] border border-[var(--p-line)] flex items-start justify-between gap-2 text-xs"
                >
                  <div>
                    <div className="font-semibold text-[var(--p-ink)]">{p.colaborador_nome}</div>
                    <div className="t-micro text-[var(--p-muted)] mt-0.5 flex items-center gap-1">
                      <Clock className="w-3 h-3" /> {p.data}
                    </div>
                  </div>
                  <StatusChip variant="warn" label={p.tipo_inconsistencia} />
                </div>
              ))}
            </div>
          </Card>
        </section>
      )}

      {/* Escala & Status da Equipe Liderada */}
      <section aria-labelledby="section-escala">
        <Card className="rounded-[var(--r-xl)] bg-[var(--p-card)] p-6 border-[var(--p-line)]">
          <div className="flex items-center justify-between pb-4 border-b border-[var(--p-line)]">
            <div>
              <h2 id="section-escala" className="t-h3 text-[var(--p-ink)]">
                Escala &amp; Status da Equipe Liderada
              </h2>
              <p className="text-xs text-[var(--p-muted)] mt-0.5">
                Acompanhamento de conformidade de turnos em tempo real
              </p>
            </div>
            <span className="t-micro text-[var(--p-ink)] bg-[var(--p-surface)] px-3 py-1 rounded-[var(--r-btn)] border border-[var(--p-line)]">
              {totalEquipe} Liderados
            </span>
          </div>

          <div className="mt-4 overflow-x-auto">
            {loadingSummary ? (
              <div className="space-y-2 py-4">
                <Skeleton className="h-10" />
                <Skeleton className="h-10" />
              </div>
            ) : summary?.escala_equipe && summary.escala_equipe.length > 0 ? (
              <table className="w-full text-left text-sm">
                <thead className="border-b border-[var(--p-line)] text-[var(--p-muted)] t-label">
                  <tr>
                    <th className="py-3 px-4 font-medium">Colaborador</th>
                    <th className="py-3 px-4 font-medium">Cargo</th>
                    <th className="py-3 px-4 font-medium">Escala</th>
                    <th className="py-3 px-4 font-medium">Horário Previsto</th>
                    <th className="py-3 px-4 font-medium">Status Hoje</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--p-line)] text-xs">
                  {summary.escala_equipe.map((m) => (
                    <tr key={m.id} className="hover:bg-[var(--p-surface)] transition-colors">
                      <td className="py-3.5 px-4 font-semibold text-[var(--p-ink)]">{m.nome}</td>
                      <td className="py-3.5 px-4 text-[var(--p-muted)]">{m.cargo}</td>
                      <td className="py-3.5 px-4 t-mono text-[var(--p-ink)]">{m.escala}</td>
                      <td className="py-3.5 px-4 t-mono text-[var(--p-ink)]">{m.horario_previsto}</td>
                      <td className="py-3.5 px-4">
                        <StatusChip
                          variant={m.status === 'Ok' ? 'ok' : 'warn'}
                          label={m.status}
                        />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <EmptyState
                title="Sem colaboradores vinculados"
                description="Nenhum colaborador vinculado a esta gestão no momento."
              />
            )}
          </div>
        </Card>
      </section>

      {/* Solicitações de Ajuste de Marcação (PTRP) */}
      <section aria-labelledby="section-ajustes">
        <Card className="rounded-[var(--r-xl)] bg-[var(--p-card)] p-6 border-[var(--p-line)]">
          <div className="flex items-center justify-between pb-4 border-b border-[var(--p-line)]">
            <div>
              <h2 id="section-ajustes" className="t-h3 text-[var(--p-ink)]">
                Solicitações de Ajuste de Marcação
              </h2>
              <p className="text-xs text-[var(--p-muted)] mt-0.5">
                Despacho de justificativas e solicitações da equipe
              </p>
            </div>
            <span className="t-micro text-[var(--p-ink)] bg-[var(--p-surface)] px-3 py-1 rounded-[var(--r-btn)] border border-[var(--p-line)]">
              {ajustesPendentes} Aguardando
            </span>
          </div>

          <div className="mt-4 overflow-x-auto">
            {loadingAjustes ? (
              <div className="space-y-2 py-4">
                <Skeleton className="h-10" />
                <Skeleton className="h-10" />
              </div>
            ) : ajustes && ajustes.length > 0 ? (
              <table className="w-full text-left text-sm">
                <thead className="border-b border-[var(--p-line)] text-[var(--p-muted)] t-label">
                  <tr>
                    <th className="py-3 px-4 font-medium">Colaborador</th>
                    <th className="py-3 px-4 font-medium">Tipo</th>
                    <th className="py-3 px-4 font-medium">Data Ocorrência</th>
                    <th className="py-3 px-4 font-medium">Motivo / Justificativa</th>
                    <th className="py-3 px-4 font-medium">Status</th>
                    <th className="py-3 px-4 text-right font-medium">Despacho</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--p-line)] text-xs">
                  {ajustes.map((a) => (
                    <tr key={a.id} className="hover:bg-[var(--p-surface)] transition-colors">
                      <td className="py-3.5 px-4 font-semibold text-[var(--p-ink)]">
                        {a.colaborador_nome || `Colaborador #${a.colaborador_id}`}
                      </td>
                      <td className="py-3.5 px-4 t-mono text-[var(--p-ink)]">{a.tipo_ajuste}</td>
                      <td className="py-3.5 px-4 t-mono text-[var(--p-muted)]">{a.data_ajuste}</td>
                      <td
                        className="py-3.5 px-4 text-[var(--p-muted)] max-w-xs truncate"
                        title={a.justificativa || a.motivo_legal || a.motivo || ''}
                      >
                        {a.justificativa || a.motivo_legal || a.motivo || '—'}
                      </td>
                      <td className="py-3.5 px-4">
                        <StatusChip
                          variant={
                            a.status === 'APROVADO'
                              ? 'ok'
                              : a.status === 'REJEITADO'
                              ? 'danger'
                              : 'warn'
                          }
                          label={
                            a.status === 'PENDENTE'
                              ? 'Pendente'
                              : a.status === 'APROVADO'
                              ? 'Aprovado'
                              : 'Recusado'
                          }
                        />
                      </td>
                      <td className="py-3.5 px-4 text-right">
                        {a.status === 'PENDENTE' ? (
                          <div className="inline-flex items-center gap-2">
                            <Button
                              type="button"
                              size="sm"
                              onClick={() => {
                                setProcessingAjusteId(a.id);
                                aprovarMutation.mutate(a.id);
                              }}
                              disabled={
                                processingAjusteId === a.id && aprovarMutation.isPending
                              }
                            >
                              <CheckCircle className="w-3.5 h-3.5 mr-1" />
                              {processingAjusteId === a.id && aprovarMutation.isPending
                                ? 'Aprovando...'
                                : 'Aprovar'}
                            </Button>
                            <Button
                              type="button"
                              variant="outline"
                              size="sm"
                              onClick={() => {
                                setProcessingAjusteId(a.id);
                                rejeitarMutation.mutate(a.id);
                              }}
                              disabled={
                                processingAjusteId === a.id && rejeitarMutation.isPending
                              }
                            >
                              <XCircle className="w-3.5 h-3.5 mr-1" />
                              {processingAjusteId === a.id && rejeitarMutation.isPending
                                ? 'Recusando...'
                                : 'Recusar'}
                            </Button>
                          </div>
                        ) : (
                          <span className="t-micro text-[var(--p-muted)]">Processado</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <EmptyState
                title="Sem ajustes pendentes"
                description="Nenhum ajuste de ponto pendente no momento."
              />
            )}
          </div>
        </Card>
      </section>
    </div>
  );
};
