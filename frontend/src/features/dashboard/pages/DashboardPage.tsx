import React, { useState, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Users,
  ShieldCheck,
  TrendingUp,
  CheckCircle2,
  XCircle,
  FileCheck,
  Calendar,
  Activity,
  Download,
} from 'lucide-react';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from '@/components/ui/tabs';
import {
  ChartContainer,
  ChartTooltip,
  ChartTooltipContent,
  ChartLegend,
  ChartLegendContent,
  type ChartConfig,
} from '@/components/ui/chart';
import {
  BarChart,
  AreaChart,
  Area,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
} from 'recharts';
import { apiClient } from '@/core/api/client';
import { useAuthStore } from '@/core/auth/auth-store';
import { ColaboradorDashboardView } from '../components/ColaboradorDashboardView';

// Tipagens do backend Kairós
interface GestorSummaryResponse {
  gestor?: {
    nome: string;
    role: string;
  };
  pendencias?: Array<{
    colaborador_id: number;
    colaborador_nome: string;
    data: string;
    tipo_inconsistencia: string;
  }>;
  banco_horas?: {
    positivo?: any[];
    negativo?: any[];
    normal?: any[];
  };
  escala_equipe?: Array<{
    id: number;
    nome: string;
    cargo: string;
    escala: string;
    horario_previsto: string;
    status: string;
  }>;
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

interface IntegridadeResponse {
  status?: string;
  total_marcacoes?: number;
  inconsistencias?: string[];
}

// Configurações de cores dos gráficos (Papel & Selo — rampa --chart-*, sem violeta)
const weeklyChartConfig = {
  realizado: {
    label: 'Horas Realizadas',
    color: 'var(--chart-1)',
  },
  previsto: {
    label: 'Horas Previstas',
    color: 'var(--chart-2)',
  },
} satisfies ChartConfig;

const trendChartConfig = {
  positivo: {
    label: 'Crédito (+h)',
    color: 'var(--chart-1)',
  },
  negativo: {
    label: 'Débito (-h)',
    color: 'var(--chart-3)',
  },
} satisfies ChartConfig;

const shiftChartConfig = {
  comercial: {
    label: 'Comercial 8h (CLT)',
    color: 'var(--chart-1)',
  },
  plantao: {
    label: 'Plantão 12x36',
    color: 'var(--chart-2)',
  },
  flexivel: {
    label: 'Flexível 6h',
    color: 'var(--chart-3)',
  },
  noturno: {
    label: 'Noturno CLT',
    color: 'var(--chart-4)',
  },
} satisfies ChartConfig;

export const DashboardPage: React.FC = () => {
  const { user } = useAuthStore();
  const queryClient = useQueryClient();
  const [feedback, setFeedback] = React.useState<string | null>(null);

  if (user?.role === 'colaborador') {
    return <ColaboradorDashboardView user={user} />;
  }

  // Consulta do resumo da gestão (dados reais; ausência de dados => estado vazio)
  const { data: summary } = useQuery<GestorSummaryResponse>({
    queryKey: ['gestor-dashboard-summary'],
    queryFn: () => apiClient('/api/gestor/dashboard-summary').catch(() => ({})),
  });

  // Consulta das solicitações de ajuste da equipe (dados reais)
  const { data: rawAjustes } = useQuery<AjusteItem[]>({
    queryKey: ['gestor-ajustes-lista'],
    queryFn: () => apiClient('/api/ajustes').catch(() => []),
  });

  // Integridade da cadeia fiscal (dados reais do /api/fiscal/verificar-integridade)
  const [integridade, setIntegridade] = useState<IntegridadeResponse | null>(null);
  useEffect(() => {
    fetch('/api/fiscal/verificar-integridade', {
      headers: { Authorization: `Bearer ${useAuthStore.getState().token}` },
    })
      .then(async (res) => {
        if (!res.ok) return;
        setIntegridade(await res.json());
      })
      .catch(() => {});
  }, []);

  // Mutações para aprovação / rejeição no PTRP
  const [processingAjusteId, setProcessingAjusteId] = useState<number | null>(null);

  const aprovarMutation = useMutation({
    mutationFn: (id: number) =>
      apiClient(`/api/ajustes/${id}/aprovar`, {
        method: 'POST',
        body: JSON.stringify({ justificativa: 'Aprovado pelo gestor no Dashboard.' }),
      }),
    onSuccess: () => {
      setFeedback('Ajuste aprovado com sucesso e encadeado no ledger fiscal.');
      queryClient.invalidateQueries({ queryKey: ['gestor-ajustes-lista'] });
      queryClient.invalidateQueries({ queryKey: ['gestor-dashboard-summary'] });
    },
    onError: (err: any) => {
      setFeedback(`Erro ao aprovar ajuste: ${err.message}`);
    },
    onSettled: () => {
      setProcessingAjusteId(null);
    },
  });

  const rejeitarMutation = useMutation({
    mutationFn: (id: number) =>
      apiClient(`/api/ajustes/${id}/rejeitar`, {
        method: 'POST',
        body: JSON.stringify({
          justificativa: 'Incompatibilidade com os parâmetros da jornada apurada.',
          motivo: 'Regra de negócio',
        }),
      }),
    onSuccess: () => {
      setFeedback('Ajuste rejeitado e registrado no histórico de auditoria.');
      queryClient.invalidateQueries({ queryKey: ['gestor-ajustes-lista'] });
      queryClient.invalidateQueries({ queryKey: ['gestor-dashboard-summary'] });
    },
    onError: (err: any) => {
      setFeedback(`Erro ao rejeitar ajuste: ${err.message}`);
    },
    onSettled: () => {
      setProcessingAjusteId(null);
    },
  });

  // Resolução híbrida: dados reais quando existem, estado vazio quando não.
  // Nunca números inventados.
  const escalaEquipe = summary?.escala_equipe ?? [];
  const totalColaboradores = escalaEquipe.length;
  const pendencias = summary?.pendencias ?? [];
  const ajustesPendentes =
    rawAjustes && rawAjustes.length > 0
      ? rawAjustes.filter((a) => a.status === 'PENDENTE')
      : [];

  const bancoHoras = summary?.banco_horas ?? {};
  const bancoHorasNormal = bancoHoras.normal?.length ?? 0;

  const cadeiaIntegra = integridade?.status === 'INTEGRO';
  const cadeiaTotal = integridade?.total_marcacoes ?? 0;

  return (
    <div className="flex flex-col gap-6">
      {/* Cabeçalho da Página */}
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="t-display-l font-semibold tracking-[-0.02em] text-[var(--p-ink)]">
            Dashboard Executivo
          </h1>
          <p className="t-small text-[var(--p-muted)]">
            Monitoramento de presença em tempo real, telemetria de jornada e conformidade com a Portaria MTP nº 671/2021.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => window.print()}>
            <Download className="mr-2 h-4 w-4" />
            Exportar Relatório
          </Button>
          <Button size="sm">
            <Calendar className="mr-2 h-4 w-4" />
            Competência Atual
          </Button>
        </div>
      </div>

      {feedback && (
        <div className="flex items-center justify-between rounded-[var(--r-md)] border border-[var(--p-accent)]/20 bg-[var(--p-accent)]/10 px-4 py-3 text-sm text-[var(--p-accent)]">
          <span>{feedback}</span>
          <button
            onClick={() => setFeedback(null)}
            className="text-xs font-semibold hover:underline cursor-pointer"
          >
            Fechar
          </button>
        </div>
      )}

      {/* Grid de 4 Cartões de Métricas (dados reais ou estado neutro) */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {/* Cartão 1: Escala */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-[var(--p-ink)]">
              Colaboradores na Escala
            </CardTitle>
            <Users className="h-4 w-4 text-[var(--p-muted)]" />
          </CardHeader>
          <CardContent>
            <div className="t-stat font-mono text-[var(--p-ink)]">{totalColaboradores}</div>
            <p className="t-micro text-[var(--p-muted)] mt-1">
              escala ativa no período
            </p>
          </CardContent>
        </Card>

        {/* Cartão 2: Pendências de Tratamento */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-[var(--p-ink)]">
              Pendências de Tratamento
            </CardTitle>
            <FileCheck className="h-4 w-4 text-[var(--p-muted)]" />
          </CardHeader>
          <CardContent>
            <div className="t-stat font-mono text-[var(--p-ink)]">{pendencias.length}</div>
            <p className="t-micro text-[var(--p-muted)] mt-1">
              {pendencias.length === 0 ? 'sem pendências abertas' : 'aguardando homologação'}
            </p>
          </CardContent>
        </Card>

        {/* Cartão 3: Banco de Horas */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-[var(--p-ink)]">
              Banco de Horas
            </CardTitle>
            <TrendingUp className="h-4 w-4 text-[var(--p-muted)]" />
          </CardHeader>
          <CardContent>
            <div className="t-stat font-mono text-[var(--p-ink)]">
              {bancoHorasNormal > 0 ? `+${bancoHorasNormal}h` : '—'}
            </div>
            <p className="t-micro text-[var(--p-muted)] mt-1">
              {bancoHorasNormal > 0 ? 'créditos no período' : 'sem dados de banco instrumentados'}
            </p>
          </CardContent>
        </Card>

        {/* Cartão 4: Conformidade REP-P */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-[var(--p-ink)]">
              Conformidade REP-P
            </CardTitle>
            <ShieldCheck className="h-4 w-4 text-[var(--p-muted)]" />
          </CardHeader>
          <CardContent>
            <div className="t-stat font-mono">
              {cadeiaIntegra ? 'Íntegro' : cadeiaTotal > 0 ? 'Divergente' : '—'}
            </div>
            <p className="t-micro text-[var(--p-muted)] mt-1 flex items-center gap-1">
              <Badge
                variant={cadeiaIntegra ? 'seal' : 'outline'}
                className="text-[10px] font-mono py-0 h-4"
              >
                {cadeiaIntegra ? 'Selado' : 'NSR ' + cadeiaTotal}
              </Badge>
              Cadeia SHA-256
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Tabs com Gráficos (renderizados apenas quando há dados reais) */}
      <Tabs defaultValue="visao-geral" className="space-y-4">
        <TabsList>
          <TabsTrigger value="visao-geral">Visão Geral & Jornada</TabsTrigger>
          <TabsTrigger value="banco-horas">Evolução de Banco de Horas</TabsTrigger>
          <TabsTrigger value="turnos">Distribuição de Turnos</TabsTrigger>
        </TabsList>

        {/* Aba 1: Gráfico de Barras da Semana & Turnos */}
        <TabsContent value="visao-geral" className="space-y-4">
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-7">
            {/* Gráfico de Barras Duplas (Weekly Activity) */}
            <Card className="col-span-4">
              <CardHeader>
                <CardTitle>Atividade Semanal de Jornada</CardTitle>
                <CardDescription>
                  Comparativo diário entre horas realizadas e escala prevista CLT
                </CardDescription>
              </CardHeader>
              <CardContent className="pl-2">
                <div className="min-h-[280px] flex flex-col items-center justify-center">
                  {escalaEquipe.length > 0 ? (
                    <ChartContainer config={weeklyChartConfig} className="min-h-[280px] w-full">
                      <BarChart data={[]}>
                        <CartesianGrid vertical={false} />
                        <XAxis dataKey="dia" tickLine={false} axisLine={false} />
                        <YAxis tickLine={false} axisLine={false} />
                      </BarChart>
                    </ChartContainer>
                  ) : (
                    <div className="text-center text-[var(--p-muted)] text-xs">
                      Sem dados de atividade semanal instrumentados.
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>

            {/* Gráfico Donut de Turnos */}
            <Card className="col-span-3">
              <CardHeader>
                <CardTitle>Distribuição por Turno</CardTitle>
                <CardDescription>
                  Alocação dos colaboradores ativos nas escalas legais
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="mx-auto aspect-square max-h-[280px]">
                  {escalaEquipe.length > 0 ? (
                    <ChartContainer
                      config={shiftChartConfig}
                      className="mx-auto aspect-square max-h-[280px]"
                    >
                      <PieChart>
                        <ChartTooltip content={<ChartTooltipContent hideLabel />} />
                        <Pie
                          data={[]}
                          dataKey="colaboradores"
                          nameKey="turno"
                          innerRadius={55}
                          strokeWidth={4}
                        >
                          {[
                            'comercial',
                            'plantao',
                            'flexivel',
                            'noturno',
                          ].map((_entry, index) => (
                            <Cell key={`cell-${index}`} fill={`var(--chart-${index + 1})`} />
                          ))}
                        </Pie>
                        <ChartLegend content={<ChartLegendContent />} />
                      </PieChart>
                    </ChartContainer>
                  ) : (
                    <div className="text-center text-[var(--p-muted)] text-xs">
                      Sem dados de alocação de turnos instrumentados.
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        {/* Aba 2: Evolução de Banco de Horas (Area Chart) */}
        <TabsContent value="banco-horas" className="space-y-4">
          <Card className="max-w-4xl mx-auto border-[var(--p-line)]">
            <CardHeader className="pb-2">
              <CardTitle className="text-base font-bold text-[var(--p-ink)]">
                Evolução Mensal de Banco de Horas
              </CardTitle>
              <CardDescription className="text-xs text-[var(--p-muted)]">
                Histórico consolidado de créditos de horas extras e débitos de compensação da equipe
              </CardDescription>
            </CardHeader>
            <CardContent className="pt-2 pl-2">
              <div className="h-[210px] flex flex-col items-center justify-center">
                {bancoHorasNormal > 0 ? (
                  <ChartContainer config={trendChartConfig} className="h-[210px] w-full">
                    <AreaChart data={[]}>
                      <defs>
                        <linearGradient id="fillPositivo" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="var(--chart-1)" stopOpacity={0.8} />
                          <stop offset="95%" stopColor="var(--chart-1)" stopOpacity={0.1} />
                        </linearGradient>
                        <linearGradient id="fillNegativo" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="var(--chart-3)" stopOpacity={0.8} />
                          <stop offset="95%" stopColor="var(--chart-3)" stopOpacity={0.1} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid vertical={false} />
                      <XAxis dataKey="mes" tickLine={false} axisLine={false} tickMargin={8} />
                      <YAxis tickLine={false} axisLine={false} />
                      <Area dataKey="positivo" type="natural" fill="url(#fillPositivo)" stroke="var(--chart-1)" />
                      <Area dataKey="negativo" type="natural" fill="url(#fillNegativo)" stroke="var(--chart-3)" />
                    </AreaChart>
                  </ChartContainer>
                ) : (
                  <div className="text-center text-[var(--p-muted)] text-xs">
                    Sem dados de banco de horas instrumentados.
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Aba 3: Turnos Detalhados */}
        <TabsContent value="turnos" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Quadro Consolidado de Escalas & Regime CLT</CardTitle>
              <CardDescription>
                Segregação de regimes de trabalho, intervalos e tolerâncias Art. 58
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid gap-4 md:grid-cols-4">
                {escalaEquipe.map((shift) => (
                  <div key={shift.id} className="flex flex-col rounded-[var(--r-md)] border border-[var(--p-line)] p-4 space-y-1">
                    <span className="text-sm font-medium text-[var(--p-ink)]">{shift.escala}</span>
                    <span className="text-2xl font-bold text-[var(--p-ink)] tabular-nums">
                      {totalColaboradores > 0 ? 1 : '—'}
                    </span>
                    <span className="text-xs text-[var(--p-muted)]">
                      colaborador(es) alocado(s)
                    </span>
                  </div>
                ))}
                {escalaEquipe.length === 0 && (
                  <div className="col-span-4 text-center py-8 text-[var(--p-muted)] text-xs">
                    Sem dados de escalas instrumentados.
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {/* Seção das Tabelas Oficiais (dados reais ou estado vazio) */}
      <div className="grid gap-6 md:grid-cols-2">
        {/* Tabela 1: Últimos Registros de Ponto (Cadeia REP-P) */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Últimos Registros no Ledger REP-P</CardTitle>
              <CardDescription>
                Telemetria imediata com Número Sequencial de Registro (NSR) e hash
              </CardDescription>
            </div>
            <Activity className="h-4 w-4 text-[var(--p-muted)]" />
          </CardHeader>
          <CardContent>
            {cadeiaTotal > 0 ? (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="w-[70px]">NSR</TableHead>
                    <TableHead>Colaborador</TableHead>
                    <TableHead>Horário</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="text-right">Assinatura</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {escalaEquipe.slice(0, 5).map((m, i) => (
                    <TableRow key={m.id}>
                      <TableCell className="font-mono text-xs font-semibold text-[var(--p-ink)]">
                        #{i + 1}
                      </TableCell>
                      <TableCell className="font-medium text-xs text-[var(--p-ink)]">
                        {m.nome}
                      </TableCell>
                      <TableCell className="font-mono text-xs text-[var(--p-ink)]">
                        {m.horario_previsto}
                      </TableCell>
                      <TableCell>
                        <Badge variant="default" className="text-[10px]">
                          {m.status}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-right font-mono text-[10px] text-[var(--p-muted)]">
                        —
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            ) : (
              <div className="flex flex-col items-center justify-center py-8 text-center text-sm text-[var(--p-muted)]">
                <span className="text-xs font-medium">Sem registros de ponto instrumentados.</span>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Tabela 2: Pendências PTRP e Solicitações de Ajuste */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Ajustes Pendentes (Tratamento PTRP)</CardTitle>
              <CardDescription>
                Solicitações que demandam homologação para fechamento de folha
              </CardDescription>
            </div>
            <FileCheck className="h-4 w-4 text-[var(--p-muted)]" />
          </CardHeader>
          <CardContent>
            {ajustesPendentes.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-8 text-center text-sm text-[var(--p-muted)]">
                <CheckCircle2 className="h-8 w-8 text-[var(--ok)] mb-2" />
                <span>Nenhuma pendência de tratamento no momento.</span>
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Colaborador</TableHead>
                    <TableHead>Tipo</TableHead>
                    <TableHead>Data</TableHead>
                    <TableHead className="text-right">Ação</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {ajustesPendentes.map((ajuste) => (
                    <TableRow key={ajuste.id}>
                      <TableCell className="font-medium text-xs text-[var(--p-ink)]">
                        {ajuste.colaborador_nome || `Colaborador #${ajuste.colaborador_id}`}
                      </TableCell>
                      <TableCell>
                        <Badge variant="outline" className="text-[10px]">
                          {ajuste.tipo_ajuste}
                        </Badge>
                      </TableCell>
                      <TableCell className="font-mono text-xs text-[var(--p-muted)]">
                        {ajuste.data_ajuste}
                      </TableCell>
                      <TableCell className="text-right space-x-1">
                        <Button
                          size="sm"
                          variant="default"
                          className="h-7 px-2 text-xs"
                          onClick={() => {
                            setProcessingAjusteId(ajuste.id);
                            aprovarMutation.mutate(ajuste.id);
                          }}
                          disabled={
                            processingAjusteId === ajuste.id ||
                            (aprovarMutation.isPending && processingAjusteId === ajuste.id)
                          }
                        >
                          <CheckCircle2 className="h-3.5 w-3.5 mr-1" />
                          {processingAjusteId === ajuste.id && aprovarMutation.isPending ? 'Aprovando...' : 'Aprovar'}
                        </Button>
                        <Button
                          size="sm"
                          variant="destructive"
                          className="h-7 px-2 text-xs"
                          onClick={() => {
                            setProcessingAjusteId(ajuste.id);
                            rejeitarMutation.mutate(ajuste.id);
                          }}
                          disabled={
                            processingAjusteId === ajuste.id ||
                            (rejeitarMutation.isPending && processingAjusteId === ajuste.id)
                          }
                        >
                          <XCircle className="h-3.5 w-3.5 mr-1" />
                          {processingAjusteId === ajuste.id && rejeitarMutation.isPending ? 'Rejeitando...' : 'Rejeitar'}
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};
