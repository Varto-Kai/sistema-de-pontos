import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Tablet,
  Plus,
  Battery,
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
import { Button } from '@/components/ui/button';
import { PageMasthead } from '@/components/cockpit/PageMasthead';
import { StatusChip } from '@/components/cockpit/StatusChip';
import { EmptyState } from '@/components/cockpit/EmptyState';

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

  const inputClass =
    'w-full px-3 py-2 rounded-[var(--r-md)] border border-[var(--p-line)] bg-[var(--p-surface)] text-xs text-[var(--p-ink)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]';

  const mastheadVisual = (
    <div className="p-4 space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-[var(--p-line)]">
        <span className="t-label text-[var(--p-muted)]">Telemetria da Frota</span>
        <StatusChip variant="info" label="REP-P Coletor 05" />
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Total</span>
          <span className="t-stat-sm font-mono text-[var(--p-ink)]">{total}</span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Online (&lt; 5m)</span>
          <span className="t-stat-sm font-mono text-[var(--ok)]">{online}</span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Offline / Alerta</span>
          <span className="t-stat-sm font-mono text-[var(--danger)]">{offline}</span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Padrão</span>
          <span className="t-stat-sm font-mono text-[var(--p-accent)]">05</span>
        </div>
      </div>
    </div>
  );

  return (
    <div id="view-frota-totens" className="space-y-8">
      <PageMasthead
        eyebrow="Hardware & Filiais · Portaria 671"
        title="Frota de Totens & Estações Kiosk"
        lead="Monitoramento de presença de hardware, telemetria de bateria e gestão multi-filiais de terminais REP-P."
        factLabel="totens pareados"
        factValue={total}
        action={
          <div className="flex items-center gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => refetch()}
              disabled={isFetching}
              title="Atualizar Status"
            >
              <RefreshCw className={`w-4 h-4 ${isFetching ? 'animate-spin' : ''}`} />
            </Button>
            <Button
              type="button"
              size="sm"
              onClick={() => {
                setPairResult(null);
                setForm({ empresa_id: 1, nome: '', local_instalacao: '' });
                setIsPairModalOpen(true);
              }}
            >
              <Plus className="w-4 h-4 mr-1.5" />
              Parear Novo Totem
            </Button>
          </div>
        }
        visual={mastheadVisual}
      />

      {feedback && (
        <div
          className={`p-4 rounded-[var(--r-lg)] border text-xs font-medium flex items-center justify-between gap-3 ${
            feedback.type === 'success'
              ? 'bg-[var(--ok)]/10 border-[var(--ok)]/35 text-[var(--ok)]'
              : 'bg-[var(--danger)]/10 border-[var(--danger)]/35 text-[var(--danger)]'
          }`}
        >
          <span>{feedback.text}</span>
          <button type="button" onClick={() => setFeedback(null)} className="cursor-pointer">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      <Card className="rounded-[var(--r-xl)] border-[var(--p-line)] bg-[var(--p-card)] overflow-hidden">
        {totens.length === 0 ? (
          <div className="p-6">
            <EmptyState
              title="Nenhum totem cadastrado na frota"
              description='Clique em "Parear Novo Totem" para adicionar o primeiro tablet.'
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[var(--p-surface)] border-b border-[var(--p-line)] t-label text-[var(--p-muted)]">
                <tr>
                  <th className="py-3 px-4 font-medium">Estação / Nome</th>
                  <th className="py-3 px-4 font-medium">Filial / Endereço</th>
                  <th className="py-3 px-4 font-medium">Status &amp; Telemetria</th>
                  <th className="py-3 px-4 font-medium">Bateria</th>
                  <th className="py-3 px-4 text-right font-medium">Ações</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--p-line)]">
                {totens.map((t) => (
                  <tr key={t.id} className="hover:bg-[var(--p-surface)] transition-colors">
                    <td className="py-3.5 px-4">
                      <div className="flex items-center gap-2">
                        <Tablet className="w-4 h-4 text-[var(--p-accent)]" />
                        <div>
                          <div className="font-semibold text-[var(--p-ink)]">{t.nome}</div>
                          <div className="t-micro text-[var(--p-muted)]">ID: #{t.id}</div>
                        </div>
                      </div>
                    </td>
                    <td className="py-3.5 px-4">
                      <div className="flex items-center gap-1 font-medium text-[var(--p-ink)]">
                        <Building2 className="w-3.5 h-3.5 text-[var(--p-muted)]" />
                        {t.empresa_nome}
                      </div>
                      {t.local_instalacao && (
                        <div className="t-micro text-[var(--p-muted)] flex items-center gap-1 mt-0.5">
                          <MapPin className="w-3 h-3" /> {t.local_instalacao}
                        </div>
                      )}
                    </td>
                    <td className="py-3.5 px-4 t-mono">
                      <StatusChip
                        variant={!t.ativo ? 'neutral' : t.is_online ? 'ok' : 'danger'}
                        label={!t.ativo ? 'Revogado' : t.is_online ? 'Online' : 'Sem sinal (> 5 min)'}
                      />
                      {t.ultimo_ping_at && (
                        <div className="t-micro text-[var(--p-muted)] mt-1 flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          {new Date(t.ultimo_ping_at).toLocaleTimeString('pt-BR')}
                        </div>
                      )}
                    </td>
                    <td className="py-3.5 px-4 t-mono">
                      {t.bateria_nivel != null ? (
                        <div className="flex items-center gap-1 text-[var(--p-ink)]">
                          <Battery className="w-4 h-4 text-[var(--ok)]" />
                          <span>{t.bateria_nivel}%</span>
                        </div>
                      ) : (
                        <span className="text-[var(--p-muted)]">—</span>
                      )}
                    </td>
                    <td className="py-3.5 px-4 text-right">
                      {t.ativo && (
                        <Button
                          type="button"
                          variant="destructive"
                          size="sm"
                          onClick={() => {
                            if (confirm(`Tem certeza que deseja revogar o acesso do totem "${t.nome}"?`)) {
                              revokeMutation.mutate(t.id);
                            }
                          }}
                        >
                          Revogar
                        </Button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {isPairModalOpen && (
        <div
          className="fixed inset-0 z-50 bg-[var(--p-ink)]/60 backdrop-blur-xs flex items-center justify-center p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="w-full max-w-lg rounded-[var(--r-xl)] bg-[var(--p-card)] border border-[var(--p-line)] shadow-[var(--shadow-float)] p-6 space-y-5 max-h-[90vh] overflow-y-auto text-[var(--p-ink)]">
            <div className="flex items-center justify-between border-b pb-3 border-[var(--p-line)]">
              <h2 className="t-h3 text-[var(--p-ink)] flex items-center gap-2">
                <Tablet className="w-4 h-4 text-[var(--p-accent)]" />
                Parear Estação Totem
              </h2>
              <button
                type="button"
                onClick={() => {
                  setIsPairModalOpen(false);
                  setPairResult(null);
                }}
                aria-label="Fechar"
                className="p-1.5 rounded-[var(--r-sm)] text-[var(--p-muted)] hover:bg-[var(--p-surface)] cursor-pointer"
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
                  <label className="block t-micro text-[var(--p-muted)] mb-1">
                    Filial / Estabelecimento Físico *
                  </label>
                  <select
                    value={form.empresa_id}
                    onChange={(e) => setForm({ ...form, empresa_id: Number(e.target.value) })}
                    className={inputClass}
                  >
                    <option value={1}>Matriz / Filial Principal (ID #1)</option>
                  </select>
                </div>

                <div>
                  <label className="block t-micro text-[var(--p-muted)] mb-1">
                    Nome de Identificação da Estação *
                  </label>
                  <input
                    required
                    placeholder="Ex: Totem Portaria Social - Filial Campinas"
                    value={form.nome}
                    onChange={(e) => setForm({ ...form, nome: e.target.value })}
                    className={inputClass}
                  />
                </div>

                <div>
                  <label className="block t-micro text-[var(--p-muted)] mb-1">
                    Local de Instalação (Opcional)
                  </label>
                  <input
                    placeholder="Ex: Térreo, Entrada de Funcionários, Portaria 2"
                    value={form.local_instalacao}
                    onChange={(e) => setForm({ ...form, local_instalacao: e.target.value })}
                    className={inputClass}
                  />
                </div>

                <div className="flex justify-end gap-2 pt-3 border-t border-[var(--p-line)]">
                  <Button type="button" variant="outline" size="sm" onClick={() => setIsPairModalOpen(false)}>
                    Cancelar
                  </Button>
                  <Button type="submit" size="sm" disabled={pairMutation.isPending || !form.nome.trim()}>
                    {pairMutation.isPending ? 'Gerando Credencial…' : 'Gerar Pareamento'}
                  </Button>
                </div>
              </form>
            ) : (
              <div className="space-y-4 text-xs">
                <div className="p-4 rounded-[var(--r-lg)] bg-[var(--ok)]/10 border border-[var(--ok)]/35 text-[var(--ok)] space-y-1">
                  <div className="font-semibold flex items-center gap-1.5">
                    <CheckCircle2 className="w-4 h-4" />
                    Estação Pareada com Sucesso!
                  </div>
                  <p className="text-[11px] text-[var(--p-ink)]">
                    Configure o tablet na portaria acessando a rota <code>/totem</code> e inserindo o token da estação abaixo:
                  </p>
                </div>

                <div className="p-3 rounded-[var(--r-lg)] bg-[var(--p-surface)] border border-[var(--p-line)] space-y-1.5 t-mono">
                  <span className="t-label text-[var(--p-muted)]">Token da Estação (X-Totem-Token)</span>
                  <div className="flex items-center justify-between gap-2 bg-[var(--p-card)] p-2.5 rounded-[var(--r-md)] border border-[var(--p-line)]">
                    <span className="text-xs break-all text-[var(--p-ink)] select-all">
                      {pairResult.token}
                    </span>
                    <button
                      type="button"
                      onClick={handleCopyToken}
                      className="p-1.5 rounded-[var(--r-sm)] border border-[var(--p-line)] hover:bg-[var(--p-surface)] cursor-pointer shrink-0"
                      title="Copiar Token"
                    >
                      <Copy className="w-4 h-4 text-[var(--p-accent)]" />
                    </button>
                  </div>
                  {copied && <span className="text-[var(--ok)] t-micro">Copiado para a área de transferência!</span>}
                </div>

                <div className="flex justify-end pt-2">
                  <Button
                    type="button"
                    size="sm"
                    onClick={() => {
                      setIsPairModalOpen(false);
                      setPairResult(null);
                    }}
                  >
                    Concluir
                  </Button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
