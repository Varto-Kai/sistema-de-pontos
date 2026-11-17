import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Tablet,
  Plus,
  Battery,
  WifiOff,
  Building2,
  MapPin,
  CheckCircle2,
  Copy,
  RefreshCw,
  X,
  Clock,
} from 'lucide-react';
import { apiClient, ApiError } from '@/core/api/client';
import { Card } from '@/components/ui/card';

interface TotemItem {
  id: number;
  empresa_id: number;
  empresa_nome: string;
  empresa_cnpj: string;
  identificador_dispositivo: string;
  nome: string;
  local_instalacao: string | null;
  ativo: boolean;
  ultimo_ping_at: string | null;
  ip_origem: string | null;
  bateria_nivel: number | null;
  versao_app: string | null;
  is_online: boolean;
}

export const TotensFleetPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [isPairModalOpen, setIsPairModalOpen] = useState(false);
  const [pairResult, setPairResult] = useState<{
    token: string;
    nome: string;
    identificador_dispositivo: string;
  } | null>(null);

  const [form, setForm] = useState({
    empresa_id: 1,
    nome: '',
    local_instalacao: '',
  });

  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const [copied, setCopied] = useState(false);

  const { data: totens = [], refetch, isFetching } = useQuery<TotemItem[]>({
    queryKey: ['admin-totens'],
    queryFn: () => apiClient('/api/admin/totens'),
  });

  const pairMutation = useMutation({
    mutationFn: () =>
      apiClient<any>('/api/totem/parear', {
        method: 'POST',
        body: JSON.stringify(form),
      }),
    onSuccess: (res) => {
      setPairResult({
        token: res.token,
        nome: res.nome,
        identificador_dispositivo: res.identificador_dispositivo,
      });
      queryClient.invalidateQueries({ queryKey: ['admin-totens'] });
    },
    onError: (err: ApiError) => setFeedback({ type: 'error', text: err.message }),
  });

  const revokeMutation = useMutation({
    mutationFn: (totemId: number) =>
      apiClient(`/api/admin/totens/${totemId}/revogar`, {
        method: 'PATCH',
      }),
    onSuccess: () => {
      setFeedback({ type: 'success', text: 'Estação Totem revogada com sucesso!' });
      queryClient.invalidateQueries({ queryKey: ['admin-totens'] });
    },
    onError: (err: ApiError) => setFeedback({ type: 'error', text: err.message }),
  });

  const total = totens.length;
  const online = totens.filter((t) => t.is_online).length;
  const offline = total - online;

  const handleCopyToken = () => {
    if (!pairResult?.token) return;
    navigator.clipboard.writeText(pairResult.token);
    setCopied(true);
    setTimeout(() => setCopied(false), 3000);
  };

  return (
    <div id="view-frota-totens" className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
              Frota de Totens & Estações Kiosk
            </h1>
            <span className="px-2.5 py-0.5 rounded-full text-[11px] font-mono font-semibold bg-[#0EA5E9]/10 text-[#0284C7] dark:text-[#38BDF8] border border-[#0EA5E9]/20">
              {total} totens
            </span>
          </div>
          <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 mt-1">
            Monitoramento de presença de hardware, telemetria de bateria e gestão multi-filiais de terminais REP-P (Portaria 671)
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => refetch()}
            disabled={isFetching}
            className="p-2.5 rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] text-slate-700 dark:text-slate-300 hover:border-[#0EA5E9] cursor-pointer transition"
            title="Atualizar Status"
          >
            <RefreshCw className={`w-4 h-4 ${isFetching ? 'animate-spin' : ''}`} />
          </button>
          <button
            type="button"
            onClick={() => {
              setPairResult(null);
              setForm({ empresa_id: 1, nome: '', local_instalacao: '' });
              setIsPairModalOpen(true);
            }}
            className="px-4 py-2.5 rounded-2xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold shadow-lg shadow-[#0284C7]/20 flex items-center gap-2 transition cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            <span>Parear Novo Totem</span>
          </button>
        </div>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="p-4 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
          <div className="text-[11px] font-mono uppercase text-slate-400">Total de Totens</div>
          <div className="text-2xl font-extrabold font-mono text-slate-900 dark:text-white mt-1">{total}</div>
        </Card>
        <Card className="p-4 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
          <div className="text-[11px] font-mono uppercase text-slate-400">Online (&lt; 5 min)</div>
          <div className="text-2xl font-extrabold font-mono text-emerald-500 mt-1">{online}</div>
        </Card>
        <Card className="p-4 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
          <div className="text-[11px] font-mono uppercase text-slate-400">Offline / Alerta</div>
          <div className="text-2xl font-extrabold font-mono text-rose-500 mt-1">{offline}</div>
        </Card>
        <Card className="p-4 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
          <div className="text-[11px] font-mono uppercase text-slate-400">Padrão Coletor</div>
          <div className="text-2xl font-extrabold font-mono text-[#0EA5E9] mt-1">REP-P (05)</div>
        </Card>
      </div>

      {feedback && (
        <div
          className={`p-4 rounded-2xl border text-xs font-semibold flex items-center justify-between gap-3 ${
            feedback.type === 'success'
              ? 'bg-emerald-50 dark:bg-emerald-950/30 border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-200'
              : 'bg-rose-50 dark:bg-rose-950/30 border-rose-200 dark:border-rose-800 text-rose-800 dark:text-rose-200'
          }`}
        >
          <span>{feedback.text}</span>
          <button onClick={() => setFeedback(null)} className="cursor-pointer">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Tabela de Totens */}
      <Card className="rounded-3xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 dark:bg-[#131E33] border-b border-slate-200 dark:border-[#1E2D44] font-mono uppercase text-slate-400">
              <tr>
                <th className="py-3 px-4">Estação / Nome</th>
                <th className="py-3 px-4">Filial / Endereço</th>
                <th className="py-3 px-4">Status & Telemetria</th>
                <th className="py-3 px-4">Bateria</th>
                <th className="py-3 px-4 text-right">Ações</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-[#1E2D44]">
              {totens.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-8 text-center text-slate-400">
                    Nenhum totem cadastrado na frota. Clique em "Parear Novo Totem" para adicionar o primeiro tablet.
                  </td>
                </tr>
              ) : (
                totens.map((t) => (
                  <tr key={t.id} className="hover:bg-slate-50/50 dark:hover:bg-[#131E33]/30">
                    <td className="py-3.5 px-4">
                      <div className="flex items-center gap-2">
                        <Tablet className="w-4 h-4 text-[#0EA5E9]" />
                        <div>
                          <div className="font-bold text-slate-900 dark:text-white">{t.nome}</div>
                          <div className="text-[10px] font-mono text-slate-400">ID: #{t.id}</div>
                        </div>
                      </div>
                    </td>
                    <td className="py-3.5 px-4">
                      <div className="flex items-center gap-1 font-semibold text-slate-800 dark:text-slate-200">
                        <Building2 className="w-3.5 h-3.5 text-slate-400" />
                        {t.empresa_nome}
                      </div>
                      {t.local_instalacao && (
                        <div className="text-[11px] text-slate-400 flex items-center gap-1 mt-0.5">
                          <MapPin className="w-3 h-3" /> {t.local_instalacao}
                        </div>
                      )}
                    </td>
                    <td className="py-3.5 px-4 font-mono">
                      {t.ativo ? (
                        t.is_online ? (
                          <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/10 text-emerald-500 border border-emerald-500/20">
                            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
                            Online
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-rose-500/10 text-rose-500 border border-rose-500/20">
                            <WifiOff className="w-3 h-3" />
                            Sem sinal (&gt; 5 min)
                          </span>
                        )
                      ) : (
                        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-slate-100 dark:bg-slate-800 text-slate-400">
                          Revogado
                        </span>
                      )}
                      {t.ultimo_ping_at && (
                        <div className="text-[10px] text-slate-400 mt-1 flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          {new Date(t.ultimo_ping_at).toLocaleTimeString('pt-BR')}
                        </div>
                      )}
                    </td>
                    <td className="py-3.5 px-4 font-mono">
                      {t.bateria_nivel != null ? (
                        <div className="flex items-center gap-1 text-slate-700 dark:text-slate-300">
                          <Battery className="w-4 h-4 text-emerald-500" />
                          <span>{t.bateria_nivel}%</span>
                        </div>
                      ) : (
                        <span className="text-slate-400">—</span>
                      )}
                    </td>
                    <td className="py-3.5 px-4 text-right">
                      {t.ativo && (
                        <button
                          type="button"
                          onClick={() => {
                            if (confirm(`Tem certeza que deseja revogar o acesso do totem "${t.nome}"?`)) {
                              revokeMutation.mutate(t.id);
                            }
                          }}
                          className="px-2.5 py-1.5 rounded-xl bg-rose-50 dark:bg-rose-950/40 text-rose-600 dark:text-rose-300 hover:bg-rose-500 hover:text-white text-[11px] font-semibold cursor-pointer transition"
                        >
                          Revogar
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Modal Parear Novo Totem */}
      {isPairModalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-lg rounded-3xl bg-white dark:bg-[#0D1524] border border-slate-200 dark:border-[#1E2D44] shadow-2xl p-6 space-y-5 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b pb-3 border-slate-200 dark:border-[#1E2D44]">
              <h2 className="text-base font-extrabold text-slate-900 dark:text-white flex items-center gap-2">
                <Tablet className="w-4 h-4 text-[#0EA5E9]" />
                Parear Estação Totem
              </h2>
              <button
                onClick={() => {
                  setIsPairModalOpen(false);
                  setPairResult(null);
                }}
                className="p-1.5 rounded-xl hover:bg-slate-100 dark:hover:bg-[#131E33] cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {!pairResult ? (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  pairMutation.mutate();
                }}
                className="space-y-4 text-xs"
              >
                <div>
                  <label className="block font-semibold mb-1">Filial / Estabelecimento Físico *</label>
                  <select
                    value={form.empresa_id}
                    onChange={(e) => setForm({ ...form, empresa_id: Number(e.target.value) })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                  >
                    <option value={1}>Matriz / Filial Principal (ID #1)</option>
                  </select>
                </div>

                <div>
                  <label className="block font-semibold mb-1">Nome de Identificação da Estação *</label>
                  <input
                    required
                    placeholder="Ex: Totem Portaria Social - Filial Campinas"
                    value={form.nome}
                    onChange={(e) => setForm({ ...form, nome: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                  />
                </div>

                <div>
                  <label className="block font-semibold mb-1">Local de Instalação (Opcional)</label>
                  <input
                    placeholder="Ex: Térreo, Entrada de Funcionários, Portaria 2"
                    value={form.local_instalacao}
                    onChange={(e) => setForm({ ...form, local_instalacao: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                  />
                </div>

                <div className="flex justify-end gap-2 pt-3 border-t border-slate-200 dark:border-[#1E2D44]">
                  <button
                    type="button"
                    onClick={() => setIsPairModalOpen(false)}
                    className="px-4 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] cursor-pointer"
                  >
                    Cancelar
                  </button>
                  <button
                    type="submit"
                    disabled={pairMutation.isPending || !form.nome.trim()}
                    className="px-5 py-2 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white font-bold cursor-pointer transition disabled:opacity-50"
                  >
                    {pairMutation.isPending ? 'Gerando Credencial…' : 'Gerar Pareamento'}
                  </button>
                </div>
              </form>
            ) : (
              <div className="space-y-4 text-xs">
                <div className="p-4 rounded-2xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-200 space-y-1">
                  <div className="font-bold flex items-center gap-1.5">
                    <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                    Estação Pareada com Sucesso!
                  </div>
                  <p className="text-[11px]">
                    Configure o tablet na portaria acessando a rota <code>/totem</code> e inserindo o token da estação abaixo:
                  </p>
                </div>

                <div className="p-3 rounded-2xl bg-slate-100 dark:bg-[#131E33] border border-slate-200 dark:border-[#1E2D44] space-y-1.5 font-mono">
                  <span className="text-[10px] uppercase text-slate-400">Token da Estação (X-Totem-Token)</span>
                  <div className="flex items-center justify-between gap-2 bg-white dark:bg-[#0D1524] p-2.5 rounded-xl border border-slate-200 dark:border-[#1E2D44]">
                    <span className="text-xs break-all text-slate-800 dark:text-slate-200 select-all">
                      {pairResult.token}
                    </span>
                    <button
                      type="button"
                      onClick={handleCopyToken}
                      className="p-1.5 rounded-lg border border-slate-200 dark:border-[#1E2D44] hover:bg-slate-100 dark:hover:bg-[#131E33] cursor-pointer shrink-0"
                      title="Copiar Token"
                    >
                      <Copy className="w-4 h-4 text-[#0EA5E9]" />
                    </button>
                  </div>
                  {copied && <span className="text-emerald-500 text-[10px]">Copiado para a área de transferência!</span>}
                </div>

                <div className="flex justify-end pt-2">
                  <button
                    type="button"
                    onClick={() => {
                      setIsPairModalOpen(false);
                      setPairResult(null);
                    }}
                    className="px-5 py-2 rounded-xl bg-[#0284C7] text-white font-bold cursor-pointer"
                  >
                    Concluir
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
