import React, { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  BellRing,
  Calendar,
  FileSignature,
  RefreshCw,
} from 'lucide-react';
import { apiClient } from '@/core/api/client';
import { PageMasthead } from '@/components/cockpit/PageMasthead';
import { StatusChip } from '@/components/cockpit/StatusChip';
import { SealMark } from '@/components/cockpit/SealMark';
import { HashCopy } from '@/components/cockpit/HashCopy';
import { EmptyState } from '@/components/cockpit/EmptyState';
import { Skeleton } from '@/components/cockpit/Skeleton';

interface AssinaturaItem {
  colaborador_id: number;
  nome: string;
  matricula: string;
  cargo: string;
  departamento: string;
  email: string | null;
  versao: number;
  total_versoes: number;
  espelho_status: string;
  status_assinatura: string;
  assinado_colaborador: boolean;
  data_assinatura: string | null;
  hash_integridade_espelho: string | null;
  assinado_gestor: boolean;
  data_assinatura_gestor: string | null;
  hash_contra_assinatura: string | null;
  motivo_contestacao: string | null;
}

interface PainelAssinaturasResponse {
  mes_ano: string;
  competencia_status: string;
  indicadores: {
    total: number;
    assinados_colaborador: number;
    homologados: number;
    aguardando_gestor: number;
    aguardando_colaborador: number;
    contestados: number;
    percentual_adesao: number;
  };
  itens: AssinaturaItem[];
}

const STATUS_MAP: Record<
  string,
  { label: string; variant: 'ok' | 'info' | 'warn' | 'danger' | 'neutral' }
> = {
  HOMOLOGADO: { label: 'Homologado (2/2)', variant: 'ok' },
  AGUARDANDO_GESTOR: { label: 'Aguardando Gestor (1/2)', variant: 'info' },
  AGUARDANDO_COLABORADOR: { label: 'Aguardando Colaborador', variant: 'warn' },
  CONTESTADO: { label: 'Contestado', variant: 'danger' },
  AGUARDANDO_FECHAMENTO: { label: 'Competência Aberta', variant: 'neutral' },
};

export const PainelAssinaturasPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [mesAno, setMesAno] = useState('2026-11');
  const [filtroStatus, setFiltroStatus] = useState<string>('TODOS');
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [feedback, setFeedback] = useState<{ tipo: 'ok' | 'erro'; texto: string } | null>(null);

  const { data: painel, isLoading, error } = useQuery<PainelAssinaturasResponse>({
    queryKey: ['painel-assinaturas', mesAno],
    queryFn: () => apiClient<PainelAssinaturasResponse>(`/api/assinaturas/painel/${mesAno}`),
  });

  const contraAssinarLoteMutation = useMutation({
    mutationFn: (colaborador_ids: number[]) =>
      apiClient<{ mensagem: string }>('/api/assinaturas/gestor/contra-assinar-lote', {
        method: 'POST',
        body: JSON.stringify({ mes_ano: mesAno, colaborador_ids }),
      }),
    onSuccess: (res) => {
      setSelectedIds([]);
      setFeedback({ tipo: 'ok', texto: res.mensagem || 'Contra-assinatura concluída com sucesso.' });
      queryClient.invalidateQueries({ queryKey: ['painel-assinaturas', mesAno] });
      queryClient.invalidateQueries({ queryKey: ['tratamento-mes'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const retificarMutation = useMutation({
    mutationFn: (colaborador_id: number) =>
      apiClient<{ mensagem: string }>('/api/espelho/retificar', {
        method: 'POST',
        body: JSON.stringify({ colaborador_id, mes_ano: mesAno }),
      }),
    onSuccess: (res) => {
      setFeedback({ tipo: 'ok', texto: res.mensagem || 'Nova versão retificada emitida.' });
      queryClient.invalidateQueries({ queryKey: ['painel-assinaturas', mesAno] });
      queryClient.invalidateQueries({ queryKey: ['tratamento-mes'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const lembretesMutation = useMutation({
    mutationFn: () =>
      apiClient<{ mensagem: string }>(`/api/assinaturas/lembretes/${mesAno}`, {
        method: 'POST',
      }),
    onSuccess: (res) => {
      setFeedback({ tipo: 'ok', texto: res.mensagem || 'Lembretes disparados.' });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const itensFiltrados = useMemo(() => {
    const lista = painel?.itens || [];
    if (filtroStatus === 'TODOS') return lista;
    return lista.filter((item) => item.status_assinatura === filtroStatus);
  }, [painel, filtroStatus]);

  const elegiveisLote = useMemo(
    () => itensFiltrados.filter((item) => item.status_assinatura === 'AGUARDANDO_GESTOR'),
    [itensFiltrados]
  );

  const toggleSelect = (cid: number) => {
    setSelectedIds((prev) =>
      prev.includes(cid) ? prev.filter((id) => id !== cid) : [...prev, cid]
    );
  };

  const toggleSelectAllEligible = () => {
    if (elegiveisLote.length === 0) return;
    const allSelected = elegiveisLote.every((item) => selectedIds.includes(item.colaborador_id));
    if (allSelected) {
      setSelectedIds([]);
    } else {
      setSelectedIds(elegiveisLote.map((item) => item.colaborador_id));
    }
  };

  const ind = painel?.indicadores;

  const mastheadVisual = (
    <div className="p-4 space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-[var(--p-line)]">
        <span className="t-label text-[var(--p-muted)]">Adesão da Competência {mesAno}</span>
        <SealMark
          integro={(ind?.homologados ?? 0) > 0}
          label={`${ind?.homologados ?? 0} homologados`}
        />
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Adesão</span>
          <span className="t-stat-sm font-mono text-[var(--p-accent)]">
            {ind ? `${ind.percentual_adesao}%` : '—'}
          </span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Aguard. Gestor</span>
          <span className="t-stat-sm font-mono text-[var(--info)]">
            {ind?.aguardando_gestor ?? 0}
          </span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Pend. Colab.</span>
          <span className="t-stat-sm font-mono text-[var(--warn)]">
            {ind?.aguardando_colaborador ?? 0}
          </span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Contestados</span>
          <span className="t-stat-sm font-mono text-[var(--danger)]">
            {ind?.contestados ?? 0}
          </span>
        </div>
      </div>
    </div>
  );

  return (
    <div className="space-y-8">
      <PageMasthead
        eyebrow="Homologação Bilateral · SHA-256"
        title="Assinatura Eletrônica de Folha"
        lead="Homologação bilateral, rastreabilidade de versões retificadas e cadeia SHA-256 por competência."
        factLabel="adesão dos colaboradores"
        factValue={ind ? `${ind.percentual_adesao}%` : '—'}
        action={
          <div className="flex flex-wrap items-center gap-2.5">
            <div className="flex items-center gap-1.5 bg-[var(--p-card)] border border-[var(--p-line)] rounded-[var(--r-btn)] px-3 py-1.5 text-xs">
              <Calendar className="w-3.5 h-3.5 text-[var(--p-muted)]" />
              <select
                value={mesAno}
                onChange={(e) => {
                  setMesAno(e.target.value);
                  setSelectedIds([]);
                }}
                className="bg-transparent font-medium text-[var(--p-ink)] focus:outline-none cursor-pointer"
              >
                <option value="2026-11">Novembro / 2026</option>
                <option value="2026-10">Outubro / 2026</option>
                <option value="2026-09">Setembro / 2026</option>
              </select>
            </div>

            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => lembretesMutation.mutate()}
              disabled={lembretesMutation.isPending}
            >
              <BellRing className="w-3.5 h-3.5 mr-1.5 text-[var(--p-accent)]" />
              {lembretesMutation.isPending ? 'Enviando...' : 'Disparar Lembretes'}
            </Button>

            <Button
              type="button"
              size="sm"
              disabled={selectedIds.length === 0 || contraAssinarLoteMutation.isPending}
              onClick={() => contraAssinarLoteMutation.mutate(selectedIds)}
            >
              <FileSignature className="w-3.5 h-3.5 mr-1.5" />
              {contraAssinarLoteMutation.isPending
                ? 'Homologando...'
                : `Contra-Assinar (${selectedIds.length})`}
            </Button>
          </div>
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
          Erro ao carregar painel de assinaturas: {(error as Error).message}
        </div>
      )}

      <Card className="p-5 rounded-[var(--r-xl)] border-[var(--p-line)] bg-[var(--p-card)] space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-1.5">
            {[
              { id: 'TODOS', label: 'Todos' },
              { id: 'AGUARDANDO_GESTOR', label: 'Prontos p/ Contra-Assinar' },
              { id: 'AGUARDANDO_COLABORADOR', label: 'Pendentes Colaborador' },
              { id: 'CONTESTADO', label: 'Contestados' },
              { id: 'HOMOLOGADO', label: 'Homologados' },
            ].map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setFiltroStatus(tab.id)}
                className={`px-3 py-1.5 rounded-[var(--r-btn)] text-xs font-medium border transition-colors cursor-pointer ${
                  filtroStatus === tab.id
                    ? 'bg-[var(--p-action)] text-[var(--p-action-ink)] border-[var(--p-action)]'
                    : 'bg-[var(--p-surface)] border-[var(--p-line)] text-[var(--p-muted)] hover:text-[var(--p-ink)]'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          <Badge variant="outline" className="t-micro">
            Competência {painel?.competencia_status || 'ABERTO'}
          </Badge>
        </div>

        {isLoading ? (
          <div className="space-y-2 py-4">
            <Skeleton className="h-12" />
            <Skeleton className="h-12" />
          </div>
        ) : itensFiltrados.length === 0 ? (
          <EmptyState
            title="Nenhum espelho neste filtro"
            description={`Nenhum espelho encontrado neste filtro para ${mesAno}.`}
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-[var(--p-line)] t-label text-[var(--p-muted)]">
                  <th className="py-2.5 px-3 w-8">
                    <input
                      type="checkbox"
                      aria-label="Selecionar todos elegíveis para contra-assinatura"
                      checked={
                        elegiveisLote.length > 0 &&
                        elegiveisLote.every((item) => selectedIds.includes(item.colaborador_id))
                      }
                      onChange={toggleSelectAllEligible}
                      disabled={elegiveisLote.length === 0}
                      className="rounded border-[var(--p-line-strong)] cursor-pointer accent-[var(--p-accent)]"
                    />
                  </th>
                  <th className="py-2.5 px-3 font-medium">Colaborador</th>
                  <th className="py-2.5 px-3 font-medium">Versão</th>
                  <th className="py-2.5 px-3 font-medium">Status</th>
                  <th className="py-2.5 px-3 font-medium">Cadeia Criptográfica</th>
                  <th className="py-2.5 px-3 text-right font-medium">Ações</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--p-line)]">
                {itensFiltrados.map((item) => {
                  const statusCfg = STATUS_MAP[item.status_assinatura] || {
                    label: item.status_assinatura,
                    variant: 'neutral' as const,
                  };
                  const podeContraAssinar = item.status_assinatura === 'AGUARDANDO_GESTOR';

                  return (
                    <tr key={item.colaborador_id} className="hover:bg-[var(--p-surface)] transition-colors">
                      <td className="py-3 px-3">
                        <input
                          type="checkbox"
                          disabled={!podeContraAssinar}
                          checked={selectedIds.includes(item.colaborador_id)}
                          onChange={() => toggleSelect(item.colaborador_id)}
                          className="rounded border-[var(--p-line-strong)] cursor-pointer disabled:opacity-30 accent-[var(--p-accent)]"
                        />
                      </td>
                      <td className="py-3 px-3">
                        <div className="font-semibold text-[var(--p-ink)]">{item.nome}</div>
                        <div className="t-micro text-[var(--p-muted)]">
                          {item.matricula} · {item.departamento}
                        </div>
                      </td>
                      <td className="py-3 px-3 t-mono font-semibold text-[var(--p-ink)]">
                        v{item.versao}
                        {item.total_versoes > 1 && (
                          <span className="ml-1 t-micro text-[var(--p-muted)]">
                            ({item.total_versoes} rev.)
                          </span>
                        )}
                      </td>
                      <td className="py-3 px-3 space-y-1">
                        <StatusChip variant={statusCfg.variant} label={statusCfg.label} />
                        {item.motivo_contestacao && (
                          <div className="text-[11px] text-[var(--danger)] max-w-xs">
                            Motivo: {item.motivo_contestacao}
                          </div>
                        )}
                      </td>
                      <td className="py-3 px-3 space-y-1">
                        {item.hash_integridade_espelho ? (
                          <HashCopy hash={item.hash_integridade_espelho} label="Colab" />
                        ) : (
                          <span className="t-micro text-[var(--p-muted)]">Colab: —</span>
                        )}
                        {item.hash_contra_assinatura ? (
                          <HashCopy hash={item.hash_contra_assinatura} label="Gestor" />
                        ) : (
                          <span className="t-micro text-[var(--p-muted)] block">Gestor: —</span>
                        )}
                      </td>
                      <td className="py-3 px-3 text-right space-x-2">
                        {podeContraAssinar && (
                          <Button
                            type="button"
                            size="sm"
                            onClick={() => contraAssinarLoteMutation.mutate([item.colaborador_id])}
                            disabled={contraAssinarLoteMutation.isPending}
                          >
                            Contra-Assinar
                          </Button>
                        )}
                        {item.status_assinatura === 'CONTESTADO' && (
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={() => retificarMutation.mutate(item.colaborador_id)}
                            disabled={retificarMutation.isPending}
                          >
                            <RefreshCw className="w-3 h-3 mr-1" />
                            Retificar (v{item.versao + 1})
                          </Button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
};
