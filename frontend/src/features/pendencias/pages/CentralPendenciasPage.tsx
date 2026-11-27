import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  CheckSquare,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  ShieldCheck,
  Clock,
  Stethoscope,
  Calendar,
  Palmtree,
  RefreshCw,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react';
import { apiClient, ApiError } from '@/core/api/client';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { PageMasthead } from '@/components/cockpit/PageMasthead';
import { StatusChip } from '@/components/cockpit/StatusChip';
import { EmptyState } from '@/components/cockpit/EmptyState';
import { Skeleton } from '@/components/cockpit/Skeleton';

type PendenciaTipo = 'AJUSTE' | 'ATESTADO' | 'INCONSISTENCIA' | 'ESCALA' | 'FERIAS';

interface PendenciaItem {
  tipo: PendenciaTipo;
  id: number;
  colaborador_id: number;
  colaborador_nome: string;
  colaborador_matricula: string;
  departamento: string;
  cargo: string;
  titulo: string;
  descricao: string;
  data_referencia: string;
  status: string;
  sigilo_medico?: boolean;
  cid?: string | null;
  criado_em?: string;
  horario_novo?: string | null;
}

interface PendenciasResponse {
  totais: {
    total: number;
    AJUSTE: number;
    ATESTADO: number;
    INCONSISTENCIA: number;
    ESCALA: number;
    FERIAS?: number;
  };
  total_filtrado?: number;
  limit?: number;
  offset?: number;
  itens: PendenciaItem[];
}

interface BatchMutationResponse {
  sucesso: boolean;
  total_solicitados: number;
  total_sucesso: number;
  total_erros: number;
  erros: Array<{ erro: string }>;
}

const PAGE_SIZE = 20;

const TIPO_CONFIG: Record<PendenciaTipo, { label: string; badgeClass: string }> = {
  AJUSTE: {
    label: 'Ajuste',
    badgeClass: 'border-[var(--info)]/35 bg-[var(--info)]/10 text-[var(--info)]',
  },
  ATESTADO: {
    label: 'Atestado',
    badgeClass: 'border-[var(--ok)]/35 bg-[var(--ok)]/10 text-[var(--ok)]',
  },
  INCONSISTENCIA: {
    label: 'Inconsistência',
    badgeClass: 'border-[var(--warn)]/35 bg-[var(--warn)]/10 text-[var(--warn)]',
  },
  ESCALA: {
    label: 'Escala',
    badgeClass: 'border-[var(--p-line-strong)] bg-[var(--p-surface)] text-[var(--p-ink)]',
  },
  FERIAS: {
    label: 'Férias',
    badgeClass: 'border-[var(--p-accent)]/35 bg-[var(--p-accent)]/10 text-[var(--p-accent)]',
  },
};

const FILTRO_OPCOES: Array<{ id: 'TODOS' | PendenciaTipo; label: string }> = [
  { id: 'TODOS', label: 'Todas' },
  { id: 'AJUSTE', label: 'Ajustes' },
  { id: 'ATESTADO', label: 'Atestados' },
  { id: 'FERIAS', label: 'Férias' },
  { id: 'INCONSISTENCIA', label: 'Inconsistências' },
  { id: 'ESCALA', label: 'Escalas' },
];

function statusChipVariant(
  item: PendenciaItem
): 'ok' | 'warn' | 'danger' | 'info' | 'neutral' {
  const statusUpper = (item.status || '').toUpperCase();
  if (item.tipo === 'INCONSISTENCIA' || statusUpper === 'ABERTA') return 'warn';
  if (statusUpper === 'PENDENTE' || statusUpper === 'PENDENTE_GESTOR') return 'info';
  if (statusUpper === 'APROVADO' || statusUpper === 'RESOLVIDA') return 'ok';
  if (statusUpper === 'RECUSADO' || statusUpper === 'REJEITADO') return 'danger';
  return 'neutral';
}

export const CentralPendenciasPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [tipoFiltro, setTipoFiltro] = useState<'TODOS' | PendenciaTipo>('TODOS');
  const [page, setPage] = useState(0);
  const [selectedKeys, setSelectedKeys] = useState<string[]>([]);
  const [justificativaLote, setJustificativaLote] = useState('Aprovado via Central de Pendências');
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const [processingKey, setProcessingKey] = useState<string | null>(null);

  const handleFilterChange = (nextTipo: 'TODOS' | PendenciaTipo) => {
    setTipoFiltro(nextTipo);
    setPage(0);
    setSelectedKeys([]);
  };

  const { data, isLoading } = useQuery<PendenciasResponse>({
    queryKey: ['pendencias', tipoFiltro, page],
    queryFn: () => {
      const params = new URLSearchParams({
        limit: String(PAGE_SIZE),
        offset: String(page * PAGE_SIZE),
      });
      if (tipoFiltro !== 'TODOS') {
        params.set('tipo', tipoFiltro);
      }
      return apiClient<PendenciasResponse>(`/api/pendencias?${params.toString()}`);
    },
  });

  const batchMutation = useMutation({
    mutationFn: (payload: { acao: 'APROVAR' | 'RECUSAR'; itens: { tipo: string; id: number }[] }) =>
      apiClient<BatchMutationResponse>('/api/pendencias/aprovar-lote', {
        method: 'POST',
        body: JSON.stringify({
          acao: payload.acao,
          justificativa_decisao:
            justificativaLote || (payload.acao === 'APROVAR' ? 'Aprovado' : 'Recusado'),
          itens: payload.itens,
        }),
      }),
    onSuccess: (res) => {
      setSelectedKeys([]);
      queryClient.invalidateQueries({ queryKey: ['pendencias'] });
      queryClient.invalidateQueries({ queryKey: ['tratamento'] });
      if (res.total_erros > 0) {
        setFeedback({
          type: 'error',
          text: `${res.total_sucesso} processado(s), ${res.total_erros} com alerta: ${res.erros.map((e) => e.erro).join(' | ')}`,
        });
      } else {
        setFeedback({
          type: 'success',
          text: `${res.total_sucesso} pendência(s) processada(s) em lote com sucesso.`,
        });
      }
    },
    onError: (err: ApiError) => setFeedback({ type: 'error', text: err.message }),
  });

  const singleMutation = useMutation({
    mutationFn: (payload: { acao: 'APROVAR' | 'RECUSAR'; item: { tipo: string; id: number } }) =>
      apiClient<BatchMutationResponse>('/api/pendencias/aprovar-lote', {
        method: 'POST',
        body: JSON.stringify({
          acao: payload.acao,
          justificativa_decisao:
            payload.acao === 'APROVAR'
              ? 'Aprovação individual via Central de Pendências.'
              : 'Recusa individual via Central de Pendências.',
          itens: [payload.item],
        }),
      }),
    onSuccess: (res, variables) => {
      const k = `${variables.item.tipo}:${variables.item.id}`;
      // Remove somente o item processado se estivesse selecionado, preservando as demais seleções
      setSelectedKeys((prev) => prev.filter((x) => x !== k));
      queryClient.invalidateQueries({ queryKey: ['pendencias'] });
      queryClient.invalidateQueries({ queryKey: ['tratamento'] });
      if (res.total_erros > 0) {
        setFeedback({
          type: 'error',
          text: `Falha ao processar ${variables.item.tipo} #${variables.item.id}: ${res.erros.map((e) => e.erro).join(' | ')}`,
        });
      } else {
        setFeedback({
          type: 'success',
          text: `${variables.item.tipo} #${variables.item.id} ${variables.acao === 'APROVAR' ? 'aprovado(a)' : 'recusado(a)'} com sucesso.`,
        });
      }
    },
    onError: (err: ApiError) => setFeedback({ type: 'error', text: err.message }),
    onSettled: () => setProcessingKey(null),
  });

  const itemKey = (item: PendenciaItem) => `${item.tipo}:${item.id}`;
  const itens = data?.itens || [];
  const totalAberto = data?.totais.total ?? 0;
  const totalFiltrado = data?.total_filtrado ?? itens.length;
  const totalPages = Math.max(1, Math.ceil(totalFiltrado / PAGE_SIZE));
  const rangeStart = totalFiltrado === 0 ? 0 : page * PAGE_SIZE + 1;
  const rangeEnd = Math.min(totalFiltrado, page * PAGE_SIZE + itens.length);

  const toggleSelect = (item: PendenciaItem) => {
    const k = itemKey(item);
    setSelectedKeys((prev) => (prev.includes(k) ? prev.filter((x) => x !== k) : [...prev, k]));
  };

  const toggleAll = () => {
    if (itens.length === 0) return;
    if (selectedKeys.length === itens.length) {
      setSelectedKeys([]);
    } else {
      setSelectedKeys(itens.map(itemKey));
    }
  };

  const handleBatch = (acao: 'APROVAR' | 'RECUSAR') => {
    const chosen = itens
      .filter((it) => selectedKeys.includes(itemKey(it)))
      .map((it) => ({ tipo: it.tipo, id: it.id }));
    if (chosen.length === 0) return;
    batchMutation.mutate({ acao, itens: chosen });
  };

  const categoryCards: Array<{
    tipo: PendenciaTipo;
    label: string;
    count: number;
    icon: React.ReactNode;
  }> = [
    {
      tipo: 'AJUSTE',
      label: 'Ajustes de Ponto',
      count: data?.totais.AJUSTE ?? 0,
      icon: <Clock className="w-4 h-4 text-[var(--info)]" aria-hidden="true" />,
    },
    {
      tipo: 'ATESTADO',
      label: 'Atestados Médicos',
      count: data?.totais.ATESTADO ?? 0,
      icon: <Stethoscope className="w-4 h-4 text-[var(--ok)]" aria-hidden="true" />,
    },
    {
      tipo: 'FERIAS',
      label: 'Férias CLT',
      count: data?.totais.FERIAS ?? 0,
      icon: <Palmtree className="w-4 h-4 text-[var(--p-accent)]" aria-hidden="true" />,
    },
    {
      tipo: 'INCONSISTENCIA',
      label: 'Inconsistências',
      count: data?.totais.INCONSISTENCIA ?? 0,
      icon: <AlertTriangle className="w-4 h-4 text-[var(--warn)]" aria-hidden="true" />,
    },
    {
      tipo: 'ESCALA',
      label: 'Escalas & Permutas',
      count: data?.totais.ESCALA ?? 0,
      icon: <Calendar className="w-4 h-4 text-[var(--p-muted)]" aria-hidden="true" />,
    },
  ];

  const countByFiltro = (id: 'TODOS' | PendenciaTipo) => {
    if (id === 'TODOS') return totalAberto;
    return data?.totais[id] ?? 0;
  };

  return (
    <div id="view-central-pendencias" className="space-y-6">
      <PageMasthead
        eyebrow="Gestão & Pessoas · Fila Unificada PTRP"
        title="Central de Pendências"
        lead="Fila unificada de ajustes de ponto, atestados médicos (com sigilo LGPD Art. 11), férias, inconsistências e escalas."
        factLabel="em aberto no escopo"
        factValue={isLoading ? '—' : String(totalAberto)}
        action={
          selectedKeys.length > 0 ? (
            <Button
              type="button"
              disabled={batchMutation.isPending}
              onClick={() => handleBatch('APROVAR')}
            >
              <CheckCircle2 className="w-4 h-4" aria-hidden="true" />
              Aprovar selecionadas ({selectedKeys.length})
            </Button>
          ) : (
            <Button
              type="button"
              variant="outline"
              onClick={() => queryClient.invalidateQueries({ queryKey: ['pendencias'] })}
            >
              <RefreshCw className="w-4 h-4" aria-hidden="true" />
              Atualizar fila
            </Button>
          )
        }
        visual={
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 p-3 lg:p-0">
            {categoryCards.map((cat) => {
              const active = tipoFiltro === cat.tipo;
              return (
                <button
                  key={cat.tipo}
                  type="button"
                  aria-pressed={active}
                  onClick={() => handleFilterChange(active ? 'TODOS' : cat.tipo)}
                  className={`text-left p-3.5 rounded-[var(--r-md)] border transition-colors cursor-pointer ${
                    active
                      ? 'border-[var(--p-accent)] bg-[var(--p-surface)]'
                      : 'border-[var(--p-line)] bg-[var(--p-card)] hover:border-[var(--p-line-strong)]'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="t-micro uppercase text-[var(--p-muted)]">{cat.label}</span>
                    {cat.icon}
                  </div>
                  <div className="t-stat-sm text-[var(--p-ink)] mt-2">
                    {isLoading ? '—' : cat.count}
                  </div>
                </button>
              );
            })}
          </div>
        }
      />

      {feedback && (
        <div
          role="status"
          aria-live="polite"
          className={`p-4 rounded-[var(--r-lg)] border text-xs font-medium flex items-center justify-between gap-4 ${
            feedback.type === 'success'
              ? 'bg-[var(--ok)]/10 border-[var(--ok)]/30 text-[var(--ok)]'
              : 'bg-[var(--danger)]/10 border-[var(--danger)]/30 text-[var(--danger)]'
          }`}
        >
          <span>{feedback.text}</span>
          <button
            type="button"
            onClick={() => setFeedback(null)}
            className="t-micro uppercase hover:underline cursor-pointer shrink-0"
          >
            Fechar
          </button>
        </div>
      )}

      {/* Barra de Filtro & Ação em Lote */}
      <Card className="p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filtrar por categoria">
          {FILTRO_OPCOES.map((opt) => {
            const active = tipoFiltro === opt.id;
            return (
              <button
                key={opt.id}
                type="button"
                aria-pressed={active}
                onClick={() => handleFilterChange(opt.id)}
                className={`px-3.5 py-1.5 rounded-full text-xs font-medium transition-colors cursor-pointer inline-flex items-center gap-1.5 ${
                  active
                    ? 'bg-[var(--p-action)] text-[var(--p-action-ink)]'
                    : 'border border-[var(--p-line)] bg-[var(--p-surface)] text-[var(--p-muted)] hover:text-[var(--p-ink)] hover:border-[var(--p-line-strong)]'
                }`}
              >
                <span>{opt.label}</span>
                <span className="t-mono text-[11px] opacity-80">{countByFiltro(opt.id)}</span>
              </button>
            );
          })}
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <Input
            value={justificativaLote}
            onChange={(e) => setJustificativaLote(e.target.value)}
            placeholder="Despacho para decisão em lote..."
            aria-label="Despacho para decisão em lote"
            className="h-9 min-w-[220px] flex-1 lg:w-[260px]"
          />
          <Button
            type="button"
            size="sm"
            variant="default"
            disabled={selectedKeys.length === 0 || batchMutation.isPending}
            onClick={() => handleBatch('APROVAR')}
          >
            <CheckCircle2 className="w-3.5 h-3.5" aria-hidden="true" />
            Aprovar ({selectedKeys.length})
          </Button>
          <Button
            type="button"
            size="sm"
            variant="destructive"
            disabled={selectedKeys.length === 0 || batchMutation.isPending}
            onClick={() => handleBatch('RECUSAR')}
          >
            <XCircle className="w-3.5 h-3.5" aria-hidden="true" />
            Recusar
          </Button>
        </div>
      </Card>

      {/* Lista de Pendências */}
      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-[var(--p-line)] t-micro uppercase text-[var(--p-muted)] bg-[var(--p-surface)]">
                <th className="py-3.5 px-4 w-10">
                  <button
                    type="button"
                    onClick={toggleAll}
                    className="cursor-pointer text-[var(--p-muted)] hover:text-[var(--p-ink)] transition-colors"
                    title="Selecionar todos"
                    aria-label="Selecionar todos os itens visíveis"
                  >
                    <CheckSquare className="w-4 h-4" aria-hidden="true" />
                  </button>
                </th>
                <th className="py-3.5 px-4">Tipo</th>
                <th className="py-3.5 px-4">Colaborador</th>
                <th className="py-3.5 px-4">Ocorrência &amp; Trilha</th>
                <th className="py-3.5 px-4">Status</th>
                <th className="py-3.5 px-4">Data Ref.</th>
                <th className="py-3.5 px-4 text-right">Decisão Rápida</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--p-line)] text-xs">
              {isLoading ? (
                <>
                  <tr>
                    <td colSpan={7} className="sr-only">
                      Consolidando pendências da equipe...
                    </td>
                  </tr>
                  {[0, 1, 2].map((row) => (
                    <tr key={row}>
                      <td className="py-4 px-4">
                        <Skeleton className="h-4 w-4" />
                      </td>
                      <td className="py-4 px-4">
                        <Skeleton className="h-5 w-20" />
                      </td>
                      <td className="py-4 px-4 space-y-1.5">
                        <Skeleton className="h-4 w-36" />
                        <Skeleton className="h-3 w-24" />
                      </td>
                      <td className="py-4 px-4 space-y-1.5">
                        <Skeleton className="h-4 w-56" />
                        <Skeleton className="h-3 w-40" />
                      </td>
                      <td className="py-4 px-4">
                        <Skeleton className="h-5 w-20" />
                      </td>
                      <td className="py-4 px-4">
                        <Skeleton className="h-4 w-20" />
                      </td>
                      <td className="py-4 px-4 text-right">
                        <div className="inline-flex gap-1.5">
                          <Skeleton className="h-8 w-16 rounded-full" />
                          <Skeleton className="h-8 w-16 rounded-full" />
                        </div>
                      </td>
                    </tr>
                  ))}
                </>
              ) : itens.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-6">
                    <EmptyState
                      title="Fila em dia"
                      description="Nenhuma pendência aguardando tratamento nesta fila."
                      action={
                        tipoFiltro !== 'TODOS' ? (
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={() => handleFilterChange('TODOS')}
                          >
                            Ver todas as categorias
                          </Button>
                        ) : undefined
                      }
                    />
                  </td>
                </tr>
              ) : (
                itens.map((item) => {
                  const k = itemKey(item);
                  const checked = selectedKeys.includes(k);
                  const isThisProcessing = processingKey === k;
                  const isAnyBatchPending = batchMutation.isPending;
                  const tipoCfg = TIPO_CONFIG[item.tipo];
                  return (
                    <tr
                      key={k}
                      className="hover:bg-[var(--p-surface)]/70 transition-colors"
                    >
                      <td className="py-3.5 px-4">
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => toggleSelect(item)}
                          aria-label={`Selecionar ${item.titulo} de ${item.colaborador_nome}`}
                          className="cursor-pointer accent-[var(--p-accent)]"
                        />
                      </td>
                      <td className="py-3.5 px-4">
                        <div className="flex flex-col items-start gap-1">
                          <Badge
                            variant="outline"
                            className={`text-[10px] ${tipoCfg?.badgeClass || ''}`}
                          >
                            {tipoCfg?.label || item.tipo}
                          </Badge>
                          <span className="t-micro text-[var(--p-muted)]">#{item.id}</span>
                        </div>
                      </td>
                      <td className="py-3.5 px-4">
                        <div className="font-medium text-[var(--p-ink)]">
                          {item.colaborador_nome}
                        </div>
                        <div className="t-micro text-[var(--p-muted)]">
                          {item.colaborador_matricula} • {item.departamento}
                          {item.cargo ? ` • ${item.cargo}` : ''}
                        </div>
                      </td>
                      <td className="py-3.5 px-4">
                        <div className="font-medium text-[var(--p-ink)]">{item.titulo}</div>
                        <div className="text-xs text-[var(--p-muted)] mt-0.5">
                          {item.descricao}
                        </div>
                        {item.horario_novo && (
                          <div className="t-micro text-[var(--p-muted)] mt-1">
                            Horário solicitado: <span className="t-mono text-[var(--p-ink)]">{item.horario_novo}</span>
                          </div>
                        )}
                        {item.tipo === 'ATESTADO' && item.sigilo_medico && (
                          <div className="t-micro text-[var(--ok)] flex items-center gap-1 mt-1">
                            <ShieldCheck className="w-3 h-3 shrink-0" aria-hidden="true" />
                            <span>CID e anexo sob sigilo médico (LGPD Art. 11)</span>
                          </div>
                        )}
                        {item.tipo === 'ATESTADO' && !item.sigilo_medico && item.cid && (
                          <div className="t-micro text-[var(--p-muted)] mt-1">
                            CID: {item.cid}
                          </div>
                        )}
                      </td>
                      <td className="py-3.5 px-4">
                        <StatusChip
                          variant={statusChipVariant(item)}
                          label={(item.status || 'PENDENTE').replace(/_/g, ' ')}
                        />
                      </td>
                      <td className="py-3.5 px-4 t-mono text-xs text-[var(--p-ink)]">
                        {item.data_referencia || '—'}
                      </td>
                      <td className="py-3.5 px-4 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <Button
                            type="button"
                            size="sm"
                            variant="default"
                            className="h-8 px-3 text-xs"
                            disabled={isThisProcessing || isAnyBatchPending}
                            onClick={() => {
                              setProcessingKey(k);
                              singleMutation.mutate({
                                acao: 'APROVAR',
                                item: { tipo: item.tipo, id: item.id },
                              });
                            }}
                          >
                            {isThisProcessing && singleMutation.variables?.acao === 'APROVAR'
                              ? 'Aprovando...'
                              : 'Aprovar'}
                          </Button>
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            className="h-8 px-3 text-xs border-[var(--danger)]/40 text-[var(--danger)] hover:bg-[var(--danger)] hover:text-white dark:hover:text-[#0E100D]"
                            disabled={isThisProcessing || isAnyBatchPending}
                            onClick={() => {
                              setProcessingKey(k);
                              singleMutation.mutate({
                                acao: 'RECUSAR',
                                item: { tipo: item.tipo, id: item.id },
                              });
                            }}
                          >
                            {isThisProcessing && singleMutation.variables?.acao === 'RECUSAR'
                              ? 'Recusando...'
                              : 'Recusar'}
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        {totalFiltrado > PAGE_SIZE && (
          <div className="flex flex-col sm:flex-row items-center justify-between gap-3 px-4 py-3 border-t border-[var(--p-line)] bg-[var(--p-surface)]">
            <span className="t-micro text-[var(--p-muted)]">
              Mostrando {rangeStart}–{rangeEnd} de {totalFiltrado}
            </span>
            <div className="flex items-center gap-2">
              <Button
                type="button"
                size="sm"
                variant="outline"
                className="h-8 px-3 text-xs"
                disabled={page === 0 || isLoading}
                onClick={() => {
                  setPage((p) => Math.max(0, p - 1));
                  setSelectedKeys([]);
                }}
              >
                <ChevronLeft className="w-3.5 h-3.5" aria-hidden="true" />
                Anterior
              </Button>
              <span className="t-micro text-[var(--p-ink)] px-1">
                {page + 1} / {totalPages}
              </span>
              <Button
                type="button"
                size="sm"
                variant="outline"
                className="h-8 px-3 text-xs"
                disabled={page + 1 >= totalPages || isLoading}
                onClick={() => {
                  setPage((p) => p + 1);
                  setSelectedKeys([]);
                }}
              >
                Próxima
                <ChevronRight className="w-3.5 h-3.5" aria-hidden="true" />
              </Button>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
};
