import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/core/api/client';
import { useAuthStore } from '@/core/auth/auth-store';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import {
  LayoutDashboard,
  FileSpreadsheet,
  PlusCircle,
  RefreshCw,
  Clock,
  CheckCircle2,
  AlertTriangle,
} from 'lucide-react';
import {
  GestorSummaryResponse,
  AjusteItem,
  DailySheetResponse,
} from '../types';
import { ManagerMetricCards } from '../components/ManagerMetricCards';
import { TeamPresenceTable } from '../components/TeamPresenceTable';
import { HoursBankSummary } from '../components/HoursBankSummary';
import { DailySheetTable } from '../components/DailySheetTable';
import { Tipo7LedgerTable } from '../components/Tipo7LedgerTable';
import { AdjustmentApprovalModal } from '../components/AdjustmentApprovalModal';
import { AjusteFormModal } from '../components/AjusteFormModal';

export const ManagerDashboardPage: React.FC = () => {
  const queryClient = useQueryClient();
  const user = useAuthStore((s) => s.user);

  // Controle de Abas: 'visao-geral' (Screenshot 3) ou 'apuracao' (Screenshot 4)
  const [activeTab, setActiveTab] = useState<'visao-geral' | 'apuracao'>('visao-geral');
  const [selectedColaboradorId, setSelectedColaboradorId] = useState<number>(1);
  const [competencia, setCompetencia] = useState<string>('2026-11');
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  // Estados dos Modais
  const [modalAjusteDeliberacao, setModalAjusteDeliberacao] = useState<AjusteItem | null>(null);
  const [modalNovoAjusteOpen, setModalNovoAjusteOpen] = useState(false);
  const [novoAjusteDataDefault, setNovoAjusteDataDefault] = useState<string | undefined>(undefined);

  // 1. Consulta do Resumo Executivo da Gestão
  const {
    data: summary,
    isLoading: loadingSummary,
    isFetching: fetchingSummary,
    refetch: refetchSummary,
  } = useQuery<GestorSummaryResponse>({
    queryKey: ['gestor-dashboard-summary'],
    queryFn: () => apiClient('/api/gestor/dashboard-summary'),
    refetchInterval: 30000,
  });

  // 2. Consulta dos Colaboradores Visíveis
  const { data: colaboradoresRaw } = useQuery<Array<{ id: number; nome: string; matricula?: string; cargo?: string }>>({
    queryKey: ['gestor-colaboradores-lista'],
    queryFn: () => apiClient('/api/colaboradores'),
  });
  const colaboradores = colaboradoresRaw || [
    { id: 1, nome: 'Victor Lacerda', matricula: 'MAT-1001', cargo: 'Engenheiro de Software' },
    { id: 2, nome: 'Mariana Costa', matricula: 'MAT-1002', cargo: 'Tech Lead / Gestora' },
    { id: 3, nome: 'Carlos Eduardo Rocha', matricula: 'MAT-1003', cargo: 'Operador de Suporte' },
  ];

  // 3. Consulta das Solicitações de Ajuste
  const { data: ajustes, isLoading: loadingAjustes } = useQuery<AjusteItem[]>({
    queryKey: ['gestor-ajustes-lista'],
    queryFn: () => apiClient('/api/ajustes'),
    refetchInterval: 20000,
  });

  // 4. Consulta de Integridade Fiscal Global
  const { data: integridade } = useQuery<{
    status: string;
    total_marcacoes: number;
    inconsistencias: string[];
  }>({
    queryKey: ['fiscal-integridade-global'],
    queryFn: () => apiClient('/api/fiscal/verificar-integridade'),
    staleTime: 60000,
  });

  // 5. Consulta da Apuração Diária (PTRP) da Competência do Colaborador Selecionado
  const {
    data: sheetData,
    isLoading: loadingSheet,
    refetch: refetchSheet,
  } = useQuery<DailySheetResponse>({
    queryKey: ['ptrp-daily-sheet', selectedColaboradorId, competencia],
    queryFn: () => apiClient(`/api/tratamento/${selectedColaboradorId}/${competencia}`),
    enabled: activeTab === 'apuracao',
  });

  // Mutação para deliberação de ajuste
  const deliberarMutation = useMutation({
    mutationFn: async ({
      id,
      acao,
      justificativa,
      motivo,
    }: {
      id: number;
      acao: 'APROVADO' | 'REJEITADO';
      justificativa: string;
      motivo?: string;
    }) => {
      const endpoint = acao === 'APROVADO' ? `/api/ajustes/${id}/aprovar` : `/api/ajustes/${id}/rejeitar`;
      return apiClient(endpoint, {
        method: 'POST',
        body: JSON.stringify({ justificativa, motivo }),
      });
    },
    onSuccess: (_, vars) => {
      setFeedback({
        type: 'success',
        message: `Solicitação #${vars.id} ${vars.acao === 'APROVADO' ? 'aprovada' : 'rejeitada'} com sucesso.`,
      });
      queryClient.invalidateQueries({ queryKey: ['gestor-ajustes-lista'] });
      queryClient.invalidateQueries({ queryKey: ['gestor-dashboard-summary'] });
      if (activeTab === 'apuracao') {
        queryClient.invalidateQueries({ queryKey: ['ptrp-daily-sheet'] });
      }
    },
    onError: (err: any) => {
      setFeedback({
        type: 'error',
        message: `Falha na deliberação: ${err.message || 'Erro de processamento'}`,
      });
    },
  });

  // Mutação para criação de novo ajuste
  const criarAjusteMutation = useMutation({
    mutationFn: async (payload: {
      colaborador_id: number;
      data_ajuste: string;
      hora_ajuste: string;
      tipo_ajuste: string;
      justificativa: string;
      motivo_legal: string;
    }) => {
      return apiClient('/api/ajustes', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
    },
    onSuccess: () => {
      setFeedback({
        type: 'success',
        message: 'Solicitação de ajuste criada com sucesso.',
      });
      queryClient.invalidateQueries({ queryKey: ['gestor-ajustes-lista'] });
      queryClient.invalidateQueries({ queryKey: ['gestor-dashboard-summary'] });
      if (activeTab === 'apuracao') {
        queryClient.invalidateQueries({ queryKey: ['ptrp-daily-sheet'] });
      }
    },
    onError: (err: any) => {
      setFeedback({
        type: 'error',
        message: `Erro ao criar ajuste: ${err.message || 'Dados inválidos'}`,
      });
    },
  });

  const ajustesPendentesList = ajustes?.filter((a) => a.status === 'PENDENTE') || [];
  const pendenciasCount = ajustesPendentesList.length || summary?.pendencias?.length || 0;
  const saldoPositivoCount = summary?.banco_horas?.positivo?.length || 0;
  const saldoDevedorCount = summary?.banco_horas?.negativo?.length || 0;
  const totalNsr = integridade?.total_marcacoes ?? 0;
  const cadeiaIntegra = integridade?.status === 'INTEGRO';

  const handleRefreshAll = () => {
    refetchSummary();
    queryClient.invalidateQueries({ queryKey: ['gestor-ajustes-lista'] });
    queryClient.invalidateQueries({ queryKey: ['fiscal-integridade-global'] });
    if (activeTab === 'apuracao') {
      refetchSheet();
      queryClient.invalidateQueries({ queryKey: ['ptrp-marcacoes-brutas'] });
    }
  };

  const handleOpenAjusteForm = (dataDefault?: string) => {
    setNovoAjusteDataDefault(dataDefault);
    setModalNovoAjusteOpen(true);
  };

  const handleSelectMemberFromSummary = (colabId: number) => {
    setSelectedColaboradorId(colabId);
    setActiveTab('apuracao');
  };

  return (
    <div className="space-y-6">
      {/* Top Header Bar com Título, Seletor de Abas e Ações Rápidas */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-slate-200/80 dark:border-slate-800">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white font-display">
              {activeTab === 'visao-geral' ? 'Gestão de Frequência & Aprovações' : 'Apuração de Ponto (PTRP)'}
            </h1>
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Monitoramento em tempo real sob Portaria MTP nº 671/2021 &bull; Kairós Compliance Ledger
          </p>
        </div>

        {/* Alternador de Abas e Botões */}
        <div className="flex flex-wrap items-center gap-2.5">
          {/* Navegação entre Visão Geral e Apuração PTRP */}
          <div className="p-1 rounded-xl bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 flex items-center gap-1 text-xs font-semibold">
            <button
              type="button"
              onClick={() => setActiveTab('visao-geral')}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg transition cursor-pointer ${
                activeTab === 'visao-geral'
                  ? 'bg-white dark:bg-slate-900 text-[#FF4800] shadow-xs'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              <LayoutDashboard className="w-3.5 h-3.5" />
              <span>Visão Geral & Indicadores</span>
            </button>
            <button
              type="button"
              onClick={() => setActiveTab('apuracao')}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg transition cursor-pointer ${
                activeTab === 'apuracao'
                  ? 'bg-white dark:bg-slate-900 text-[#FF4800] shadow-xs'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              <FileSpreadsheet className="w-3.5 h-3.5" />
              <span>Apuração (PTRP)</span>
            </button>
          </div>

          {/* Botão + Inserir Ajuste */}
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => handleOpenAjusteForm()}
            className="text-xs cursor-pointer hover:border-[#FF4800] hover:text-[#FF4800]"
          >
            <PlusCircle className="w-3.5 h-3.5 mr-1 inline" />
            Inserir Ajuste
          </Button>

          {/* Botão Atualizar */}
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={handleRefreshAll}
            disabled={fetchingSummary}
            className="text-xs cursor-pointer"
            title="Atualizar dados em tempo real"
          >
            <RefreshCw className={`w-3.5 h-3.5 mr-1 inline ${fetchingSummary ? 'animate-spin' : ''}`} />
            Atualizar
          </Button>
        </div>
      </div>

      {/* Banner de Feedback de Ações */}
      {feedback && (
        <div
          className={`p-3.5 rounded-2xl text-xs font-semibold flex items-center justify-between animate-in fade-in ${
            feedback.type === 'success'
              ? 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-900 dark:text-emerald-200 border border-emerald-200 dark:border-emerald-800'
              : 'bg-rose-50 dark:bg-rose-950/40 text-rose-900 dark:text-rose-200 border border-rose-200 dark:border-rose-800'
          }`}
        >
          <div className="flex items-center gap-2">
            {feedback.type === 'success' ? (
              <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
            ) : (
              <AlertTriangle className="w-4 h-4 text-rose-600 dark:text-rose-400 shrink-0" />
            )}
            <span>{feedback.message}</span>
          </div>
          <button
            type="button"
            onClick={() => setFeedback(null)}
            className="text-xs underline hover:opacity-80 cursor-pointer ml-4"
          >
            Dispensar
          </button>
        </div>
      )}

      {/* ======================================================== */}
      {/* ABA 1: VISÃO GERAL & INDICADORES DO GESTOR (SCREENSHOT 3) */}
      {/* ======================================================== */}
      {activeTab === 'visao-geral' && (
        <div className="space-y-6 animate-in fade-in duration-150">
          {/* Linha 1: 4 Cards de Métricas Reais do Gestor (Feature 15) */}
          <ManagerMetricCards
            ajustesPendentes={pendenciasCount}
            saldoPositivo={saldoPositivoCount}
            saldoDevedor={saldoDevedorCount}
            nsrTotal={totalNsr}
            cadeiaIntegra={cadeiaIntegra}
            isLoading={loadingSummary}
            onFilterAjustes={() => {
              // Rola até a tabela de solicitações
              const el = document.getElementById('secao-solicitacoes-ajuste');
              if (el) el.scrollIntoView({ behavior: 'smooth' });
            }}
          />

          {/* Linha 2: Grade Intermediária (Banco de Horas + Quadro de Presença & Escalas) */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            {/* Resumo de Banco de Horas (5 colunas) (Feature 16) */}
            <div className="lg:col-span-5">
              <HoursBankSummary
                bancoHoras={summary?.banco_horas}
                onSelectMember={handleSelectMemberFromSummary}
              />
            </div>

            {/* Quadro de Presença & Escala em Tempo Real (7 colunas) (Feature 17) */}
            <div className="lg:col-span-7">
              <TeamPresenceTable
                liderados={summary?.escala_equipe || []}
                isLoading={loadingSummary}
              />
            </div>
          </div>

          {/* Linha 3: Solicitações de Ajuste & Atestados da Equipe (Governança EC-002) */}
          <div id="secao-solicitacoes-ajuste">
            <Card className="rounded-2xl border border-slate-200 dark:border-slate-800 p-6 shadow-sm space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
                <div>
                  <div className="flex items-center gap-2">
                    <Clock className="w-5 h-5 text-[#FF4800]" />
                    <h2 className="font-display font-bold text-base text-slate-900 dark:text-white">
                      Solicitações de Ajuste & Atestados
                    </h2>
                  </div>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                    Deliberação de inclusão de batidas e abonos da equipe (Governança EC-002)
                  </p>
                </div>
                <Badge variant={ajustesPendentesList.length > 0 ? 'orange' : 'emerald'}>
                  {ajustesPendentesList.length} pendentes
                </Badge>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-100 dark:border-slate-800 text-slate-400 font-medium">
                      <th className="py-2.5 px-3">Colaborador</th>
                      <th className="py-2.5 px-3">Tipo</th>
                      <th className="py-2.5 px-3">Data / Horário</th>
                      <th className="py-2.5 px-3">Justificativa Trabalhador</th>
                      <th className="py-2.5 px-3">Status</th>
                      <th className="py-2.5 px-3 text-right">Ação</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800/50">
                    {loadingAjustes ? (
                      <tr>
                        <td colSpan={6} className="py-8 text-center text-slate-400 italic">
                          Carregando solicitações da equipe...
                        </td>
                      </tr>
                    ) : ajustes && ajustes.length > 0 ? (
                      ajustes.map((a) => (
                        <tr key={a.id} className="hover:bg-slate-50/60 dark:hover:bg-slate-800/30 transition">
                          <td className="py-3 px-3">
                            <div className="font-semibold text-slate-900 dark:text-white">
                              {a.colaborador_nome || `Colaborador #${a.colaborador_id}`}
                            </div>
                            <div className="text-[10px] text-slate-400 font-mono">
                              Solicitação #{a.id}
                            </div>
                          </td>
                          <td className="py-3 px-3 font-mono text-[#FF4800] font-medium">
                            {a.tipo_ajuste}
                          </td>
                          <td className="py-3 px-3 font-mono text-slate-700 dark:text-slate-300">
                            {a.data_ajuste} {a.horario_ajuste ? `às ${a.horario_ajuste}` : ''}
                          </td>
                          <td className="py-3 px-3 max-w-xs truncate text-slate-600 dark:text-slate-400">
                            {a.justificativa || a.motivo || '—'}
                          </td>
                          <td className="py-3 px-3">
                            <span
                              className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                                a.status === 'PENDENTE'
                                  ? 'bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300'
                                  : a.status === 'APROVADO'
                                  ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300'
                                  : 'bg-rose-100 text-rose-800 dark:bg-rose-950/60 dark:text-rose-300'
                              }`}
                            >
                              {a.status}
                            </span>
                          </td>
                          <td className="py-3 px-3 text-right">
                            {a.status === 'PENDENTE' ? (
                              <button
                                type="button"
                                onClick={() => setModalAjusteDeliberacao(a)}
                                className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-[#FF4800] hover:bg-[#E03E00] text-white shadow-xs transition cursor-pointer"
                              >
                                Deliberar
                              </button>
                            ) : (
                              <span className="text-slate-400 text-[11px] font-mono">Concluído</span>
                            )}
                          </td>
                        </tr>
                      ))
                    ) : (
                      <tr>
                        <td colSpan={6} className="py-6 text-center text-slate-400 italic">
                          Nenhuma solicitação de ajuste pendente de deliberação.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>
        </div>
      )}

      {/* ======================================================== */}
      {/* ABA 2: APURAÇÃO DE PONTO PTRP & RAZÃO TIPO 7 (SCREENSHOT 4) */}
      {/* ======================================================== */}
      {activeTab === 'apuracao' && (
        <div className="space-y-6 animate-in fade-in duration-150">
          {/* Demonstrativo Diário de Apuração (PTRP) (Feature 18) */}
          <DailySheetTable
            sheetData={sheetData}
            colaboradores={colaboradores}
            selectedColaboradorId={selectedColaboradorId}
            competencia={competencia}
            onSelectColaborador={(id) => setSelectedColaboradorId(id)}
            onSelectCompetencia={(c) => setCompetencia(c)}
            onOpenNovoAjuste={handleOpenAjusteForm}
            isLoading={loadingSheet}
          />

          {/* Razão de Marcações Brutas REP-P Tipo 7 com Hashes SHA-256 (Feature 20 & 21) */}
          <Tipo7LedgerTable colaboradorId={selectedColaboradorId} />
        </div>
      )}

      {/* Modal de Deliberação de Ajuste (Feature 19) */}
      {modalAjusteDeliberacao && (
        <AdjustmentApprovalModal
          isOpen={!!modalAjusteDeliberacao}
          onClose={() => setModalAjusteDeliberacao(null)}
          ajuste={modalAjusteDeliberacao}
          currentUserId={user?.colaborador_id ?? null}
          onDecidir={async (id, acao, justificativa, motivo) => {
            await deliberarMutation.mutateAsync({ id, acao, justificativa, motivo });
          }}
          isLoading={deliberarMutation.isPending}
        />
      )}

      {/* Modal de Nova Solicitação de Ajuste / Atestado */}
      <AjusteFormModal
        isOpen={modalNovoAjusteOpen}
        onClose={() => setModalNovoAjusteOpen(false)}
        colaboradores={colaboradores}
        defaultColaboradorId={selectedColaboradorId}
        defaultData={novoAjusteDataDefault}
        onSubmit={async (data) => {
          await criarAjusteMutation.mutateAsync(data);
        }}
        isLoading={criarAjusteMutation.isPending}
      />
    </div>
  );
};
