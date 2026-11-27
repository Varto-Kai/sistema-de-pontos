import React, { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import {
  AlertTriangle,
  Check,
  Plus,
  Users,
  X,
} from 'lucide-react';
import { apiClient } from '@/core/api/client';
import { PageMasthead } from '@/components/cockpit/PageMasthead';
import { StatusChip } from '@/components/cockpit/StatusChip';
import { EmptyState } from '@/components/cockpit/EmptyState';
import { Skeleton } from '@/components/cockpit/Skeleton';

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

  const solicitacoesFiltradas = useMemo(() => {
    const lista = data?.solicitacoes || [];
    if (statusFiltro === 'TODOS') return lista;
    return lista.filter((s) => s.status === statusFiltro);
  }, [data, statusFiltro]);

  const formatBr = (iso: string) => {
    const [a, m, d] = iso.slice(0, 10).split('-');
    return `${d}/${m}/${a}`;
  };

  const inputClass =
    'w-full rounded-[var(--r-md)] border border-[var(--p-line)] bg-[var(--p-surface)] px-3 py-2 text-xs text-[var(--p-ink)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]';

  const mastheadVisual = (
    <div className="p-4 space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-[var(--p-line)]">
        <span className="t-label text-[var(--p-muted)]">Painel de Férias CLT</span>
        <StatusChip
          variant={(data?.totais.alertas_dobra_clt ?? 0) > 0 ? 'danger' : 'ok'}
          label={
            (data?.totais.alertas_dobra_clt ?? 0) > 0
              ? `${data?.totais.alertas_dobra_clt} alertas dobra`
              : 'Sem risco de dobra'
          }
        />
      </div>
      <div className="grid grid-cols-3 gap-3">
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Pendentes</span>
          <span className="t-stat-sm font-mono text-[var(--info)]">
            {data?.totais.solicitacoes_pendentes ?? 0}
          </span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Homologadas</span>
          <span className="t-stat-sm font-mono text-[var(--ok)]">
            {data?.totais.aprovadas ?? 0}
          </span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Alertas Art. 137</span>
          <span className="t-stat-sm font-mono text-[var(--danger)]">
            {data?.totais.alertas_dobra_clt ?? 0}
          </span>
        </div>
      </div>
    </div>
  );

  return (
    <div className="space-y-8">
      <PageMasthead
        eyebrow="Férias & Concessão · CLT Arts. 129–145"
        title="Gestão de Férias CLT"
        lead="Programação fracionada, abono pecuniário e controle preventivo de dobra concessiva."
        factLabel="solicitações aguardando decisão"
        factValue={data?.totais.solicitacoes_pendentes ?? 0}
        action={
          <Button
            type="button"
            size="sm"
            onClick={() => {
              if (!formColabId && colaboradores.length > 0) {
                setFormColabId(String(colaboradores[0].id));
              }
              setIsModalOpen(true);
            }}
          >
            <Plus className="w-4 h-4 mr-1.5" />
            Programar Férias
          </Button>
        }
        visual={mastheadVisual}
      />

      {feedback && (
        <div
          className={`p-3.5 rounded-[var(--r-lg)] text-xs font-medium flex items-center justify-between border ${
            feedback.tipo === 'ok'
              ? 'bg-[var(--ok)]/10 border-[var(--ok)]/35 text-[var(--ok)]'
              : 'bg-[var(--danger)]/10 border-[var(--danger)]/35 text-[var(--danger)]'
          }`}
        >
          <span>{feedback.texto}</span>
          <button type="button" onClick={() => setFeedback(null)} className="hover:underline cursor-pointer">
            Fechar
          </button>
        </div>
      )}

      {error && (
        <div className="p-4 rounded-[var(--r-lg)] bg-[var(--danger)]/10 border border-[var(--danger)]/35 text-[var(--danger)] text-xs">
          Erro ao carregar gestão de férias: {(error as Error).message}
        </div>
      )}

      {data && data.alertas_dobra.length > 0 && (
        <Card className="p-5 rounded-[var(--r-xl)] border-[var(--warn)]/45 bg-[var(--warn)]/10 space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-[var(--warn)]">
            <AlertTriangle className="w-4 h-4" />
            <span>Períodos Concessivos em Zona Crítica (Risco de Dobra CLT Art. 137)</span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {data.alertas_dobra.map((pa) => (
              <div
                key={pa.id}
                className="p-3.5 rounded-[var(--r-lg)] bg-[var(--p-card)] border border-[var(--p-line)] flex items-center justify-between gap-3 text-xs"
              >
                <div>
                  <div className="font-semibold text-[var(--p-ink)]">
                    {pa.colaborador_nome} ({pa.colaborador_matricula})
                  </div>
                  <div className="t-micro text-[var(--p-muted)]">
                    Limite: {formatBr(pa.data_limite_concessao)} · Saldo: {pa.saldo_disponivel}d
                  </div>
                </div>
                <StatusChip variant="danger" label={pa.alerta_nivel} />
              </div>
            ))}
          </div>
        </Card>
      )}

      <Card className="p-5 rounded-[var(--r-xl)] border-[var(--p-line)] bg-[var(--p-card)] space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="t-h3 text-[var(--p-ink)]">Programações &amp; Aprovações da Equipe</h2>
          <div className="flex flex-wrap gap-1.5">
            {['TODOS', 'PENDENTE_GESTOR', 'APROVADA', 'RECUSADA'].map((st) => (
              <button
                key={st}
                type="button"
                onClick={() => setStatusFiltro(st)}
                className={`px-3 py-1.5 rounded-[var(--r-btn)] text-xs font-medium border cursor-pointer transition-colors ${
                  statusFiltro === st
                    ? 'bg-[var(--p-action)] text-[var(--p-action-ink)] border-[var(--p-action)]'
                    : 'bg-[var(--p-surface)] border-[var(--p-line)] text-[var(--p-muted)] hover:text-[var(--p-ink)]'
                }`}
              >
                {st === 'TODOS' ? 'Todas' : st === 'PENDENTE_GESTOR' ? 'Pendentes' : st}
              </button>
            ))}
          </div>
        </div>

        {isLoading ? (
          <div className="space-y-2 py-4">
            <Skeleton className="h-12" />
            <Skeleton className="h-12" />
          </div>
        ) : solicitacoesFiltradas.length === 0 ? (
          <EmptyState
            title="Sem solicitações de férias"
            description="Nenhuma solicitação de férias registrada neste filtro."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-[var(--p-line)] t-label text-[var(--p-muted)]">
                  <th className="py-2.5 px-3 font-medium">Colaborador</th>
                  <th className="py-2.5 px-3 font-medium">Período de Gozo</th>
                  <th className="py-2.5 px-3 font-medium">Dias / Abono</th>
                  <th className="py-2.5 px-3 font-medium">Status</th>
                  <th className="py-2.5 px-3 text-right font-medium">Decisão</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--p-line)]">
                {solicitacoesFiltradas.map((sol) => (
                  <tr key={sol.id} className="hover:bg-[var(--p-surface)] transition-colors">
                    <td className="py-3 px-3">
                      <div className="font-semibold text-[var(--p-ink)]">
                        {sol.colaborador_nome}
                      </div>
                      <div className="t-micro text-[var(--p-muted)]">
                        {sol.colaborador_matricula} · {sol.departamento}
                      </div>
                    </td>
                    <td className="py-3 px-3 t-mono font-medium text-[var(--p-ink)]">
                      {formatBr(sol.data_inicio)} a {formatBr(sol.data_fim)}
                    </td>
                    <td className="py-3 px-3 t-mono text-[var(--p-ink)]">
                      <div>{sol.dias_solicitados}d gozo</div>
                      {sol.abono_pecuniario === 1 && (
                        <div className="t-micro text-[var(--p-accent)]">
                          + {sol.dias_abono}d abono pecuniário
                        </div>
                      )}
                    </td>
                    <td className="py-3 px-3">
                      <StatusChip
                        variant={
                          sol.status === 'APROVADA'
                            ? 'ok'
                            : sol.status === 'RECUSADA'
                            ? 'danger'
                            : 'warn'
                        }
                        label={sol.status}
                      />
                    </td>
                    <td className="py-3 px-3 text-right space-x-2">
                      {sol.status === 'PENDENTE_GESTOR' && (
                        <div className="inline-flex items-center gap-2">
                          <Button
                            type="button"
                            size="sm"
                            onClick={() => decidirMutation.mutate({ id: sol.id, acao: 'APROVAR' })}
                            disabled={decidirMutation.isPending}
                          >
                            <Check className="w-3 h-3 mr-1" /> Aprovar
                          </Button>
                          <Button
                            type="button"
                            variant="destructive"
                            size="sm"
                            onClick={() => decidirMutation.mutate({ id: sol.id, acao: 'RECUSAR' })}
                            disabled={decidirMutation.isPending}
                          >
                            <X className="w-3 h-3 mr-1" /> Recusar
                          </Button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Card className="p-5 rounded-[var(--r-xl)] border-[var(--p-line)] bg-[var(--p-card)] space-y-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-[var(--p-ink)]">
          <Users className="w-4 h-4 text-[var(--p-accent)]" />
          <span>Saldos de Períodos Aquisitivos</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="border-b border-[var(--p-line)] t-label text-[var(--p-muted)]">
                <th className="py-2 px-3 font-medium">Colaborador</th>
                <th className="py-2 px-3 font-medium">Ciclo Aquisitivo</th>
                <th className="py-2 px-3 font-medium">Limite Concessivo</th>
                <th className="py-2 px-3 font-medium">Gozados / Vendidos</th>
                <th className="py-2 px-3 font-medium">Saldo Disponível</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--p-line)]">
              {(data?.periodos_aquisitivos || []).map((pa) => (
                <tr key={pa.id} className="hover:bg-[var(--p-surface)] transition-colors">
                  <td className="py-2.5 px-3 font-semibold text-[var(--p-ink)]">
                    {pa.colaborador_nome}
                  </td>
                  <td className="py-2.5 px-3 t-micro text-[var(--p-muted)]">
                    {formatBr(pa.inicio_periodo)} — {formatBr(pa.fim_periodo)}
                  </td>
                  <td className="py-2.5 px-3 t-micro text-[var(--p-muted)]">
                    {formatBr(pa.data_limite_concessao)}
                  </td>
                  <td className="py-2.5 px-3 t-mono text-[var(--p-ink)]">
                    {pa.dias_gozados}d gozo · {pa.dias_vendidos}d abono
                  </td>
                  <td className="py-2.5 px-3 t-mono font-semibold text-[var(--p-accent)]">
                    {pa.saldo_disponivel}d / {pa.dias_direito}d
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {isModalOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-[var(--p-ink)]/60 backdrop-blur-xs p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="w-full max-w-lg rounded-[var(--r-xl)] border border-[var(--p-line)] bg-[var(--p-card)] p-6 shadow-[var(--shadow-float)] space-y-4 text-[var(--p-ink)]">
            <div className="flex items-center justify-between">
              <h3 className="t-h3 text-[var(--p-ink)]">Programar Férias CLT</h3>
              <button
                type="button"
                onClick={() => setIsModalOpen(false)}
                aria-label="Fechar"
                className="p-1.5 rounded-[var(--r-sm)] text-[var(--p-muted)] hover:bg-[var(--p-surface)] cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Colaborador</label>
                <select
                  value={formColabId}
                  onChange={(e) => setFormColabId(e.target.value)}
                  className={inputClass}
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
                  <label className="block t-micro text-[var(--p-muted)] mb-1">Data de Início</label>
                  <input
                    type="date"
                    value={dataInicio}
                    onChange={(e) => setDataInicio(e.target.value)}
                    className={`${inputClass} t-mono`}
                  />
                </div>
                <div>
                  <label className="block t-micro text-[var(--p-muted)] mb-1">
                    Dias de Gozo (5 a 30)
                  </label>
                  <input
                    type="number"
                    min={5}
                    max={30}
                    value={diasGozo}
                    onChange={(e) => setDiasGozo(Number(e.target.value))}
                    className={`${inputClass} t-mono`}
                  />
                </div>
              </div>

              <div className="flex items-center justify-between pt-1">
                <label className="inline-flex items-center gap-2 font-medium text-[var(--p-ink)] cursor-pointer">
                  <input
                    type="checkbox"
                    checked={abonoPecuniario}
                    onChange={(e) => setAbonoPecuniario(e.target.checked)}
                    className="rounded border-[var(--p-line-strong)] accent-[var(--p-accent)]"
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
                    className="w-20 rounded-[var(--r-md)] border border-[var(--p-line)] bg-[var(--p-surface)] px-2.5 py-1.5 t-mono text-[var(--p-ink)]"
                  />
                )}
              </div>

              <label className="inline-flex items-center gap-2 font-medium text-[var(--p-ink)] cursor-pointer">
                <input
                  type="checkbox"
                  checked={adiantamento13}
                  onChange={(e) => setAdiantamento13(e.target.checked)}
                  className="rounded border-[var(--p-line-strong)] accent-[var(--p-accent)]"
                />
                Solicitar Adiantamento de 1ª Parcela do 13º Salário
              </label>

              <p className="t-micro text-[var(--p-muted)]">
                CLT Art. 134: Fracionamento em até 3 períodos (ao menos 1 &ge; 14 dias; nenhum &lt; 5 dias) e início vedado nos 2 dias que antecedem DSR ou feriados.
              </p>
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <Button type="button" variant="outline" size="sm" onClick={() => setIsModalOpen(false)}>
                Cancelar
              </Button>
              <Button
                type="button"
                size="sm"
                disabled={!dataInicio || solicitarMutation.isPending}
                onClick={() => solicitarMutation.mutate()}
              >
                {solicitarMutation.isPending ? 'Validando CLT...' : 'Registrar Solicitação'}
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
