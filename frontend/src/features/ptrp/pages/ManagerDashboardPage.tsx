import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { CheckCircle, XCircle } from 'lucide-react';
import { apiClient } from '@/core/api/client';
import { useAuthStore } from '@/core/auth/auth-store';

import { EmployeeBadgeCard } from '@/features/dashboard/components/EmployeeBadgeCard';
import { TimeBankCard } from '@/features/dashboard/components/TimeBankCard';
import { RecentPunchesCard } from '@/features/dashboard/components/RecentPunchesCard';
import { WeeklyActivityCard } from '@/features/dashboard/components/WeeklyActivityCard';
import { JourneyDistributionCard } from '@/features/dashboard/components/JourneyDistributionCard';
import { QuickTeamActionsCard } from '@/features/dashboard/components/QuickTeamActionsCard';
import { BalanceHistoryCard } from '@/features/dashboard/components/BalanceHistoryCard';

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

  // Consulta do resumo executivo da liderança (PTRP)
  const { data: summary, isLoading: loadingSummary } = useQuery<GestorSummaryResponse>({
    queryKey: ['gestor-dashboard-summary'],
    queryFn: () => apiClient('/api/gestor/dashboard-summary'),
  });

  // Consulta das solicitações de ajuste da equipe
  const { data: ajustes, isLoading: loadingAjustes } = useQuery<AjusteItem[]>({
    queryKey: ['gestor-ajustes-lista'],
    queryFn: () => apiClient('/api/ajustes'),
  });

  // Mutação para aprovação de ajuste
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

  // Mutação para rejeição de ajuste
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
  const ajustesPendentes = ajustes?.filter((a) => a.status === 'PENDENTE').length ?? 0;

  const teamMembers = summary?.escala_equipe?.map((m) => {
    const parts = m.nome.trim().split(/\s+/);
    const iniciais = (parts[0][0] + (parts.length > 1 ? parts[parts.length - 1][0] : '')).toUpperCase();
    return {
      id: m.id,
      nome: m.nome,
      cargo: m.cargo,
      status: m.status,
      iniciais,
    };
  });

  return (
    <div id="view-ptrp" className="space-y-8">
      {/* Mensagem de Feedback de Ação */}
      {actionFeedback && (
        <div className="p-4 rounded-xl text-xs font-medium bg-slate-900 text-white dark:bg-slate-800 dark:text-slate-100 border border-slate-700 flex items-center justify-between shadow-xs animate-in fade-in">
          <div className="flex items-center gap-2">
            <CheckCircle className="w-4 h-4 text-emerald-400 shrink-0" />
            <span>{actionFeedback}</span>
          </div>
          <button
            onClick={() => setActionFeedback(null)}
            className="text-xs hover:underline cursor-pointer font-mono text-slate-300"
          >
            Dispensar
          </button>
        </div>
      )}

      {/* LINHA 1: Indicadores e Identidade de Jornada */}
      <section aria-labelledby="section-telemetria">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 id="section-telemetria" className="font-display font-bold text-lg text-slate-900 dark:text-white tracking-tight">
              Identidade & Indicadores de Jornada
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Visão analítica de turnos e indicadores da equipe
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          <EmployeeBadgeCard
            nome={user?.colaborador_nome || 'Mariana Costa'}
            cargo="Liderança de Operações"
            matricula={user?.colaborador_id || '0042'}
            regime="CLT • Liderança"
          />
          <TimeBankCard
            saldoFormatado={pendenciasCount === 0 ? '+14:20h' : '+08:30h'}
            isPositivo={true}
            horasTrabalhadasMes="174h 30m"
            horasPrevistasMes="160h 00m"
          />
          <RecentPunchesCard />
        </div>
      </section>

      {/* LINHA 2: Análise Semanal & Distribuição da Jornada */}
      <section aria-labelledby="section-graficos" className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <WeeklyActivityCard />
        </div>
        <div>
          <JourneyDistributionCard />
        </div>
      </section>

      {/* LINHA 3: Despacho Ágil & Evolução Histórica */}
      <section aria-labelledby="section-despacho" className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <QuickTeamActionsCard
          equipe={teamMembers}
          onAprovarRapido={(id) => {
            const ajusteAlvo = ajustes?.find((a) => a.colaborador_id === id && a.status === 'PENDENTE');
            if (ajusteAlvo) {
              setProcessingAjusteId(ajusteAlvo.id);
              aprovarMutation.mutate(ajusteAlvo.id);
            } else {
              setActionFeedback('Nenhum ajuste pendente encontrado para este colaborador.');
            }
          }}
        />
        <BalanceHistoryCard />
      </section>

      {/* LINHA 4: Escala & Status da Equipe Liderada */}
      <section aria-labelledby="section-escala">
        <div className="card-taste rounded-2xl bg-white dark:bg-[#111622] p-6 border border-slate-200/90 dark:border-slate-800 shadow-xs">
          <div className="flex items-center justify-between pb-4 border-b border-slate-100 dark:border-slate-800/80">
            <div>
              <h2 id="section-escala" className="font-display font-bold text-base text-slate-900 dark:text-white tracking-tight">
                Escala & Status da Equipe Liderada
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Acompanhamento de conformidade de turnos em tempo real
              </p>
            </div>
            <span className="text-xs font-mono font-medium text-slate-700 dark:text-slate-300 bg-slate-100 dark:bg-slate-800/80 px-2.5 py-1 rounded-full border border-slate-200 dark:border-slate-700">
              {totalEquipe} Liderados
            </span>
          </div>

          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-400 text-[11px] uppercase font-mono tracking-wider">
                <tr>
                  <th className="py-3 px-4 font-medium">Colaborador</th>
                  <th className="py-3 px-4 font-medium">Cargo</th>
                  <th className="py-3 px-4 font-medium">Escala</th>
                  <th className="py-3 px-4 font-medium">Horário Previsto</th>
                  <th className="py-3 px-4 font-medium">Status Hoje</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60 text-xs">
                {summary?.escala_equipe && summary.escala_equipe.length > 0 ? (
                  summary.escala_equipe.map((m) => (
                    <tr key={m.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40 transition-colors">
                      <td className="py-3.5 px-4 font-semibold text-slate-900 dark:text-slate-100">{m.nome}</td>
                      <td className="py-3.5 px-4 text-slate-600 dark:text-slate-400">{m.cargo}</td>
                      <td className="py-3.5 px-4 font-mono text-slate-700 dark:text-slate-300">{m.escala}</td>
                      <td className="py-3.5 px-4 font-mono text-slate-700 dark:text-slate-300">{m.horario_previsto}</td>
                      <td className="py-3.5 px-4">
                        <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-mono font-medium bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border border-slate-200 dark:border-slate-700">
                          <span className={`w-1.5 h-1.5 rounded-full ${m.status === 'Ok' ? 'bg-emerald-500' : 'bg-amber-500'}`} />
                          {m.status}
                        </span>
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={5} className="py-8 text-center text-slate-400 italic">
                      {loadingSummary ? 'Carregando equipe...' : 'Nenhum colaborador vinculado a esta gestão.'}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* LINHA 5: Solicitações de Ajuste de Marcação (PTRP) */}
      <section aria-labelledby="section-ajustes">
        <div className="card-taste rounded-2xl bg-white dark:bg-[#111622] p-6 border border-slate-200/90 dark:border-slate-800 shadow-xs">
          <div className="flex items-center justify-between pb-4 border-b border-slate-100 dark:border-slate-800/80">
            <div>
              <h2 id="section-ajustes" className="font-display font-bold text-base text-slate-900 dark:text-white tracking-tight">
                Solicitações de Ajuste de Marcação
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Despacho de justificativas e solicitações da equipe
              </p>
            </div>
            <span className="text-xs font-mono font-medium text-slate-700 dark:text-slate-300 bg-slate-100 dark:bg-slate-800/80 px-2.5 py-1 rounded-full border border-slate-200 dark:border-slate-700">
              {ajustesPendentes} Aguardando
            </span>
          </div>

          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-400 text-[11px] uppercase font-mono tracking-wider">
                <tr>
                  <th className="py-3 px-4 font-medium">Colaborador</th>
                  <th className="py-3 px-4 font-medium">Tipo</th>
                  <th className="py-3 px-4 font-medium">Data Ocorrência</th>
                  <th className="py-3 px-4 font-medium">Motivo / Justificativa</th>
                  <th className="py-3 px-4 font-medium">Status</th>
                  <th className="py-3 px-4 text-right font-medium">Despacho</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60 text-xs">
                {ajustes && ajustes.length > 0 ? (
                  ajustes.map((a) => (
                    <tr key={a.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40 transition-colors">
                      <td className="py-3.5 px-4 font-semibold text-slate-900 dark:text-slate-100">
                        {a.colaborador_nome || `Colaborador #${a.colaborador_id}`}
                      </td>
                      <td className="py-3.5 px-4 font-mono text-slate-700 dark:text-slate-300">{a.tipo_ajuste}</td>
                      <td className="py-3.5 px-4 font-mono text-slate-600 dark:text-slate-400">{a.data_ajuste}</td>
                      <td
                        className="py-3.5 px-4 text-slate-600 dark:text-slate-400 max-w-xs truncate"
                        title={a.justificativa || a.motivo_legal || a.motivo || ''}
                      >
                        {a.justificativa || a.motivo_legal || a.motivo || '—'}
                      </td>
                      <td className="py-3.5 px-4">
                        <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-mono font-medium bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border border-slate-200 dark:border-slate-700">
                          <span
                            className={`w-1.5 h-1.5 rounded-full ${
                              a.status === 'APROVADO'
                                ? 'bg-emerald-500'
                                : a.status === 'REJEITADO'
                                ? 'bg-rose-500'
                                : 'bg-amber-500'
                            }`}
                          />
                          {a.status === 'PENDENTE' ? 'Pendente' : a.status === 'APROVADO' ? 'Aprovado' : 'Recusado'}
                        </span>
                      </td>
                      <td className="py-3.5 px-4 text-right space-x-2">
                        {a.status === 'PENDENTE' ? (
                          <>
                            <button
                              type="button"
                              onClick={() => {
                                setProcessingAjusteId(a.id);
                                aprovarMutation.mutate(a.id);
                              }}
                              disabled={processingAjusteId === a.id || (aprovarMutation.isPending && processingAjusteId === a.id)}
                              className="btn-pressable inline-flex items-center px-2.5 py-1 text-xs font-semibold rounded-lg bg-slate-900 text-white hover:bg-slate-800 dark:bg-slate-100 dark:text-slate-900 dark:hover:bg-white cursor-pointer disabled:opacity-50 transition-colors"
                            >
                              <CheckCircle className="w-3.5 h-3.5 mr-1 inline" /> {processingAjusteId === a.id && aprovarMutation.isPending ? 'Aprovando...' : 'Aprovar'}
                            </button>
                            <button
                              type="button"
                              onClick={() => {
                                setProcessingAjusteId(a.id);
                                rejeitarMutation.mutate(a.id);
                              }}
                              disabled={processingAjusteId === a.id || (rejeitarMutation.isPending && processingAjusteId === a.id)}
                              className="btn-pressable inline-flex items-center px-2.5 py-1 text-xs font-semibold rounded-lg bg-slate-100 text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300 border border-slate-200 dark:border-slate-700 cursor-pointer disabled:opacity-50 transition-colors"
                            >
                              <XCircle className="w-3.5 h-3.5 mr-1 inline" /> {processingAjusteId === a.id && rejeitarMutation.isPending ? 'Recusando...' : 'Recusar'}
                            </button>
                          </>
                        ) : (
                          <span className="text-slate-400 text-xs font-mono">Processado</span>
                        )}
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={6} className="py-8 text-center text-slate-400 italic">
                      {loadingAjustes ? 'Carregando solicitações...' : 'Nenhum ajuste de ponto pendente no momento.'}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </div>
  );
};
