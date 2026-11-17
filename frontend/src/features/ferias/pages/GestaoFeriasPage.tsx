import React, { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  AlertTriangle,
  Bell,
  CalendarDays,
  Check,
  Clock,
  Palmtree,
  Plus,
  ShieldAlert,
  Users,
  X,
} from 'lucide-react';
import { apiClient } from '@/core/api/client';

interface PeriodoAquisitivo {
  id: number;
  colaborador_id: number;
  colaborador_nome: string;
  colaborador_matricula: string;
  departamento: string;
  inicio_periodo: string;
  fim_periodo: string;
  data_limite_concessao: string;
  dias_direito: number;
  dias_gozados: number;
  dias_vendidos: number;
  saldo_efetivo: number;
  saldo_disponivel: number;
  dias_para_limite_concessao: number;
  alerta_nivel: string;
  alerta_dobro_clt: boolean;
  status: string;
}

interface SolicitacaoFerias {
  id: number;
  colaborador_id: number;
  colaborador_nome: string;
  colaborador_matricula: string;
  departamento: string;
  escala_tipo: string;
  periodo_aquisitivo_id: number;
  data_inicio: string;
  data_fim: string;
  dias_solicitados: number;
  abono_pecuniario: number;
  dias_abono: number;
  adiantamento_13: number;
  status: string;
  alerta_dobro_clt: number;
  justificativa_decisao: string | null;
}

interface FeriasOverviewResponse {
  periodos_aquisitivos: PeriodoAquisitivo[];
  solicitacoes: SolicitacaoFerias[];
  alertas_dobra: PeriodoAquisitivo[];
  totais: {
    solicitacoes_pendentes: number;
    aprovadas: number;
    alertas_dobra_clt: number;
  };
}

interface ColaboradorOpt {
  id: number;
  nome: string;
  matricula: string;
  departamento: string;
}

export const GestaoFeriasPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [statusFiltro, setStatusFiltro] = useState<string>('TODOS');
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [formColabId, setFormColabId] = useState<string>('');
  const [dataInicio, setDataInicio] = useState('');
  const [diasGozo, setDiasGozo] = useState<number>(15);
  const [abonoPecuniario, setAbonoPecuniario] = useState(false);
  const [diasAbono, setDiasAbono] = useState<number>(10);
  const [adiantamento13, setAdiantamento13] = useState(false);
  const [feedback, setFeedback] = useState<{ tipo: 'ok' | 'erro'; texto: string } | null>(null);

  const { data, isLoading, error } = useQuery<FeriasOverviewResponse>({
    queryKey: ['ferias-overview'],
    queryFn: () => apiClient<FeriasOverviewResponse>('/api/ferias/solicitacoes'),
  });

  const { data: colaboradores = [] } = useQuery<ColaboradorOpt[]>({
    queryKey: ['colaboradores-ferias-select'],
    queryFn: () => apiClient<ColaboradorOpt[]>('/api/colaboradores'),
  });

  const solicitarMutation = useMutation({
    mutationFn: () =>
      apiClient<{ mensagem: string }>('/api/ferias/solicitacoes', {
        method: 'POST',
        body: JSON.stringify({
          colaborador_id: formColabId ? Number(formColabId) : undefined,
          data_inicio: dataInicio,
          dias_solicitados: Number(diasGozo),
          abono_pecuniario: abonoPecuniario,
          dias_abono: abonoPecuniario ? Number(diasAbono) : 0,
          adiantamento_13: adiantamento13,
        }),
      }),
    onSuccess: (res) => {
      setIsModalOpen(false);
      setDataInicio('');
      setFeedback({ tipo: 'ok', texto: res.mensagem || 'Férias programadas com sucesso.' });
      queryClient.invalidateQueries({ queryKey: ['ferias-overview'] });
      queryClient.invalidateQueries({ queryKey: ['pendencias-lista'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const decidirMutation = useMutation({
    mutationFn: ({ id, acao }: { id: number; acao: 'APROVAR' | 'RECUSAR' }) =>
      apiClient<{ mensagem: string }>(`/api/ferias/solicitacoes/${id}/decidir`, {
        method: 'POST',
        body: JSON.stringify({ acao }),
      }),
    onSuccess: (res) => {
      setFeedback({ tipo: 'ok', texto: res.mensagem || 'Solicitação atualizada.' });
      queryClient.invalidateQueries({ queryKey: ['ferias-overview'] });
      queryClient.invalidateQueries({ queryKey: ['pendencias-lista'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const executarReguaMutation = useMutation({
    mutationFn: () =>
      apiClient<{
        processados: number;
        emails_enviados: number;
        ja_notificados: number;
        suprimidos_saldo_zerado: number;
        mensagem: string;
      }>('/api/ferias/notificacoes/executar-regua', {
        method: 'POST',
      }),
    onSuccess: (res) => {
      setFeedback({
        tipo: 'ok',
        texto: `Régua executada com sucesso! ${res.emails_enviados} e-mails enviados (${res.ja_notificados} já notificados anteriormente, ${res.suprimidos_saldo_zerado} suprimidos com saldo zerado).`,
      });
      queryClient.invalidateQueries({ queryKey: ['ferias-overview'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: `Erro ao disparar régua de notificações: ${err.message}` });
    },
  });

  const reguaBuckets = useMemo(() => {
    const list = data?.periodos_aquisitivos || [];
    let normal = 0;
    let media = 0;
    let urgente = 0;
    let critico = 0;

    list.forEach((p) => {
      if (p.saldo_disponivel <= 0) return;
      const d = p.dias_para_limite_concessao;
      if (d <= 30) critico++;
      else if (d <= 60) urgente++;
      else if (d <= 90) media++;
      else normal++;
    });

    return { normal, media, urgente, critico };
  }, [data]);

  const renderUrgencyBadge = (pa: PeriodoAquisitivo) => {
    if (pa.saldo_disponivel <= 0) {
      return (
        <Badge variant="outline" className="font-mono text-[10px] bg-slate-100 dark:bg-slate-800 text-slate-500 border-slate-300">
          Sem Saldo
        </Badge>
      );
    }
    const d = pa.dias_para_limite_concessao;
    if (d <= 30) {
      return (
        <Badge variant="outline" className="font-mono text-[10px] bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/30 flex items-center gap-1 w-fit">
          <ShieldAlert className="w-3 h-3" /> {d}d (Crítico / Dobra)
        </Badge>
      );
    }
    if (d <= 60) {
      return (
        <Badge variant="outline" className="font-mono text-[10px] bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/30 flex items-center gap-1 w-fit">
          <Clock className="w-3 h-3" /> {d}d (Urgente)
        </Badge>
      );
    }
    if (d <= 90) {
      return (
        <Badge variant="outline" className="font-mono text-[10px] bg-sky-500/10 text-sky-600 dark:text-sky-400 border-sky-500/30 flex items-center gap-1 w-fit">
          <Clock className="w-3 h-3" /> {d}d (Atenção 90d)
        </Badge>
      );
    }
    return (
      <Badge variant="outline" className="font-mono text-[10px] bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/30 flex items-center gap-1 w-fit">
        ✓ {d}d (Normal)
      </Badge>
    );
  };

  const solicitacoesFiltradas = useMemo(() => {
    const lista = data?.solicitacoes || [];
    if (statusFiltro === 'TODOS') return lista;
    return lista.filter((s) => s.status === statusFiltro);
  }, [data, statusFiltro]);

  const formatBr = (iso: string) => {
    const [a, m, d] = iso.slice(0, 10).split('-');
    return `${d}/${m}/${a}`;
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white font-display">
            Gestão de Férias CLT
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Programação fracionada (Arts. 129–145), abono pecuniário e controle preventivo de dobra concessiva.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => executarReguaMutation.mutate()}
            disabled={executarReguaMutation.isPending}
            className="px-4 py-2.5 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] hover:bg-slate-50 dark:hover:bg-[#131E33] text-slate-700 dark:text-slate-200 text-xs font-bold inline-flex items-center gap-1.5 shadow-sm cursor-pointer transition disabled:opacity-50"
          >
            <Bell className="w-4 h-4 text-[#0284C7]" />
            <span>{executarReguaMutation.isPending ? 'Disparando Régua...' : 'Disparar Notificações Automáticas'}</span>
          </button>
          <button
            type="button"
            onClick={() => {
              if (!formColabId && colaboradores.length > 0) {
                setFormColabId(String(colaboradores[0].id));
              }
              setIsModalOpen(true);
            }}
            className="px-4 py-2.5 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold inline-flex items-center gap-1.5 shadow-sm cursor-pointer transition"
          >
            <Plus className="w-4 h-4" />
            <span>Programar Férias</span>
          </button>
        </div>
      </div>

      {feedback && (
        <div
          className={`p-3.5 rounded-2xl text-xs font-semibold flex items-center justify-between border ${
            feedback.tipo === 'ok'
              ? 'bg-emerald-50 dark:bg-emerald-950/30 border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-300'
              : 'bg-rose-50 dark:bg-rose-950/30 border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300'
          }`}
        >
          <span>{feedback.texto}</span>
          <button type="button" onClick={() => setFeedback(null)} className="hover:underline cursor-pointer">
            Fechar
          </button>
        </div>
      )}

      {error && (
        <div className="p-4 rounded-2xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 text-rose-700 text-xs">
          Erro ao carregar gestão de férias: {(error as Error).message}
        </div>
      )}

      {/* KPIs */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card className="p-5 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
          <div className="text-[11px] font-mono uppercase text-slate-400 flex items-center justify-between">
            <span>Aguardando Decisão</span>
            <CalendarDays className="w-4 h-4 text-[#0284C7]" />
          </div>
          <div className="mt-2 text-2xl font-extrabold font-mono text-[#0284C7] dark:text-[#38BDF8]">
            {data?.totais.solicitacoes_pendentes ?? 0}
          </div>
        </Card>

        <Card className="p-5 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
          <div className="text-[11px] font-mono uppercase text-slate-400 flex items-center justify-between">
            <span>Férias Homologadas</span>
            <Palmtree className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="mt-2 text-2xl font-extrabold font-mono text-emerald-600 dark:text-emerald-400">
            {data?.totais.aprovadas ?? 0}
          </div>
        </Card>

        <Card className="p-5 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
          <div className="text-[11px] font-mono uppercase text-slate-400 flex items-center justify-between">
            <span>Alertas Dobra CLT Art. 137</span>
            <AlertTriangle className="w-4 h-4 text-rose-500" />
          </div>
          <div className="mt-2 text-2xl font-extrabold font-mono text-rose-600 dark:text-rose-400">
            {data?.totais.alertas_dobra_clt ?? 0}
          </div>
        </Card>
      </div>

      {/* Régua de Urgência & Prazos de Férias (FEAT-06 / FEAT-07) */}
      <Card className="p-5 rounded-3xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <Clock className="w-5 h-5 text-[#0284C7]" />
              <h2 className="text-base font-extrabold text-slate-900 dark:text-white">
                Régua de Urgência & Prazos Concessivos (CLT Art. 137)
              </h2>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              Monitoramento preventivo das janelas de concessão com disparo de lembretes em 90, 60 e 30 dias.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <div className="p-4 rounded-2xl border border-emerald-500/20 bg-emerald-500/5 space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-mono uppercase font-bold text-emerald-700 dark:text-emerald-400">Normal (&gt; 90d)</span>
              <span className="text-xs font-mono font-bold px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-700 dark:text-emerald-300">
                {reguaBuckets.normal}
              </span>
            </div>
            <div className="text-xs text-slate-600 dark:text-slate-300">
              Planejamento regular. Antecedência superior a 90 dias para início do período de gozo.
            </div>
          </div>

          <div className="p-4 rounded-2xl border border-sky-500/20 bg-sky-500/5 space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-mono uppercase font-bold text-sky-700 dark:text-sky-400">Média Urgência (61-90d)</span>
              <span className="text-xs font-mono font-bold px-2 py-0.5 rounded-full bg-sky-500/10 text-sky-700 dark:text-sky-300">
                {reguaBuckets.media}
              </span>
            </div>
            <div className="text-xs text-slate-600 dark:text-slate-300">
              Janela de 90 dias atingida. Lembrete preventivo ao colaborador e gestor imediato.
            </div>
          </div>

          <div className="p-4 rounded-2xl border border-amber-500/20 bg-amber-500/5 space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-mono uppercase font-bold text-amber-700 dark:text-amber-400">Urgente (31-60d)</span>
              <span className="text-xs font-mono font-bold px-2 py-0.5 rounded-full bg-amber-500/10 text-amber-700 dark:text-amber-300">
                {reguaBuckets.urgente}
              </span>
            </div>
            <div className="text-xs text-slate-600 dark:text-slate-300">
              Janela de 60 dias atingida. Programação compulsória recomendada para evitar passivo.
            </div>
          </div>

          <div className="p-4 rounded-2xl border border-rose-500/30 bg-rose-500/5 space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-mono uppercase font-bold text-rose-700 dark:text-rose-400">Crítico (≤ 30d / Dobra)</span>
              <span className="text-xs font-mono font-bold px-2 py-0.5 rounded-full bg-rose-500/10 text-rose-700 dark:text-rose-300">
                {reguaBuckets.critico}
              </span>
            </div>
            <div className="text-xs text-slate-600 dark:text-slate-300">
              Risco iminente de dobra de férias e penalidade trabalhista conforme Art. 137 da CLT.
            </div>
          </div>
        </div>
      </Card>

      {/* Alertas de Dobra CLT Art. 137 */}
      {data && data.alertas_dobra.length > 0 && (
        <Card className="p-5 rounded-3xl border-amber-300 dark:border-amber-800/70 bg-amber-50/70 dark:bg-amber-950/20 space-y-3">
          <div className="flex items-center gap-2 text-sm font-extrabold text-amber-900 dark:text-amber-300">
            <AlertTriangle className="w-4 h-4" />
            <span>Períodos Concessivos em Zona Crítica (Risco de Dobra CLT Art. 137)</span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {data.alertas_dobra.map((pa) => (
              <div
                key={pa.id}
                className="p-3.5 rounded-2xl bg-white dark:bg-[#0D1524] border border-amber-200 dark:border-[#1E2D44] flex items-center justify-between gap-3 text-xs"
              >
                <div>
                  <div className="font-bold text-slate-900 dark:text-white">
                    {pa.colaborador_nome} ({pa.colaborador_matricula})
                  </div>
                  <div className="font-mono text-[11px] text-slate-500">
                    Limite: {formatBr(pa.data_limite_concessao)} · Saldo: {pa.saldo_disponivel}d
                  </div>
                </div>
                <Badge variant="outline" className="font-mono text-[10px] border-rose-400 text-rose-600 dark:text-rose-300">
                  {pa.alerta_nivel}
                </Badge>
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Solicitações */}
      <Card className="p-5 rounded-3xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-base font-extrabold text-slate-900 dark:text-white">
            Programações & Aprovações da Equipe
          </h2>
          <div className="flex flex-wrap gap-1.5">
            {['TODOS', 'PENDENTE_GESTOR', 'APROVADA', 'RECUSADA'].map((st) => (
              <button
                key={st}
                type="button"
                onClick={() => setStatusFiltro(st)}
                className={`px-3 py-1.5 rounded-xl text-xs font-bold cursor-pointer transition ${
                  statusFiltro === st
                    ? 'bg-[#0284C7] text-white'
                    : 'bg-slate-100 dark:bg-[#131E33] text-slate-600 dark:text-slate-300'
                }`}
              >
                {st === 'TODOS' ? 'Todas' : st === 'PENDENTE_GESTOR' ? 'Pendentes' : st}
              </button>
            ))}
          </div>
        </div>

        {isLoading ? (
          <div className="py-10 text-center text-xs text-slate-400">Carregando programações de férias...</div>
        ) : solicitacoesFiltradas.length === 0 ? (
          <div className="py-10 text-center text-xs text-slate-400">
            Nenhuma solicitação de férias registrada neste filtro.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200 dark:border-[#1E2D44] text-[11px] font-mono uppercase text-slate-400">
                  <th className="py-2.5 px-3">Colaborador</th>
                  <th className="py-2.5 px-3">Período de Gozo</th>
                  <th className="py-2.5 px-3">Dias / Abono</th>
                  <th className="py-2.5 px-3">Status</th>
                  <th className="py-2.5 px-3 text-right">Decisão</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-[#1E2D44]">
                {solicitacoesFiltradas.map((sol) => (
                  <tr key={sol.id}>
                    <td className="py-3 px-3">
                      <div className="font-bold text-slate-900 dark:text-white">{sol.colaborador_nome}</div>
                      <div className="font-mono text-[11px] text-slate-400">
                        {sol.colaborador_matricula} · {sol.departamento}
                      </div>
                    </td>
                    <td className="py-3 px-3 font-mono font-semibold">
                      {formatBr(sol.data_inicio)} a {formatBr(sol.data_fim)}
                    </td>
                    <td className="py-3 px-3 font-mono">
                      <div>{sol.dias_solicitados}d gozo</div>
                      {sol.abono_pecuniario === 1 && (
                        <div className="text-[11px] text-[#0284C7] dark:text-[#38BDF8]">
                          + {sol.dias_abono}d abono pecuniário
                        </div>
                      )}
                    </td>
                    <td className="py-3 px-3">
                      <Badge variant="outline" className="font-mono text-[10px]">
                        {sol.status}
                      </Badge>
                    </td>
                    <td className="py-3 px-3 text-right space-x-2">
                      {sol.status === 'PENDENTE_GESTOR' && (
                        <>
                          <button
                            type="button"
                            onClick={() => decidirMutation.mutate({ id: sol.id, acao: 'APROVAR' })}
                            disabled={decidirMutation.isPending}
                            className="px-2.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-[11px] font-bold inline-flex items-center gap-1 cursor-pointer"
                          >
                            <Check className="w-3 h-3" /> Aprovar
                          </button>
                          <button
                            type="button"
                            onClick={() => decidirMutation.mutate({ id: sol.id, acao: 'RECUSAR' })}
                            disabled={decidirMutation.isPending}
                            className="px-2.5 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-700 text-white text-[11px] font-bold inline-flex items-center gap-1 cursor-pointer"
                          >
                            <X className="w-3 h-3" /> Recusar
                          </button>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Períodos Aquisitivos Consolidados */}
      <Card className="p-5 rounded-3xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] space-y-3">
        <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
          <Users className="w-4 h-4 text-[#0284C7]" />
          <span>Saldos de Períodos Aquisitivos</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="border-b border-slate-200 dark:border-[#1E2D44] text-[11px] font-mono uppercase text-slate-400">
                <th className="py-2 px-3">Colaborador</th>
                <th className="py-2 px-3">Ciclo Aquisitivo</th>
                <th className="py-2 px-3">Limite Concessivo</th>
                <th className="py-2 px-3">Régua de Urgência</th>
                <th className="py-2 px-3">Gozados / Vendidos</th>
                <th className="py-2 px-3">Saldo Disponível</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-[#1E2D44]">
              {(data?.periodos_aquisitivos || []).map((pa) => (
                <tr key={pa.id}>
                  <td className="py-2.5 px-3 font-semibold text-slate-900 dark:text-white">
                    {pa.colaborador_nome}
                  </td>
                  <td className="py-2.5 px-3 font-mono text-[11px]">
                    {formatBr(pa.inicio_periodo)} — {formatBr(pa.fim_periodo)}
                  </td>
                  <td className="py-2.5 px-3 font-mono text-[11px]">{formatBr(pa.data_limite_concessao)}</td>
                  <td className="py-2.5 px-3">
                    {renderUrgencyBadge(pa)}
                  </td>
                  <td className="py-2.5 px-3 font-mono">
                    {pa.dias_gozados}d gozo · {pa.dias_vendidos}d abono
                  </td>
                  <td className="py-2.5 px-3 font-mono font-bold text-[#0284C7] dark:text-[#38BDF8]">
                    {pa.saldo_disponivel}d / {pa.dias_direito}d
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Modal Programar Férias */}
      {isModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 backdrop-blur-sm p-4">
          <div className="w-full max-w-lg rounded-3xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-extrabold text-slate-900 dark:text-white">
                Programar Férias CLT
              </h3>
              <button
                type="button"
                onClick={() => setIsModalOpen(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:bg-slate-100 dark:hover:bg-[#131E33] cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Colaborador</label>
                <select
                  value={formColabId}
                  onChange={(e) => setFormColabId(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
                >
                  {colaboradores.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.nome} ({c.matricula})
                    </option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">
                    Data de Início
                  </label>
                  <input
                    type="date"
                    value={dataInicio}
                    onChange={(e) => setDataInicio(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 font-mono text-slate-900 dark:text-white"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">
                    Dias de Gozo (5 a 30)
                  </label>
                  <input
                    type="number"
                    min={5}
                    max={30}
                    value={diasGozo}
                    onChange={(e) => setDiasGozo(Number(e.target.value))}
                    className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 font-mono text-slate-900 dark:text-white"
                  />
                </div>
              </div>

              <div className="flex items-center justify-between pt-1">
                <label className="inline-flex items-center gap-2 font-semibold text-slate-700 dark:text-slate-300 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={abonoPecuniario}
                    onChange={(e) => setAbonoPecuniario(e.target.checked)}
                    className="rounded border-slate-300"
                  />
                  Vender Abono Pecuniário (até 1/3)
                </label>

                {abonoPecuniario && (
                  <input
                    type="number"
                    min={1}
                    max={10}
                    value={diasAbono}
                    onChange={(e) => setDiasAbono(Number(e.target.value))}
                    className="w-20 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-2.5 py-1.5 font-mono text-slate-900 dark:text-white"
                  />
                )}
              </div>

              <label className="inline-flex items-center gap-2 font-semibold text-slate-700 dark:text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={adiantamento13}
                  onChange={(e) => setAdiantamento13(e.target.checked)}
                  className="rounded border-slate-300"
                />
                Solicitar Adiantamento de 1ª Parcela do 13º Salário
              </label>

              <p className="text-[11px] text-slate-400">
                CLT Art. 134: Fracionamento em até 3 períodos (ao menos 1 &ge; 14 dias; nenhum &lt; 5 dias) e início vedado nos 2 dias que antecedem DSR ou feriados.
              </p>
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setIsModalOpen(false)}
                className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] text-xs font-semibold text-slate-600 dark:text-slate-300 cursor-pointer"
              >
                Cancelar
              </button>
              <button
                type="button"
                disabled={!dataInicio || solicitarMutation.isPending}
                onClick={() => solicitarMutation.mutate()}
                className="px-4 py-2 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold cursor-pointer disabled:opacity-40"
              >
                {solicitarMutation.isPending ? 'Validando CLT...' : 'Registrar Solicitação'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
