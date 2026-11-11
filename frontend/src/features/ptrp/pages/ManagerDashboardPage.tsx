import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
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
      setActionFeedback('Solicitação de ajuste aprovada com sucesso.');
      queryClient.invalidateQueries({ queryKey: ['gestor-ajustes-lista'] });
      queryClient.invalidateQueries({ queryKey: ['gestor-dashboard-summary'] });
    },
    onError: (err: any) => {
      setActionFeedback(`Erro ao aprovar ajuste: ${err.message}`);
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
      setActionFeedback('Solicitação de ajuste recusada.');
      queryClient.invalidateQueries({ queryKey: ['gestor-ajustes-lista'] });
      queryClient.invalidateQueries({ queryKey: ['gestor-dashboard-summary'] });
    },
    onError: (err: any) => {
      setActionFeedback(`Erro ao rejeitar ajuste: ${err.message}`);
    },
  });

  const totalEquipe = summary?.escala_equipe?.length ?? 0;
  const pendenciasCount = summary?.pendencias?.length ?? 0;
  const ajustesPendentes = ajustes?.filter((a) => a.status === 'PENDENTE').length ?? 0;

  // Membros para o carrossel de ações rápidas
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
    <div className="space-y-8">
      {/* Mensagem de Feedback de Ação */}
      {actionFeedback && (
        <div className="p-4 rounded-2xl text-xs font-semibold bg-blue-50 dark:bg-blue-950/40 text-blue-900 dark:text-blue-300 border border-blue-200 dark:border-blue-800 flex items-center justify-between shadow-xs">
          <div className="flex items-center gap-2">
            <CheckCircle className="w-4 h-4 text-[#141CC9] dark:text-blue-400" />
            <span>{actionFeedback}</span>
          </div>
          <button
            onClick={() => setActionFeedback(null)}
            className="text-xs hover:underline cursor-pointer"
          >
            Fechar
          </button>
        </div>
      )}

      {/* LINHA 1 (Estilo BankDash "My Cards" & "Recent Transaction") */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-display font-extrabold text-xl text-slate-900 dark:text-white">
            Crachás & Indicadores de Jornada
          </h2>
          <span className="text-xs font-mono text-slate-500">
            Portaria 671 • MTP
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          <EmployeeBadgeCard
            nome={user?.colaborador_nome || 'Gestor Responsável'}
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
      </div>

      {/* LINHA 2 (Estilo BankDash "Weekly Activity" & "Expense Statistics") */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <WeeklyActivityCard />
        </div>
        <div>
          <JourneyDistributionCard />
        </div>
      </div>

      {/* LINHA 3 (Estilo BankDash "Quick Transfer" & "Balance History") */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <QuickTeamActionsCard
          equipe={teamMembers}
          onAprovarRapido={(id) => {
            const ajusteAlvo = ajustes?.find((a) => a.colaborador_id === id && a.status === 'PENDENTE');
            if (ajusteAlvo) {
              aprovarMutation.mutate(ajusteAlvo.id);
            } else {
              setActionFeedback('Nenhum ajuste pendente para este colaborador.');
            }
          }}
        />
        <BalanceHistoryCard />
      </div>

      {/* LINHA 4: Escala & Status da Equipe Liderada */}
      <Card className="rounded-2xl p-6 border border-slate-200/90 dark:border-slate-800 shadow-sm">
        <div className="flex items-center justify-between pb-4 border-b border-slate-100 dark:border-slate-800">
          <div>
            <h2 className="font-display font-bold text-lg text-slate-900 dark:text-white">
              Escala & Status da Equipe Liderada
            </h2>
            <p className="text-xs text-slate-400">
              Acompanhamento de conformidade de turnos em tempo real
            </p>
          </div>
          <Badge variant="blue">{totalEquipe} Liderados</Badge>
        </div>

        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500 text-xs uppercase font-mono">
              <tr>
                <th className="py-3 px-4">Colaborador</th>
                <th className="py-3 px-4">Cargo</th>
                <th className="py-3 px-4">Escala</th>
                <th className="py-3 px-4">Horário Previsto</th>
                <th className="py-3 px-4">Status Hoje</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60 text-xs">
              {summary?.escala_equipe && summary.escala_equipe.length > 0 ? (
                summary.escala_equipe.map((m) => (
                  <tr key={m.id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/40 transition-colors">
                    <td className="py-3.5 px-4 font-semibold text-slate-800 dark:text-slate-200">{m.nome}</td>
                    <td className="py-3.5 px-4 text-slate-600 dark:text-slate-400">{m.cargo}</td>
                    <td className="py-3.5 px-4 font-mono">{m.escala}</td>
                    <td className="py-3.5 px-4 font-mono">{m.horario_previsto}</td>
                    <td className="py-3.5 px-4">
                      <span
                        className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-semibold ${
                          m.status === 'Ok'
                            ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300'
                            : 'bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300'
                        }`}
                      >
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
      </Card>

      {/* LINHA 5: Solicitações de Ajuste de Marcação (PTRP) */}
      <Card className="rounded-2xl p-6 border border-slate-200/90 dark:border-slate-800 shadow-sm">
        <div className="flex items-center justify-between pb-4 border-b border-slate-100 dark:border-slate-800">
          <div>
            <h2 className="font-display font-bold text-lg text-slate-900 dark:text-white">
              Solicitações de Ajuste de Marcação
            </h2>
            <p className="text-xs text-slate-400">
              Despacho oficial de inconsistências voluntárias conforme Portaria 671
            </p>
          </div>
          <Badge variant="orange">{ajustesPendentes} Aguardando</Badge>
        </div>

        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500 text-xs uppercase font-mono">
              <tr>
                <th className="py-3 px-4">Colaborador</th>
                <th className="py-3 px-4">Tipo</th>
                <th className="py-3 px-4">Data Ocorrência</th>
                <th className="py-3 px-4">Motivo / Justificativa</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Ação</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60 text-xs">
              {ajustes && ajustes.length > 0 ? (
                ajustes.map((a) => (
                  <tr key={a.id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/40 transition-colors">
                    <td className="py-3.5 px-4 font-semibold text-slate-800 dark:text-slate-200">
                      {a.colaborador_nome || `Colaborador #${a.colaborador_id}`}
                    </td>
                    <td className="py-3.5 px-4 font-mono">{a.tipo_ajuste}</td>
                    <td className="py-3.5 px-4 font-mono text-slate-600 dark:text-slate-400">{a.data_ajuste}</td>
                    <td
                      className="py-3.5 px-4 text-slate-600 dark:text-slate-400 max-w-xs truncate"
                      title={a.justificativa || a.motivo_legal || a.motivo || ''}
                    >
                      {a.justificativa || a.motivo_legal || a.motivo || '-'}
                    </td>
                    <td className="py-3.5 px-4">
                      {a.status === 'PENDENTE' ? (
                        <Badge variant="orange">Pendente</Badge>
                      ) : a.status === 'APROVADO' ? (
                        <Badge variant="emerald">Aprovado</Badge>
                      ) : (
                        <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-rose-100 text-rose-800 dark:bg-rose-950/60 dark:text-rose-300">
                          Recusado
                        </span>
                      )}
                    </td>
                    <td className="py-3.5 px-4 text-right space-x-2">
                      {a.status === 'PENDENTE' ? (
                        <>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => aprovarMutation.mutate(a.id)}
                            disabled={aprovarMutation.isPending}
                            className="text-emerald-600 hover:text-emerald-700 cursor-pointer"
                          >
                            <CheckCircle className="w-4 h-4 mr-1 inline" /> Aprovar
                          </Button>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => rejeitarMutation.mutate(a.id)}
                            disabled={rejeitarMutation.isPending}
                            className="text-rose-600 hover:text-rose-700 cursor-pointer"
                          >
                            <XCircle className="w-4 h-4 mr-1 inline" /> Recusar
                          </Button>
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
                    {loadingAjustes ? 'Carregando solicitações...' : 'Nenhum ajuste de ponto pendente.'}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
