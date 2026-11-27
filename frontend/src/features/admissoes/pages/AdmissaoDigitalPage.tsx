import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { CheckCircle2, Copy, Link2, Plus, X } from 'lucide-react';
import { apiClient } from '@/core/api/client';
import { PageMasthead } from '@/components/cockpit/PageMasthead';
import { StatusChip } from '@/components/cockpit/StatusChip';
import { EmptyState } from '@/components/cockpit/EmptyState';
import { Skeleton } from '@/components/cockpit/Skeleton';

interface AdmissaoProcesso {
  id: number;
  nome_candidato: string;
  email_candidato: string;
  cargo: string;
  departamento: string;
  tipo_contrato: string;
  escala_tipo: string;
  data_inicio_prevista: string;
  status: string;
  colaborador_id: number | null;
  expira_em: string;
  submetido_em: string | null;
  efetivado_em: string | null;
  dados_preenchidos?: {
    cpf_mascarado?: string;
    telefone?: string;
    data_nascimento?: string;
  };
  documentos_enviados?: Array<{ titulo: string; arquivo_nome: string }>;
}

interface CriarAdmissaoResponse extends AdmissaoProcesso {
  token: string;
  link_candidato: string;
}

export const AdmissaoDigitalPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [statusFiltro, setStatusFiltro] = useState('TODOS');
  const [isModalOpen, setIsModalOpen] = useState(false);

  const [nome, setNome] = useState('');
  const [email, setEmail] = useState('');
  const [cargo, setCargo] = useState('');
  const [departamento, setDepartamento] = useState('Operações');
  const [salario, setSalario] = useState('');
  const [dataInicio, setDataInicio] = useState('2026-12-01');
  const [linkGerado, setLinkGerado] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{ tipo: 'ok' | 'erro'; texto: string } | null>(null);

  const query = statusFiltro === 'TODOS' ? '' : `?status=${statusFiltro}`;
  const { data: processos = [], isLoading } = useQuery<AdmissaoProcesso[]>({
    queryKey: ['admissoes-lista', statusFiltro],
    queryFn: () => apiClient<AdmissaoProcesso[]>(`/api/admissoes${query}`),
  });

  const criarMutation = useMutation({
    mutationFn: () =>
      apiClient<CriarAdmissaoResponse>('/api/admissoes', {
        method: 'POST',
        body: JSON.stringify({
          nome_candidato: nome,
          email_candidato: email,
          cargo,
          departamento,
          salario_proposto: salario ? Number(salario) : undefined,
          data_inicio_prevista: dataInicio,
        }),
      }),
    onSuccess: (res) => {
      const fullUrl = /^https?:\/\//i.test(res.link_candidato)
        ? res.link_candidato
        : `${window.location.origin}${res.link_candidato}`;
      setLinkGerado(fullUrl);
      setIsModalOpen(false);
      setNome('');
      setEmail('');
      setCargo('');
      setSalario('');
      setFeedback({ tipo: 'ok', texto: `Convite de admissão gerado para ${res.nome_candidato}.` });
      queryClient.invalidateQueries({ queryKey: ['admissoes-lista'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const efetivarMutation = useMutation({
    mutationFn: (processoId: number) =>
      apiClient<{ mensagem: string }>(`/api/admissoes/${processoId}/efetivar`, {
        method: 'POST',
        body: JSON.stringify({ enviar_convite: true, role_convite: 'colaborador' }),
      }),
    onSuccess: (res) => {
      setFeedback({ tipo: 'ok', texto: res.mensagem || 'Admissão efetivada com sucesso!' });
      queryClient.invalidateQueries({ queryKey: ['admissoes-lista'] });
      queryClient.invalidateQueries({ queryKey: ['colaboradores-lista'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const inputClass =
    'w-full rounded-[var(--r-md)] border border-[var(--p-line)] bg-[var(--p-surface)] px-3 py-2 text-xs text-[var(--p-ink)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]';

  const submetidosCount = processos.filter((p) => p.status === 'SUBMETIDO').length;
  const efetivadosCount = processos.filter((p) => p.status === 'EFETIVADO').length;

  const mastheadVisual = (
    <div className="p-4 space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-[var(--p-line)]">
        <span className="t-label text-[var(--p-muted)]">Esteira Admissional</span>
        <StatusChip variant={submetidosCount > 0 ? 'info' : 'ok'} label={`${submetidosCount} prontos`} />
      </div>
      <div className="grid grid-cols-3 gap-3">
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Total</span>
          <span className="t-stat-sm font-mono text-[var(--p-ink)]">{processos.length}</span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Submetidos</span>
          <span className="t-stat-sm font-mono text-[var(--info)]">{submetidosCount}</span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Efetivados</span>
          <span className="t-stat-sm font-mono text-[var(--ok)]">{efetivadosCount}</span>
        </div>
      </div>
    </div>
  );

  return (
    <div className="space-y-8">
      <PageMasthead
        eyebrow="Admissão Digital · Single-Use Token"
        title="Admissão Digital"
        lead="Links tokenizados single-use para envio pré-admissional de documentos e efetivação ACID em Colaboradores."
        factLabel="processos em acompanhamento"
        factValue={processos.length}
        action={
          <Button type="button" size="sm" onClick={() => setIsModalOpen(true)}>
            <Plus className="w-4 h-4 mr-1.5" />
            Nova Admissão
          </Button>
        }
        visual={mastheadVisual}
      />

      {linkGerado && (
        <Card className="p-4 rounded-[var(--r-lg)] border-[var(--p-accent)]/40 bg-[var(--p-surface)] flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
          <div className="min-w-0">
            <div className="text-xs font-semibold text-[var(--p-accent)] flex items-center gap-1.5">
              <Link2 className="w-4 h-4" /> Link de Auto-Preenchimento do Candidato (Single-Use)
            </div>
            <div className="t-micro text-[var(--p-ink)] break-all mt-1">{linkGerado}</div>
          </div>
          <Button
            type="button"
            size="sm"
            onClick={() => navigator.clipboard?.writeText(linkGerado)}
            className="shrink-0"
          >
            <Copy className="w-3.5 h-3.5 mr-1.5" /> Copiar Link
          </Button>
        </Card>
      )}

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

      <Card className="p-5 rounded-[var(--r-xl)] border-[var(--p-line)] bg-[var(--p-card)] space-y-4">
        <div className="flex flex-wrap gap-1.5">
          {['TODOS', 'AGUARDANDO_CANDIDATO', 'SUBMETIDO', 'EFETIVADO'].map((st) => (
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
              {st === 'TODOS' ? 'Todos' : st}
            </button>
          ))}
        </div>

        {isLoading ? (
          <div className="space-y-2 py-4">
            <Skeleton className="h-12" />
            <Skeleton className="h-12" />
          </div>
        ) : processos.length === 0 ? (
          <EmptyState
            title="Nenhum processo admissional"
            description="Nenhum processo de admissão digital criado."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-[var(--p-line)] t-label text-[var(--p-muted)]">
                  <th className="py-2.5 px-3 font-medium">Candidato</th>
                  <th className="py-2.5 px-3 font-medium">Vaga / Previsão</th>
                  <th className="py-2.5 px-3 font-medium">Envio do Candidato</th>
                  <th className="py-2.5 px-3 font-medium">Status</th>
                  <th className="py-2.5 px-3 text-right font-medium">Ação</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--p-line)]">
                {processos.map((p) => (
                  <tr key={p.id} className="hover:bg-[var(--p-surface)] transition-colors">
                    <td className="py-3 px-3">
                      <div className="font-semibold text-[var(--p-ink)]">{p.nome_candidato}</div>
                      <div className="t-micro text-[var(--p-muted)]">{p.email_candidato}</div>
                    </td>
                    <td className="py-3 px-3">
                      <div className="font-medium text-[var(--p-ink)]">
                        {p.cargo} · {p.departamento}
                      </div>
                      <div className="t-micro text-[var(--p-muted)]">
                        Início: {p.data_inicio_prevista} · {p.tipo_contrato} ({p.escala_tipo})
                      </div>
                    </td>
                    <td className="py-3 px-3 t-micro text-[var(--p-muted)]">
                      {p.dados_preenchidos?.cpf_mascarado ? (
                        <div>
                          CPF {p.dados_preenchidos.cpf_mascarado} ·{' '}
                          {p.documentos_enviados?.length ?? 0} doc(s)
                        </div>
                      ) : (
                        <span>Aguardando candidato</span>
                      )}
                    </td>
                    <td className="py-3 px-3">
                      <StatusChip
                        variant={
                          p.status === 'EFETIVADO'
                            ? 'ok'
                            : p.status === 'SUBMETIDO'
                            ? 'info'
                            : 'warn'
                        }
                        label={p.status}
                      />
                    </td>
                    <td className="py-3 px-3 text-right">
                      {p.status === 'SUBMETIDO' && (
                        <Button
                          type="button"
                          size="sm"
                          onClick={() => efetivarMutation.mutate(p.id)}
                          disabled={efetivarMutation.isPending}
                        >
                          <CheckCircle2 className="w-3.5 h-3.5 mr-1.5" /> Efetivar Colaborador
                        </Button>
                      )}
                      {p.status === 'EFETIVADO' && (
                        <span className="t-micro text-[var(--ok)]">
                          Colab #{p.colaborador_id}
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {isModalOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-[var(--p-ink)]/60 backdrop-blur-xs p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="w-full max-w-md rounded-[var(--r-xl)] border border-[var(--p-line)] bg-[var(--p-card)] p-6 shadow-[var(--shadow-float)] space-y-4 text-[var(--p-ink)]">
            <div className="flex items-center justify-between">
              <h3 className="t-h3 text-[var(--p-ink)]">Novo Convite de Admissão</h3>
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
              <input
                type="text"
                placeholder="Nome completo do candidato"
                value={nome}
                onChange={(e) => setNome(e.target.value)}
                className={inputClass}
              />
              <input
                type="email"
                placeholder="E-mail pessoal do candidato"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className={inputClass}
              />
              <div className="grid grid-cols-2 gap-3">
                <input
                  type="text"
                  placeholder="Cargo"
                  value={cargo}
                  onChange={(e) => setCargo(e.target.value)}
                  className={inputClass}
                />
                <input
                  type="text"
                  placeholder="Departamento"
                  value={departamento}
                  onChange={(e) => setDepartamento(e.target.value)}
                  className={inputClass}
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <input
                  type="number"
                  placeholder="Salário proposto"
                  value={salario}
                  onChange={(e) => setSalario(e.target.value)}
                  className={`${inputClass} t-mono`}
                />
                <input
                  type="date"
                  value={dataInicio}
                  onChange={(e) => setDataInicio(e.target.value)}
                  className={`${inputClass} t-mono`}
                />
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <Button type="button" variant="outline" size="sm" onClick={() => setIsModalOpen(false)}>
                Cancelar
              </Button>
              <Button
                type="button"
                size="sm"
                disabled={!nome.trim() || !email.trim() || !cargo.trim() || criarMutation.isPending}
                onClick={() => criarMutation.mutate()}
              >
                {criarMutation.isPending ? 'Gerando Link...' : 'Gerar Convite'}
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
