import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { CheckCircle2, Copy, Link2, Plus, UserPlus, X } from 'lucide-react';
import { apiClient } from '@/core/api/client';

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
      const fullUrl = `${window.location.origin}${res.link_candidato}`;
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

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white font-display">
            Admissão Digital
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Links tokenizados single-use para envio pré-admissional de documentos e efetivação ACID em Colaboradores.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setIsModalOpen(true)}
          className="px-4 py-2.5 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold inline-flex items-center gap-1.5 shadow-sm cursor-pointer transition"
        >
          <Plus className="w-4 h-4" />
          <span>Nova Admissão</span>
        </button>
      </div>

      {linkGerado && (
        <Card className="p-4 rounded-2xl border-sky-300 dark:border-sky-800 bg-sky-50/70 dark:bg-sky-950/30 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
          <div className="min-w-0">
            <div className="text-xs font-bold text-sky-900 dark:text-sky-200 flex items-center gap-1.5">
              <Link2 className="w-4 h-4" /> Link de Auto-Preenchimento do Candidato (Single-Use)
            </div>
            <div className="font-mono text-[11px] text-sky-800 dark:text-sky-300 break-all mt-1">
              {linkGerado}
            </div>
          </div>
          <button
            type="button"
            onClick={() => navigator.clipboard?.writeText(linkGerado)}
            className="px-3 py-1.5 rounded-xl bg-[#0284C7] text-white text-xs font-bold inline-flex items-center gap-1 cursor-pointer shrink-0"
          >
            <Copy className="w-3.5 h-3.5" /> Copiar Link
          </button>
        </Card>
      )}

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

      <Card className="p-5 rounded-3xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] space-y-4">
        <div className="flex flex-wrap gap-1.5">
          {['TODOS', 'AGUARDANDO_CANDIDATO', 'SUBMETIDO', 'EFETIVADO'].map((st) => (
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
              {st === 'TODOS' ? 'Todos' : st}
            </button>
          ))}
        </div>

        {isLoading ? (
          <div className="py-10 text-center text-xs text-slate-400">Carregando processos admissionais...</div>
        ) : processos.length === 0 ? (
          <div className="py-10 text-center text-xs text-slate-400 flex flex-col items-center gap-2">
            <UserPlus className="w-8 h-8 opacity-40" />
            <span>Nenhum processo de admissão digital criado.</span>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200 dark:border-[#1E2D44] text-[11px] font-mono uppercase text-slate-400">
                  <th className="py-2.5 px-3">Candidato</th>
                  <th className="py-2.5 px-3">Vaga / Previsão</th>
                  <th className="py-2.5 px-3">Envio do Candidato</th>
                  <th className="py-2.5 px-3">Status</th>
                  <th className="py-2.5 px-3 text-right">Ação</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-[#1E2D44]">
                {processos.map((p) => (
                  <tr key={p.id}>
                    <td className="py-3 px-3">
                      <div className="font-bold text-slate-900 dark:text-white">{p.nome_candidato}</div>
                      <div className="font-mono text-[11px] text-slate-400">{p.email_candidato}</div>
                    </td>
                    <td className="py-3 px-3">
                      <div className="font-semibold">
                        {p.cargo} · {p.departamento}
                      </div>
                      <div className="font-mono text-[11px] text-slate-400">
                        Início: {p.data_inicio_prevista} · {p.tipo_contrato} ({p.escala_tipo})
                      </div>
                    </td>
                    <td className="py-3 px-3 font-mono text-[11px] text-slate-500">
                      {p.dados_preenchidos?.cpf_mascarado ? (
                        <div>
                          CPF {p.dados_preenchidos.cpf_mascarado} · {p.documentos_enviados?.length ?? 0} doc(s)
                        </div>
                      ) : (
                        <span>Aguardando candidato</span>
                      )}
                    </td>
                    <td className="py-3 px-3">
                      <Badge variant="outline" className="font-mono text-[10px]">
                        {p.status}
                      </Badge>
                    </td>
                    <td className="py-3 px-3 text-right">
                      {p.status === 'SUBMETIDO' && (
                        <button
                          type="button"
                          onClick={() => efetivarMutation.mutate(p.id)}
                          disabled={efetivarMutation.isPending}
                          className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-[11px] font-bold inline-flex items-center gap-1 cursor-pointer"
                        >
                          <CheckCircle2 className="w-3.5 h-3.5" /> Efetivar Colaborador
                        </button>
                      )}
                      {p.status === 'EFETIVADO' && (
                        <span className="font-mono text-[11px] text-emerald-600 dark:text-emerald-400">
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
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-extrabold text-slate-900 dark:text-white">
                Novo Convite de Admissão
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
              <input
                type="text"
                placeholder="Nome completo do candidato"
                value={nome}
                onChange={(e) => setNome(e.target.value)}
                className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
              />
              <input
                type="email"
                placeholder="E-mail pessoal do candidato"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
              />
              <div className="grid grid-cols-2 gap-3">
                <input
                  type="text"
                  placeholder="Cargo"
                  value={cargo}
                  onChange={(e) => setCargo(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
                />
                <input
                  type="text"
                  placeholder="Departamento"
                  value={departamento}
                  onChange={(e) => setDepartamento(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <input
                  type="number"
                  placeholder="Salário proposto"
                  value={salario}
                  onChange={(e) => setSalario(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 font-mono text-slate-900 dark:text-white"
                />
                <input
                  type="date"
                  value={dataInicio}
                  onChange={(e) => setDataInicio(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 font-mono text-slate-900 dark:text-white"
                />
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setIsModalOpen(false)}
                className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] text-xs font-semibold cursor-pointer"
              >
                Cancelar
              </button>
              <button
                type="button"
                disabled={!nome.trim() || !email.trim() || !cargo.trim() || criarMutation.isPending}
                onClick={() => criarMutation.mutate()}
                className="px-4 py-2 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold cursor-pointer disabled:opacity-40"
              >
                {criarMutation.isPending ? 'Gerando Link...' : 'Gerar Convite'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
