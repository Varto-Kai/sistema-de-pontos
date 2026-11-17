import React, { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  BellRing,
  Calendar,
  CheckCircle2,
  FileSignature,
  RefreshCw,
  ShieldCheck,
  AlertTriangle,
  Clock,
} from 'lucide-react';
import { apiClient } from '@/core/api/client';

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

const STATUS_BADGE_MAP: Record<string, { label: string; classes: string }> = {
  HOMOLOGADO: {
    label: 'Homologado (2/2)',
    classes: 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/30',
  },
  AGUARDANDO_GESTOR: {
    label: 'Aguardando Gestor (1/2)',
    classes: 'bg-sky-500/15 text-sky-700 dark:text-sky-300 border-sky-500/30',
  },
  AGUARDANDO_COLABORADOR: {
    label: 'Aguardando Colaborador',
    classes: 'bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/30',
  },
  CONTESTADO: {
    label: 'Contestado',
    classes: 'bg-rose-500/15 text-rose-700 dark:text-rose-300 border-rose-500/30',
  },
  AGUARDANDO_FECHAMENTO: {
    label: 'Competência Aberta',
    classes: 'bg-slate-500/15 text-slate-600 dark:text-slate-300 border-slate-500/30',
  },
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
      apiClient<{
        sucesso?: boolean;
        mensagem?: string;
        total_homologados?: number;
        total_erros?: number;
        erros?: Array<{ colaborador_id: number; erro: string }>;
      }>('/api/assinaturas/gestor/contra-assinar-lote', {
        method: 'POST',
        body: JSON.stringify({ mes_ano: mesAno, colaborador_ids }),
      }),
    onSuccess: (res) => {
      const totalHomologados = res.total_homologados ?? 0;
      const totalErros = res.total_erros ?? 0;
      const primeiroErro = res.erros?.[0]?.erro;

      if (totalHomologados > 0 && totalErros === 0) {
        setSelectedIds([]);
        setFeedback({
          tipo: 'ok',
          texto: res.mensagem || `${totalHomologados} espelho(s) contra-assinado(s) e homologado(s) com sucesso.`,
        });
      } else if (totalHomologados === 0 && totalErros > 0) {
        setFeedback({
          tipo: 'erro',
          texto: `Não foi possível contra-assinar: ${primeiroErro || 'Os colaboradores selecionados ainda não assinaram ou a competência está aberta.'}`,
        });
      } else if (totalHomologados > 0 && totalErros > 0) {
        setSelectedIds([]);
        setFeedback({
          tipo: 'ok',
          texto: `${totalHomologados} espelho(s) homologado(s). ${totalErros} não elegível(is): ${primeiroErro || ''}`,
        });
      } else {
        setSelectedIds([]);
        setFeedback({ tipo: 'ok', texto: res.mensagem || 'Contra-assinatura concluída com sucesso.' });
      }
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
    mutationFn: (colaborador_ids?: number[]) =>
      apiClient<{ mensagem: string }>(`/api/assinaturas/lembretes/${mesAno}`, {
        method: 'POST',
        body: colaborador_ids && colaborador_ids.length > 0 ? JSON.stringify({ colaborador_ids }) : undefined,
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

  const toggleSelect = (cid: number) => {
    setSelectedIds((prev) =>
      prev.includes(cid) ? prev.filter((id) => id !== cid) : [...prev, cid]
    );
  };

  const toggleSelectAll = () => {
    if (itensFiltrados.length === 0) return;
    const allSelected = itensFiltrados.every((item) => selectedIds.includes(item.colaborador_id));
    if (allSelected) {
      setSelectedIds([]);
    } else {
      setSelectedIds(itensFiltrados.map((item) => item.colaborador_id));
    }
  };

  const ind = painel?.indicadores;

  return (
    <div className="space-y-6">
      {/* Cabeçalho */}
      <div className="flex flex-col lg:flex-row justify-between items-start lg:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white font-display">
            Assinatura Eletrônica de Folha
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Homologação bilateral, rastreabilidade de versões retificadas e cadeia SHA-256 por competência.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="flex items-center gap-1.5 bg-white dark:bg-[#0D1524] border border-slate-200 dark:border-[#1E2D44] rounded-xl px-3 py-2 text-xs">
            <Calendar className="w-3.5 h-3.5 text-slate-400" />
            <select
              value={mesAno}
              onChange={(e) => {
                setMesAno(e.target.value);
                setSelectedIds([]);
              }}
              className="bg-transparent font-semibold text-slate-700 dark:text-slate-200 focus:outline-none cursor-pointer"
            >
              <option value="2026-11">Novembro / 2026</option>
              <option value="2026-10">Outubro / 2026</option>
              <option value="2026-09">Setembro / 2026</option>
            </select>
          </div>

          <button
            type="button"
            onClick={() => lembretesMutation.mutate(selectedIds.length > 0 ? selectedIds : undefined)}
            disabled={lembretesMutation.isPending}
            className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] hover:bg-slate-50 dark:hover:bg-[#131E33] text-slate-700 dark:text-slate-200 text-xs font-bold inline-flex items-center gap-1.5 cursor-pointer transition disabled:opacity-50"
          >
            <BellRing className="w-3.5 h-3.5 text-[#0284C7] dark:text-[#38BDF8]" />
            <span>
              {lembretesMutation.isPending
                ? 'Enviando...'
                : selectedIds.length > 0
                ? `Disparar Lembretes (${selectedIds.length})`
                : 'Disparar Lembretes'}
            </span>
          </button>

          <button
            type="button"
            disabled={selectedIds.length === 0 || contraAssinarLoteMutation.isPending}
            onClick={() => contraAssinarLoteMutation.mutate(selectedIds)}
            className="px-4 py-2 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold inline-flex items-center gap-1.5 shadow-sm cursor-pointer transition disabled:opacity-40 disabled:cursor-not-allowed"
          >
            <FileSignature className="w-3.5 h-3.5" />
            <span>
              {contraAssinarLoteMutation.isPending
                ? 'Homologando...'
                : `Contra-Assinar Selecionados (${selectedIds.length})`}
            </span>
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
        <div className="p-4 rounded-2xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-xs">
          Erro ao carregar painel de assinaturas: {(error as Error).message}
        </div>
      )}

      {/* Indicadores de Adesão */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        <Card className="p-4 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] col-span-2 lg:col-span-1">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Adesão Colaboradores
          </div>
          <div className="mt-1.5 flex items-baseline gap-2">
            <span className="text-2xl font-extrabold font-mono text-[#0284C7] dark:text-[#38BDF8]">
              {ind ? `${ind.percentual_adesao}%` : '—'}
            </span>
            <span className="text-[11px] text-slate-500 font-mono">
              ({ind?.assinados_colaborador ?? 0}/{ind?.total ?? 0})
            </span>
          </div>
          <div className="mt-2.5 h-2 rounded-full bg-slate-100 dark:bg-[#131E33] overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-[#0284C7] to-[#38BDF8] transition-all duration-500"
              style={{ width: `${Math.min(100, ind?.percentual_adesao ?? 0)}%` }}
            />
          </div>
        </Card>

        <Card className="p-4 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-500" /> Homologados
          </div>
          <div className="mt-1.5 text-2xl font-extrabold font-mono text-emerald-600 dark:text-emerald-400">
            {ind?.homologados ?? 0}
          </div>
        </Card>

        <Card className="p-4 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1">
            <CheckCircle2 className="w-3.5 h-3.5 text-[#0EA5E9]" /> Aguardando Gestor
          </div>
          <div className="mt-1.5 text-2xl font-extrabold font-mono text-[#0284C7] dark:text-[#38BDF8]">
            {ind?.aguardando_gestor ?? 0}
          </div>
        </Card>

        <Card className="p-4 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1">
            <Clock className="w-3.5 h-3.5 text-amber-500" /> Pendentes Colab.
          </div>
          <div className="mt-1.5 text-2xl font-extrabold font-mono text-amber-600 dark:text-amber-400">
            {ind?.aguardando_colaborador ?? 0}
          </div>
        </Card>

        <Card className="p-4 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1">
            <AlertTriangle className="w-3.5 h-3.5 text-rose-500" /> Contestados
          </div>
          <div className="mt-1.5 text-2xl font-extrabold font-mono text-rose-600 dark:text-rose-400">
            {ind?.contestados ?? 0}
          </div>
        </Card>
      </div>

      {/* Filtros & Tabela */}
      <Card className="p-5 rounded-3xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] space-y-4">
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
                className={`px-3 py-1.5 rounded-xl text-xs font-bold transition cursor-pointer ${
                  filtroStatus === tab.id
                    ? 'bg-[#0284C7] text-white'
                    : 'bg-slate-100 dark:bg-[#131E33] text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-[#1E2D44]'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          <Badge variant="outline" className="font-mono text-[11px]">
            Competência {painel?.competencia_status || 'ABERTO'}
          </Badge>
        </div>

        {isLoading ? (
          <div className="py-12 text-center text-xs text-slate-400">Carregando adesão da equipe...</div>
        ) : itensFiltrados.length === 0 ? (
          <div className="py-12 text-center text-xs text-slate-400">
            Nenhum espelho encontrado neste filtro para {mesAno}.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200 dark:border-[#1E2D44] text-[11px] font-mono uppercase text-slate-400">
                  <th className="py-2.5 px-3 w-8">
                    <input
                      type="checkbox"
                      aria-label="Selecionar todos os colaboradores listados"
                      checked={
                        itensFiltrados.length > 0 &&
                        itensFiltrados.every((item) => selectedIds.includes(item.colaborador_id))
                      }
                      onChange={toggleSelectAll}
                      disabled={itensFiltrados.length === 0}
                      className="w-4 h-4 rounded border-slate-300 dark:border-slate-600 accent-[#0284C7] cursor-pointer"
                    />
                  </th>
                  <th className="py-2.5 px-3">Colaborador</th>
                  <th className="py-2.5 px-3">Versão</th>
                  <th className="py-2.5 px-3">Status</th>
                  <th className="py-2.5 px-3">Cadeia Criptográfica</th>
                  <th className="py-2.5 px-3 text-right">Ações</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-[#1E2D44]">
                {itensFiltrados.map((item) => {
                  const statusCfg = STATUS_BADGE_MAP[item.status_assinatura] || {
                    label: item.status_assinatura,
                    classes: 'bg-slate-500/15 text-slate-600 border-slate-500/30',
                  };
                  const podeContraAssinar = item.status_assinatura === 'AGUARDANDO_GESTOR';
                  const isSelected = selectedIds.includes(item.colaborador_id);

                  return (
                    <tr
                      key={item.colaborador_id}
                      onClick={() => toggleSelect(item.colaborador_id)}
                      className={`hover:bg-slate-50/70 dark:hover:bg-[#131E33]/50 transition-colors cursor-pointer ${
                        isSelected ? 'bg-sky-50/50 dark:bg-sky-950/20' : ''
                      }`}
                    >
                      <td className="py-3 px-3" onClick={(e) => e.stopPropagation()}>
                        <input
                          type="checkbox"
                          aria-label={`Selecionar ${item.nome}`}
                          checked={isSelected}
                          onChange={() => toggleSelect(item.colaborador_id)}
                          className="w-4 h-4 rounded border-slate-300 dark:border-slate-600 accent-[#0284C7] cursor-pointer"
                        />
                      </td>
                      <td className="py-3 px-3">
                        <div className="font-bold text-slate-900 dark:text-white">{item.nome}</div>
                        <div className="text-[11px] font-mono text-slate-400">
                          {item.matricula} · {item.departamento}
                        </div>
                      </td>
                      <td className="py-3 px-3 font-mono font-bold text-slate-700 dark:text-slate-200">
                        v{item.versao}
                        {item.total_versoes > 1 && (
                          <span className="ml-1 text-[10px] text-slate-400">({item.total_versoes} rev.)</span>
                        )}
                      </td>
                      <td className="py-3 px-3 space-y-1">
                        <span
                          className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${statusCfg.classes}`}
                        >
                          {statusCfg.label}
                        </span>
                        {item.motivo_contestacao && (
                          <div className="text-[11px] text-rose-600 dark:text-rose-400 max-w-xs">
                            Motivo: {item.motivo_contestacao}
                          </div>
                        )}
                      </td>
                      <td className="py-3 px-3 font-mono text-[10px] text-slate-500 space-y-0.5">
                        {item.hash_integridade_espelho ? (
                          <div>
                            Colab: <span className="text-slate-700 dark:text-slate-300">{item.hash_integridade_espelho.slice(0, 18)}…</span>
                          </div>
                        ) : (
                          <div>Colab: —</div>
                        )}
                        {item.hash_contra_assinatura ? (
                          <div>
                            Gestor: <span className="text-emerald-600 dark:text-emerald-400">{item.hash_contra_assinatura.slice(0, 18)}…</span>
                          </div>
                        ) : (
                          <div>Gestor: —</div>
                        )}
                      </td>
                      <td className="py-3 px-3 text-right space-x-2" onClick={(e) => e.stopPropagation()}>
                        {podeContraAssinar && (
                          <button
                            type="button"
                            onClick={() => contraAssinarLoteMutation.mutate([item.colaborador_id])}
                            disabled={contraAssinarLoteMutation.isPending}
                            className="px-2.5 py-1.5 rounded-lg bg-[#0284C7] hover:bg-[#0369A1] text-white text-[11px] font-bold cursor-pointer"
                          >
                            Contra-Assinar
                          </button>
                        )}
                        {item.status_assinatura === 'CONTESTADO' && (
                          <button
                            type="button"
                            onClick={() => retificarMutation.mutate(item.colaborador_id)}
                            disabled={retificarMutation.isPending}
                            className="px-2.5 py-1.5 rounded-lg bg-amber-500 hover:bg-amber-600 text-white text-[11px] font-bold inline-flex items-center gap-1 cursor-pointer"
                          >
                            <RefreshCw className="w-3 h-3" />
                            Retificar (v{item.versao + 1})
                          </button>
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
