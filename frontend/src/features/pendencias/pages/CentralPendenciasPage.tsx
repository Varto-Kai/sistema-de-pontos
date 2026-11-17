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
} from 'lucide-react';
import { apiClient, ApiError } from '@/core/api/client';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { MediaPreviewThumbnail } from '@/features/pendencias/components/MediaPreviewThumbnail';
import { MediaLightboxModal } from '@/features/pendencias/components/MediaLightboxModal';

interface PendenciaItem {
  tipo: 'AJUSTE' | 'ATESTADO' | 'INCONSISTENCIA' | 'ESCALA' | 'FERIAS';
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
  tem_anexo?: boolean;
  tipo_anexo?: 'FOTO_FACIAL' | 'COMPROVANTE' | 'NENHUM';
  miniatura_url?: string | null;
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
  itens: PendenciaItem[];
}

const TIPO_BADGES: Record<string, string> = {
  AJUSTE: 'bg-sky-500/10 text-sky-600 dark:text-sky-300 border-sky-500/20',
  ATESTADO: 'bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border-emerald-500/20',
  INCONSISTENCIA: 'bg-amber-500/10 text-amber-700 dark:text-amber-300 border-amber-500/20',
  ESCALA: 'bg-indigo-500/10 text-indigo-700 dark:text-indigo-300 border-indigo-500/20',
  FERIAS: 'bg-cyan-500/10 text-cyan-700 dark:text-cyan-300 border-cyan-500/20',
};

export function getPendenciaKey(item: { tipo: string; id: number }): string {
  return `${item.tipo}:${item.id}`;
}

export const CentralPendenciasPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [tipoFiltro, setTipoFiltro] = useState<string>('TODOS');
  const [selectedKeys, setSelectedKeys] = useState<string[]>([]);
  const [justificativaLote, setJustificativaLote] = useState('Aprovado via Central de Pendências');
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const [processingKey, setProcessingKey] = useState<string | null>(null);
  const [lightboxState, setLightboxState] = useState<{
    isOpen: boolean;
    url: string | null;
    tipo: 'FOTO_FACIAL' | 'COMPROVANTE';
    titulo: string;
  }>({
    isOpen: false,
    url: null,
    tipo: 'FOTO_FACIAL',
    titulo: '',
  });

  const { data, isLoading } = useQuery<PendenciasResponse>({
    queryKey: ['pendencias', tipoFiltro],
    queryFn: () => {
      const qs = tipoFiltro !== 'TODOS' ? `?tipo=${tipoFiltro}` : '';
      return apiClient<PendenciasResponse>(`/api/pendencias${qs}`);
    },
  });

  const batchMutation = useMutation({
    mutationFn: (payload: { acao: 'APROVAR' | 'RECUSAR'; itens: { tipo: string; id: number }[] }) =>
      apiClient('/api/pendencias/aprovar-lote', {
        method: 'POST',
        body: JSON.stringify({
          acao: payload.acao,
          justificativa_decisao: justificativaLote || (payload.acao === 'APROVAR' ? 'Aprovado' : 'Recusado'),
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
          text: `${res.total_sucesso} processado(s), ${res.total_erros} com alerta: ${res.erros.map((e: any) => e.erro).join(' | ')}`,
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
      apiClient('/api/pendencias/aprovar-lote', {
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
      const k = getPendenciaKey(variables.item);
      // Remove somente o item processado se estivesse selecionado, preservando as demais seleções
      setSelectedKeys((prev) => prev.filter((x) => x !== k));
      queryClient.invalidateQueries({ queryKey: ['pendencias'] });
      queryClient.invalidateQueries({ queryKey: ['tratamento'] });
      if (res.total_erros > 0) {
        setFeedback({
          type: 'error',
          text: `Falha ao processar ${variables.item.tipo} #${variables.item.id}: ${res.erros.map((e: any) => e.erro).join(' | ')}`,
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

  const isAnyMutationPending = singleMutation.isPending || batchMutation.isPending;
  const itens = data?.itens || [];

  const toggleSelect = (item: PendenciaItem) => {
    if (isAnyMutationPending) return;
    const k = getPendenciaKey(item);
    setSelectedKeys((prev) => (prev.includes(k) ? prev.filter((x) => x !== k) : [...prev, k]));
  };

  const toggleAll = () => {
    if (isAnyMutationPending) return;
    if (selectedKeys.length === itens.length) {
      setSelectedKeys([]);
    } else {
      setSelectedKeys(itens.map(getPendenciaKey));
    }
  };

  const handleBatch = (acao: 'APROVAR' | 'RECUSAR') => {
    if (isAnyMutationPending) return;
    const chosen = itens
      .filter((it) => selectedKeys.includes(getPendenciaKey(it)))
      .map((it) => ({ tipo: it.tipo, id: it.id }));
    if (chosen.length === 0) return;
    batchMutation.mutate({ acao, itens: chosen });
  };

  return (
    <div id="view-central-pendencias" className="space-y-6">
      <div>
        <div className="flex items-center gap-2.5">
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
            Central de Pendências
          </h1>
          <span className="px-2.5 py-0.5 rounded-full text-[11px] font-mono font-semibold bg-[#0EA5E9]/10 text-[#0284C7] dark:text-[#38BDF8] border border-[#0EA5E9]/20">
            {data?.totais.total ?? 0} em aberto
          </span>
        </div>
        <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 mt-1">
          Fila unificada de ajustes de ponto, atestados médicos (com sigilo LGPD Art. 11), inconsistências e escalas
        </p>
      </div>

      {/* KPIs de Categorias */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <Card
          onClick={() => setTipoFiltro(tipoFiltro === 'AJUSTE' ? 'TODOS' : 'AJUSTE')}
          className="p-4 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] cursor-pointer hover:border-[#0EA5E9] transition-colors"
        >
          <div className="flex items-center justify-between text-[11px] font-mono uppercase text-slate-400">
            <span>Ajustes de Ponto</span>
            <Clock className="w-4 h-4 text-[#0EA5E9]" />
          </div>
          <div className="text-2xl font-extrabold font-mono mt-1">{data?.totais.AJUSTE ?? 0}</div>
        </Card>

        <Card
          onClick={() => setTipoFiltro(tipoFiltro === 'ATESTADO' ? 'TODOS' : 'ATESTADO')}
          className="p-4 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] cursor-pointer hover:border-[#0EA5E9] transition-colors"
        >
          <div className="flex items-center justify-between text-[11px] font-mono uppercase text-slate-400">
            <span>Atestados Médicos</span>
            <Stethoscope className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="text-2xl font-extrabold font-mono mt-1">{data?.totais.ATESTADO ?? 0}</div>
        </Card>

        <Card
          onClick={() => setTipoFiltro(tipoFiltro === 'INCONSISTENCIA' ? 'TODOS' : 'INCONSISTENCIA')}
          className="p-4 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] cursor-pointer hover:border-[#0EA5E9] transition-colors"
        >
          <div className="flex items-center justify-between text-[11px] font-mono uppercase text-slate-400">
            <span>Inconsistências</span>
            <AlertTriangle className="w-4 h-4 text-amber-500" />
          </div>
          <div className="text-2xl font-extrabold font-mono mt-1">{data?.totais.INCONSISTENCIA ?? 0}</div>
        </Card>

        <Card
          onClick={() => setTipoFiltro(tipoFiltro === 'ESCALA' ? 'TODOS' : 'ESCALA')}
          className="p-4 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] cursor-pointer hover:border-[#0EA5E9] transition-colors"
        >
          <div className="flex items-center justify-between text-[11px] font-mono uppercase text-slate-400">
            <span>Escalas & Permutas</span>
            <Calendar className="w-4 h-4 text-indigo-500" />
          </div>
          <div className="text-2xl font-extrabold font-mono mt-1">{data?.totais.ESCALA ?? 0}</div>
        </Card>
      </div>

      {feedback && (
        <div
          className={`p-4 rounded-2xl border text-xs font-semibold flex items-center justify-between ${
            feedback.type === 'success'
              ? 'bg-emerald-50 dark:bg-emerald-950/30 border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-200'
              : 'bg-rose-50 dark:bg-rose-950/30 border-rose-200 dark:border-rose-800 text-rose-800 dark:text-rose-200'
          }`}
        >
          <span>{feedback.text}</span>
          <button onClick={() => setFeedback(null)} className="hover:underline cursor-pointer">
            Fechar
          </button>
        </div>
      )}

      {/* Barra de Filtro & Ação em Lote */}
      <Card className="p-4 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div className="flex flex-wrap gap-1.5">
          {['TODOS', 'AJUSTE', 'ATESTADO', 'FERIAS', 'INCONSISTENCIA', 'ESCALA'].map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => setTipoFiltro(t)}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition cursor-pointer ${
                tipoFiltro === t
                  ? 'bg-[#0284C7] text-white'
                  : 'bg-slate-100 dark:bg-[#131E33] text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-[#1E2D44]'
              }`}
            >
              {t}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <input
            value={justificativaLote}
            onChange={(e) => setJustificativaLote(e.target.value)}
            placeholder="Despacho para decisão em lote..."
            className="px-3 py-1.5 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] min-w-[220px]"
          />
          <button
            type="button"
            disabled={selectedKeys.length === 0 || isAnyMutationPending}
            onClick={() => handleBatch('APROVAR')}
            className="px-3.5 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 disabled:opacity-40 text-white font-bold inline-flex items-center gap-1.5 cursor-pointer"
          >
            <CheckCircle2 className="w-3.5 h-3.5" /> Aprovar ({selectedKeys.length})
          </button>
          <button
            type="button"
            disabled={selectedKeys.length === 0 || isAnyMutationPending}
            onClick={() => handleBatch('RECUSAR')}
            className="px-3.5 py-1.5 rounded-xl bg-rose-600 hover:bg-rose-700 disabled:opacity-40 text-white font-bold inline-flex items-center gap-1.5 cursor-pointer"
          >
            <XCircle className="w-3.5 h-3.5" /> Recusar
          </button>
        </div>
      </Card>

      {/* Lista de Pendências */}
      <Card className="rounded-3xl overflow-hidden border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 dark:border-[#1E2D44] text-[11px] font-mono uppercase text-slate-400 bg-slate-50/70 dark:bg-[#131E33]/60">
                <th className="py-3.5 px-4 w-10">
                  <button
                    type="button"
                    onClick={toggleAll}
                    disabled={isAnyMutationPending}
                    className="cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
                    title="Selecionar todos"
                  >
                    <CheckSquare className="w-4 h-4" />
                  </button>
                </th>
                <th className="py-3.5 px-4">Tipo</th>
                <th className="py-3.5 px-4">Colaborador</th>
                <th className="py-3.5 px-4">Ocorrência & Descrição</th>
                <th className="py-3.5 px-4">Data Ref.</th>
                <th className="py-3.5 px-4 text-right">Decisão Rápida</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-[#1E2D44] text-xs">
              {isLoading ? (
                <tr>
                  <td colSpan={6} className="py-10 text-center font-mono text-slate-400">
                    Consolidando pendências da equipe...
                  </td>
                </tr>
              ) : itens.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-10 text-center text-slate-400">
                    Nenhuma pendência aguardando tratamento nesta fila.
                  </td>
                </tr>
              ) : (
                itens.map((item) => {
                  const k = getPendenciaKey(item);
                  const checked = selectedKeys.includes(k);
                  const isThisProcessing = processingKey === k && singleMutation.isPending;
                  return (
                    <tr key={k} className="hover:bg-slate-50/70 dark:hover:bg-[#131E33]/50 transition-colors">
                      <td className="py-3.5 px-4">
                        <input
                          type="checkbox"
                          checked={checked}
                          disabled={isAnyMutationPending}
                          onChange={() => toggleSelect(item)}
                          className="cursor-pointer disabled:cursor-not-allowed"
                        />
                      </td>
                      <td className="py-3.5 px-4">
                        <Badge variant="outline" className={`font-mono text-[10px] ${TIPO_BADGES[item.tipo] || ''}`}>
                          {item.tipo}
                        </Badge>
                      </td>
                      <td className="py-3.5 px-4">
                        <div className="font-bold text-slate-900 dark:text-white">{item.colaborador_nome}</div>
                        <div className="text-[11px] font-mono text-slate-400">
                          {item.colaborador_matricula} • {item.departamento}
                        </div>
                      </td>
                      <td className="py-3.5 px-4">
                        <div className="font-semibold text-slate-800 dark:text-slate-200">{item.titulo}</div>
                        <div className="text-[11px] text-slate-500 mt-0.5">{item.descricao}</div>
                        {item.tipo === 'ATESTADO' && item.sigilo_medico && (
                          <div className="text-[10px] font-mono text-emerald-600 dark:text-emerald-400 flex items-center gap-1 mt-1">
                            <ShieldCheck className="w-3 h-3" /> CID e anexo sob sigilo médico (LGPD Art. 11)
                          </div>
                        )}
                        {item.tipo === 'ATESTADO' && !item.sigilo_medico && item.cid && (
                          <div className="text-[10px] font-mono text-slate-500 mt-1">CID: {item.cid}</div>
                        )}
                      </td>
                      <td className="py-3.5 px-4 text-center">
                        <MediaPreviewThumbnail
                          temAnexo={item.tem_anexo}
                          tipoAnexo={item.tipo_anexo}
                          miniaturaUrl={item.miniatura_url}
                          sigiloMedico={item.sigilo_medico}
                          colaboradorNome={item.colaborador_nome}
                          titulo={item.titulo}
                          onOpenLightbox={(url: string, tipo: 'FOTO_FACIAL' | 'COMPROVANTE', tit: string) =>
                            setLightboxState({ isOpen: true, url, tipo, titulo: tit })
                          }
                        />
                      </td>
                      <td className="py-3.5 px-4 font-mono">{item.data_referencia}</td>
                      <td className="py-3.5 px-4 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <button
                            type="button"
                            disabled={isAnyMutationPending}
                            onClick={() => {
                              setProcessingKey(k);
                              singleMutation.mutate({
                                acao: 'APROVAR',
                                item: { tipo: item.tipo, id: item.id },
                              });
                            }}
                            className="px-2.5 py-1 rounded-xl bg-emerald-600 hover:bg-emerald-700 disabled:opacity-40 text-white text-[11px] font-bold cursor-pointer transition-colors"
                          >
                            {isThisProcessing && singleMutation.variables?.acao === 'APROVAR' ? 'Aprovando...' : 'Aprovar'}
                          </button>
                          <button
                            type="button"
                            disabled={isAnyMutationPending}
                            onClick={() => {
                              setProcessingKey(k);
                              singleMutation.mutate({
                                acao: 'RECUSAR',
                                item: { tipo: item.tipo, id: item.id },
                              });
                            }}
                            className="px-2.5 py-1 rounded-xl bg-rose-50 dark:bg-rose-950/50 text-rose-600 dark:text-rose-300 hover:bg-rose-600 hover:text-white disabled:opacity-40 text-[11px] font-bold cursor-pointer transition-colors"
                          >
                            {isThisProcessing && singleMutation.variables?.acao === 'RECUSAR' ? 'Recusando...' : 'Recusar'}
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Modal Lightbox para Visualização em Alta Resolução */}
      <MediaLightboxModal
        isOpen={lightboxState.isOpen}
        onClose={() => setLightboxState((prev) => ({ ...prev, isOpen: false }))}
        mediaUrl={lightboxState.url}
        tipo={lightboxState.tipo}
        titulo={lightboxState.titulo}
      />
    </div>
  );
};
