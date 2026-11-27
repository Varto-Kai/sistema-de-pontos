import React, { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  UserPlus,
  Search,
  Edit3,
  UserX,
  CheckCircle2,
  AlertTriangle,
  ShieldAlert,
  Building2,
  Phone,
  Mail,
  X,
  Camera,
  KeyRound,
  ShieldCheck,
} from 'lucide-react';
import { apiClient, ApiError } from '@/core/api/client';
import { useAuthStore } from '@/core/auth/auth-store';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { PageMasthead } from '@/components/cockpit/PageMasthead';
import { StatusChip } from '@/components/cockpit/StatusChip';
import { EmptyState } from '@/components/cockpit/EmptyState';
import { Skeleton } from '@/components/cockpit/Skeleton';

export interface ColaboradorItem {
  id: number;
  nome: string;
  cpf_mascarado: string;
  matricula: string;
  email: string | null;
  telefone?: string | null;
  cargo: string;
  departamento: string;
  escala_tipo: string;
  jornada_diaria_minutos: number;
  horario_entrada: string;
  horario_saida: string;
  gestor_id: number | null;
  gestor_nome?: string | null;
  data_admissao?: string | null;
  data_nascimento?: string | null;
  status_contratual: 'ATIVO' | 'FERIAS' | 'AFASTADO' | 'DESLIGADO';
  data_desligamento?: string | null;
  tipo_contrato: string;
  salario_base?: number | null;
}

const STATUS_VARIANT: Record<string, 'ok' | 'info' | 'warn' | 'danger' | 'neutral'> = {
  ATIVO: 'ok',
  FERIAS: 'info',
  AFASTADO: 'warn',
  DESLIGADO: 'danger',
};

export const ColaboradoresPage: React.FC = () => {
  const { user } = useAuthStore();
  const isAdmin = user?.role === 'admin';
  const queryClient = useQueryClient();

  const [busca, setBusca] = useState('');
  const [statusFiltro, setStatusFiltro] = useState('TODOS');
  const [departamentoFiltro, setDepartamentoFiltro] = useState('TODOS');
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [editingColab, setEditingColab] = useState<ColaboradorItem | null>(null);
  const [statusModalColab, setStatusModalColab] = useState<ColaboradorItem | null>(null);
  const [bioModalColab, setBioModalColab] = useState<ColaboradorItem | null>(null);
  const [bioPinInput, setBioPinInput] = useState('');
  const [bioFotoPreview, setBioFotoPreview] = useState<string | null>(null);
  const [bioLgpdConsent, setBioLgpdConsent] = useState(false);

  const [form, setForm] = useState({
    nome: '',
    cpf: '',
    email: '',
    telefone: '',
    cargo: 'Analista',
    departamento: 'Operações',
    gestor_id: '',
    tipo_contrato: 'CLT',
    escala_tipo: '5x2',
    data_admissao: new Date().toISOString().slice(0, 10),
    salario_base: '',
    enviar_convite: true,
    role_convite: 'colaborador',
  });

  const [editForm, setEditForm] = useState({
    nome: '',
    email: '',
    telefone: '',
    cargo: '',
    departamento: '',
    escala_tipo: '5x2',
    tipo_contrato: 'CLT',
    salario_base: '',
  });

  const [novoStatus, setNovoStatus] = useState<'ATIVO' | 'FERIAS' | 'AFASTADO' | 'DESLIGADO'>('ATIVO');
  const [motivoStatus, setMotivoStatus] = useState('');

  const { data: colaboradores = [], isLoading } = useQuery<ColaboradorItem[]>({
    queryKey: ['colaboradores', statusFiltro, departamentoFiltro, busca],
    queryFn: () => {
      const qs = new URLSearchParams();
      if (statusFiltro !== 'TODOS') qs.set('status', statusFiltro);
      if (departamentoFiltro !== 'TODOS') qs.set('departamento', departamentoFiltro);
      if (busca.trim()) qs.set('busca', busca.trim());
      const s = qs.toString();
      return apiClient<ColaboradorItem[]>(`/api/colaboradores${s ? `?${s}` : ''}`);
    },
  });

  const departamentos = useMemo(() => {
    const set = new Set<string>();
    colaboradores.forEach((c) => {
      if (c.departamento) set.add(c.departamento);
    });
    return Array.from(set).sort();
  }, [colaboradores]);

  const contadores = useMemo(() => {
    return {
      total: colaboradores.length,
      ativos: colaboradores.filter((c) => c.status_contratual === 'ATIVO').length,
      ferias: colaboradores.filter((c) => c.status_contratual === 'FERIAS').length,
      afastados: colaboradores.filter((c) => c.status_contratual === 'AFASTADO').length,
      desligados: colaboradores.filter((c) => c.status_contratual === 'DESLIGADO').length,
    };
  }, [colaboradores]);

  const createMutation = useMutation({
    mutationFn: () =>
      apiClient('/api/colaboradores', {
        method: 'POST',
        body: JSON.stringify({
          nome: form.nome,
          cpf: form.cpf,
          email: form.email || null,
          telefone: form.telefone || null,
          cargo: form.cargo,
          departamento: form.departamento,
          gestor_id: form.gestor_id ? Number(form.gestor_id) : null,
          tipo_contrato: form.tipo_contrato,
          escala_tipo: form.escala_tipo,
          data_admissao: form.data_admissao || null,
          salario_base: form.salario_base ? Number(form.salario_base) : null,
          enviar_convite: form.enviar_convite,
          role_convite: form.role_convite,
        }),
      }),
    onSuccess: (res) => {
      setFeedback({
        type: 'success',
        text: `Colaborador ${res.nome} (${res.matricula}) cadastrado com sucesso.${res.convite ? ' Convite de onboarding emitido.' : ''}`,
      });
      setIsCreateOpen(false);
      setForm({
        nome: '',
        cpf: '',
        email: '',
        telefone: '',
        cargo: 'Analista',
        departamento: 'Operações',
        gestor_id: '',
        tipo_contrato: 'CLT',
        escala_tipo: '5x2',
        data_admissao: new Date().toISOString().slice(0, 10),
        salario_base: '',
        enviar_convite: true,
        role_convite: 'colaborador',
      });
      queryClient.invalidateQueries({ queryKey: ['colaboradores'] });
    },
    onError: (err: ApiError) => setFeedback({ type: 'error', text: err.message }),
  });

  const updateMutation = useMutation({
    mutationFn: () => {
      if (!editingColab) throw new Error('Colaborador não selecionado');
      return apiClient(`/api/colaboradores/${editingColab.id}`, {
        method: 'PUT',
        body: JSON.stringify({
          nome: editForm.nome,
          email: editForm.email || null,
          telefone: editForm.telefone || null,
          cargo: editForm.cargo,
          departamento: editForm.departamento,
          escala_tipo: editForm.escala_tipo,
          tipo_contrato: editForm.tipo_contrato,
          salario_base: editForm.salario_base ? Number(editForm.salario_base) : null,
        }),
      });
    },
    onSuccess: (res) => {
      setFeedback({ type: 'success', text: `Dados de ${res.nome} atualizados com auditoria LGPD.` });
      setEditingColab(null);
      queryClient.invalidateQueries({ queryKey: ['colaboradores'] });
    },
    onError: (err: ApiError) => setFeedback({ type: 'error', text: err.message }),
  });

  const statusMutation = useMutation({
    mutationFn: () => {
      if (!statusModalColab) throw new Error('Colaborador não selecionado');
      return apiClient(`/api/colaboradores/${statusModalColab.id}/status`, {
        method: 'PATCH',
        body: JSON.stringify({
          status: novoStatus,
          motivo: motivoStatus || null,
        }),
      });
    },
    onSuccess: (res) => {
      setFeedback({
        type: 'success',
        text:
          res.status_contratual === 'DESLIGADO'
            ? `Colaborador ${res.nome} desligado e acessos/tokens revogados imediatamente.`
            : `Status de ${res.nome} alterado para ${res.status_contratual}.`,
      });
      setStatusModalColab(null);
      setMotivoStatus('');
      queryClient.invalidateQueries({ queryKey: ['colaboradores'] });
    },
    onError: (err: ApiError) => setFeedback({ type: 'error', text: err.message }),
  });

  const { data: bioStatus, refetch: refetchBioStatus } = useQuery<{
    tem_biometria: boolean;
    tem_pin: boolean;
    atualizado_em: string | null;
  }>({
    queryKey: ['biometria-status', bioModalColab?.id],
    queryFn: () => apiClient(`/api/colaboradores/${bioModalColab?.id}/biometria-status`),
    enabled: !!bioModalColab,
  });

  const pinMutation = useMutation({
    mutationFn: async () => {
      if (!bioModalColab) return;
      return apiClient(`/api/colaboradores/${bioModalColab.id}/pin`, {
        method: 'POST',
        body: JSON.stringify({ pin: bioPinInput }),
      });
    },
    onSuccess: () => {
      setFeedback({ type: 'success', text: 'PIN numérico de ponto atualizado com sucesso!' });
      setBioPinInput('');
      refetchBioStatus();
    },
    onError: (err: ApiError) => setFeedback({ type: 'error', text: err.message }),
  });

  const bioMutation = useMutation({
    mutationFn: async () => {
      if (!bioModalColab || !bioFotoPreview) return;
      return apiClient(`/api/colaboradores/${bioModalColab.id}/biometria`, {
        method: 'POST',
        body: JSON.stringify({
          foto_base64: bioFotoPreview,
          consentimento_lgpd: bioLgpdConsent,
        }),
      });
    },
    onSuccess: () => {
      setFeedback({ type: 'success', text: 'Biometria facial cadastrada com sucesso sob consentimento LGPD!' });
      setBioFotoPreview(null);
      setBioLgpdConsent(false);
      refetchBioStatus();
    },
    onError: (err: ApiError) => setFeedback({ type: 'error', text: err.message }),
  });

  const openEditModal = (c: ColaboradorItem) => {
    setEditingColab(c);
    setEditForm({
      nome: c.nome,
      email: c.email || '',
      telefone: c.telefone || '',
      cargo: c.cargo,
      departamento: c.departamento,
      escala_tipo: c.escala_tipo || '5x2',
      tipo_contrato: c.tipo_contrato || 'CLT',
      salario_base: c.salario_base != null ? String(c.salario_base) : '',
    });
  };

  const inputClass =
    'w-full px-3 py-2 rounded-[var(--r-md)] border border-[var(--p-line)] bg-[var(--p-surface)] text-xs text-[var(--p-ink)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]';

  const mastheadVisual = (
    <div className="p-4 space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-[var(--p-line)]">
        <span className="t-label text-[var(--p-muted)]">Quadro Funcional</span>
        <span className="t-micro text-[var(--p-accent)]">{contadores.total} registros</span>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Ativos</span>
          <span className="t-stat-sm font-mono text-[var(--ok)]">{contadores.ativos}</span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Em Férias</span>
          <span className="t-stat-sm font-mono text-[var(--info)]">{contadores.ferias}</span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Afastados</span>
          <span className="t-stat-sm font-mono text-[var(--warn)]">{contadores.afastados}</span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Desligados</span>
          <span className="t-stat-sm font-mono text-[var(--danger)]">{contadores.desligados}</span>
        </div>
      </div>
    </div>
  );

  return (
    <div id="view-colaboradores" className="space-y-8">
      <PageMasthead
        eyebrow="Pessoas & Contratos · RH"
        title="Diretório & Ciclo Contratual"
        lead="Gestão unificada de quadro funcional, escalas, salários, biometria facial e revogação instantânea no desligamento."
        factLabel="colaboradores no quadro"
        factValue={contadores.total}
        action={
          isAdmin ? (
            <Button type="button" id="btn-novo-colaborador" size="sm" onClick={() => setIsCreateOpen(true)}>
              <UserPlus className="w-4 h-4 mr-1.5" />
              Novo Colaborador
            </Button>
          ) : (
            <StatusChip variant="info" label="Visualização de equipe" />
          )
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
          <div className="flex items-center gap-2">
            {feedback.type === 'success' ? (
              <CheckCircle2 className="w-4 h-4 shrink-0" />
            ) : (
              <AlertTriangle className="w-4 h-4 shrink-0" />
            )}
            <span>{feedback.text}</span>
          </div>
          <button type="button" onClick={() => setFeedback(null)} className="hover:underline cursor-pointer">
            Fechar
          </button>
        </div>
      )}

      <Card className="p-4 rounded-[var(--r-xl)] border-[var(--p-line)] bg-[var(--p-card)]">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div className="relative">
            <Search className="w-4 h-4 text-[var(--p-muted)] absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={busca}
              onChange={(e) => setBusca(e.target.value)}
              placeholder="Buscar nome, matrícula, e-mail ou CPF..."
              className={`${inputClass} pl-9`}
            />
          </div>

          <select
            value={statusFiltro}
            onChange={(e) => setStatusFiltro(e.target.value)}
            className={inputClass}
          >
            <option value="TODOS">Todos os Status Contratuais</option>
            <option value="ATIVO">Ativos</option>
            <option value="FERIAS">Em Férias</option>
            <option value="AFASTADO">Afastados</option>
            <option value="DESLIGADO">Desligados</option>
          </select>

          <select
            value={departamentoFiltro}
            onChange={(e) => setDepartamentoFiltro(e.target.value)}
            className={inputClass}
          >
            <option value="TODOS">Todos os Departamentos</option>
            {departamentos.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>
        </div>
      </Card>

      <Card className="rounded-[var(--r-xl)] overflow-hidden border-[var(--p-line)] bg-[var(--p-card)]">
        {isLoading ? (
          <div className="p-6 space-y-2">
            <Skeleton className="h-12" />
            <Skeleton className="h-12" />
          </div>
        ) : colaboradores.length === 0 ? (
          <div className="p-6">
            <EmptyState
              title="Nenhum colaborador encontrado"
              description="Nenhum colaborador encontrado para os filtros aplicados."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-[var(--p-line)] t-label text-[var(--p-muted)] bg-[var(--p-surface)]">
                  <th className="py-3.5 px-4 font-medium">Colaborador</th>
                  <th className="py-3.5 px-4 font-medium">Matrícula / CPF</th>
                  <th className="py-3.5 px-4 font-medium">Cargo &amp; Área</th>
                  <th className="py-3.5 px-4 font-medium">Contrato &amp; Escala</th>
                  {isAdmin && <th className="py-3.5 px-4 font-medium">Salário Base</th>}
                  <th className="py-3.5 px-4 font-medium">Status</th>
                  {isAdmin && <th className="py-3.5 px-4 text-right font-medium">Ações</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--p-line)] text-xs">
                {colaboradores.map((c) => (
                  <tr key={c.id} className="hover:bg-[var(--p-surface)] transition-colors">
                    <td className="py-3.5 px-4">
                      <div className="font-semibold text-[var(--p-ink)]">{c.nome}</div>
                      <div className="t-micro text-[var(--p-muted)] flex items-center gap-2 mt-0.5 flex-wrap">
                        {c.email && (
                          <span className="inline-flex items-center gap-1">
                            <Mail className="w-3 h-3" /> {c.email}
                          </span>
                        )}
                        {c.telefone && (
                          <span className="inline-flex items-center gap-1">
                            <Phone className="w-3 h-3" /> {c.telefone}
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="py-3.5 px-4 t-mono">
                      <div className="font-medium text-[var(--p-ink)]">{c.matricula}</div>
                      <div className="t-micro text-[var(--p-muted)]">{c.cpf_mascarado}</div>
                    </td>
                    <td className="py-3.5 px-4">
                      <div className="font-medium text-[var(--p-ink)]">{c.cargo}</div>
                      <div className="t-micro text-[var(--p-muted)] flex items-center gap-1 mt-0.5">
                        <Building2 className="w-3 h-3" /> {c.departamento}
                      </div>
                    </td>
                    <td className="py-3.5 px-4 t-mono">
                      <Badge variant="outline" className="t-micro">
                        {c.tipo_contrato} · {c.escala_tipo}
                      </Badge>
                      {c.data_admissao && (
                        <div className="t-micro text-[var(--p-muted)] mt-1">Adm: {c.data_admissao}</div>
                      )}
                    </td>
                    {isAdmin && (
                      <td className="py-3.5 px-4 t-mono font-semibold text-[var(--p-ink)]">
                        {c.salario_base != null
                          ? `R$ ${Number(c.salario_base).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}`
                          : '—'}
                      </td>
                    )}
                    <td className="py-3.5 px-4">
                      <StatusChip
                        variant={STATUS_VARIANT[c.status_contratual] || 'neutral'}
                        label={c.status_contratual}
                      />
                    </td>
                    {isAdmin && (
                      <td className="py-3.5 px-4 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={() => {
                              setBioModalColab(c);
                              setBioPinInput('');
                              setBioFotoPreview(null);
                              setBioLgpdConsent(false);
                            }}
                            title="Gerenciar Biometria Facial e PIN de Ponto"
                          >
                            <Camera className="w-3 h-3 mr-1" /> Biometria / PIN
                          </Button>
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={() => openEditModal(c)}
                          >
                            <Edit3 className="w-3 h-3 mr-1" /> Editar
                          </Button>
                          <Button
                            type="button"
                            variant="destructive"
                            size="sm"
                            onClick={() => {
                              setStatusModalColab(c);
                              setNovoStatus(c.status_contratual);
                            }}
                          >
                            <UserX className="w-3 h-3 mr-1" /> Status
                          </Button>
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {isCreateOpen && (
        <div
          className="fixed inset-0 z-50 bg-[var(--p-ink)]/60 backdrop-blur-xs flex items-center justify-center p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="w-full max-w-2xl rounded-[var(--r-xl)] bg-[var(--p-card)] border border-[var(--p-line)] shadow-[var(--shadow-float)] p-6 max-h-[90vh] overflow-y-auto space-y-5 text-[var(--p-ink)]">
            <div className="flex items-center justify-between">
              <h2 className="t-h3 text-[var(--p-ink)]">Cadastrar Novo Colaborador</h2>
              <button
                type="button"
                onClick={() => setIsCreateOpen(false)}
                aria-label="Fechar"
                className="p-1.5 rounded-[var(--r-sm)] text-[var(--p-muted)] hover:bg-[var(--p-surface)] cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                createMutation.mutate();
              }}
              className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs"
            >
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Nome Completo *</label>
                <input
                  required
                  value={form.nome}
                  onChange={(e) => setForm({ ...form, nome: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">CPF (11 dígitos) *</label>
                <input
                  required
                  value={form.cpf}
                  onChange={(e) => setForm({ ...form, cpf: e.target.value })}
                  placeholder="000.000.000-00"
                  className={`${inputClass} t-mono`}
                />
              </div>
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">E-mail Corporativo</label>
                <input
                  type="email"
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Telefone</label>
                <input
                  value={form.telefone}
                  onChange={(e) => setForm({ ...form, telefone: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Cargo *</label>
                <input
                  required
                  value={form.cargo}
                  onChange={(e) => setForm({ ...form, cargo: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Departamento *</label>
                <input
                  required
                  value={form.departamento}
                  onChange={(e) => setForm({ ...form, departamento: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Tipo de Contrato</label>
                <select
                  value={form.tipo_contrato}
                  onChange={(e) => setForm({ ...form, tipo_contrato: e.target.value })}
                  className={inputClass}
                >
                  <option value="CLT">CLT</option>
                  <option value="ESTAGIO">Estágio</option>
                  <option value="TEMPORARIO">Temporário</option>
                  <option value="APRENDIZ">Jovem Aprendiz</option>
                  <option value="PJ_ISENTO">PJ Isento</option>
                </select>
              </div>
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Escala</label>
                <select
                  value={form.escala_tipo}
                  onChange={(e) => setForm({ ...form, escala_tipo: e.target.value })}
                  className={inputClass}
                >
                  <option value="5x2">5x2 Comercial</option>
                  <option value="6x1">6x1 Operacional</option>
                  <option value="12x36">12x36 Plantão</option>
                </select>
              </div>
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Data de Admissão</label>
                <input
                  type="date"
                  value={form.data_admissao}
                  onChange={(e) => setForm({ ...form, data_admissao: e.target.value })}
                  className={`${inputClass} t-mono`}
                />
              </div>
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Salário Base (R$)</label>
                <input
                  type="number"
                  step="0.01"
                  value={form.salario_base}
                  onChange={(e) => setForm({ ...form, salario_base: e.target.value })}
                  placeholder="Ex: 4500.00"
                  className={`${inputClass} t-mono`}
                />
              </div>
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Gestor Direto</label>
                <select
                  value={form.gestor_id}
                  onChange={(e) => setForm({ ...form, gestor_id: e.target.value })}
                  className={inputClass}
                >
                  <option value="">Sem gestor atribuído</option>
                  {colaboradores.map((g) => (
                    <option key={g.id} value={g.id}>
                      {g.nome} ({g.cargo})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Perfil de Acesso (Convite)</label>
                <select
                  value={form.role_convite}
                  onChange={(e) => setForm({ ...form, role_convite: e.target.value })}
                  className={inputClass}
                >
                  <option value="colaborador">Colaborador</option>
                  <option value="gestor">Gestor</option>
                  <option value="admin">Admin / RH</option>
                </select>
              </div>

              <label className="sm:col-span-2 flex items-center gap-2 pt-1 cursor-pointer text-[var(--p-ink)]">
                <input
                  type="checkbox"
                  checked={form.enviar_convite}
                  onChange={(e) => setForm({ ...form, enviar_convite: e.target.checked })}
                  className="accent-[var(--p-accent)]"
                />
                <span>Enviar convite criptográfico de onboarding imediatamente para o e-mail informado</span>
              </label>

              <div className="sm:col-span-2 flex justify-end gap-2 pt-3 border-t border-[var(--p-line)]">
                <Button type="button" variant="outline" size="sm" onClick={() => setIsCreateOpen(false)}>
                  Cancelar
                </Button>
                <Button type="submit" size="sm" disabled={createMutation.isPending}>
                  {createMutation.isPending ? 'Salvando...' : 'Salvar Colaborador'}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {editingColab && (
        <div
          className="fixed inset-0 z-50 bg-[var(--p-ink)]/60 backdrop-blur-xs flex items-center justify-center p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="w-full max-w-lg rounded-[var(--r-xl)] bg-[var(--p-card)] border border-[var(--p-line)] shadow-[var(--shadow-float)] p-6 space-y-4 text-[var(--p-ink)]">
            <div className="flex items-center justify-between">
              <h2 className="t-h3 text-[var(--p-ink)]">Editar {editingColab.nome}</h2>
              <button
                type="button"
                onClick={() => setEditingColab(null)}
                aria-label="Fechar"
                className="p-1.5 rounded-[var(--r-sm)] text-[var(--p-muted)] hover:bg-[var(--p-surface)] cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                updateMutation.mutate();
              }}
              className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs"
            >
              <div className="sm:col-span-2">
                <label className="block t-micro text-[var(--p-muted)] mb-1">Nome</label>
                <input
                  value={editForm.nome}
                  onChange={(e) => setEditForm({ ...editForm, nome: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Cargo</label>
                <input
                  value={editForm.cargo}
                  onChange={(e) => setEditForm({ ...editForm, cargo: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Departamento</label>
                <input
                  value={editForm.departamento}
                  onChange={(e) => setEditForm({ ...editForm, departamento: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">E-mail</label>
                <input
                  value={editForm.email}
                  onChange={(e) => setEditForm({ ...editForm, email: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Salário Base (R$)</label>
                <input
                  type="number"
                  step="0.01"
                  value={editForm.salario_base}
                  onChange={(e) => setEditForm({ ...editForm, salario_base: e.target.value })}
                  className={`${inputClass} t-mono`}
                />
              </div>
              <div className="sm:col-span-2 flex justify-end gap-2 pt-3 border-t border-[var(--p-line)]">
                <Button type="button" variant="outline" size="sm" onClick={() => setEditingColab(null)}>
                  Cancelar
                </Button>
                <Button type="submit" size="sm" disabled={updateMutation.isPending}>
                  Atualizar
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {statusModalColab && (
        <div
          className="fixed inset-0 z-50 bg-[var(--p-ink)]/60 backdrop-blur-xs flex items-center justify-center p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="w-full max-w-md rounded-[var(--r-xl)] bg-[var(--p-card)] border border-[var(--p-line)] shadow-[var(--shadow-float)] p-6 space-y-4 text-[var(--p-ink)]">
            <div className="flex items-center justify-between">
              <h2 className="t-h3 text-[var(--p-ink)]">Alterar Status — {statusModalColab.nome}</h2>
              <button
                type="button"
                onClick={() => setStatusModalColab(null)}
                aria-label="Fechar"
                className="p-1.5 rounded-[var(--r-sm)] text-[var(--p-muted)] hover:bg-[var(--p-surface)] cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Novo Status Contratual</label>
                <select
                  value={novoStatus}
                  onChange={(e) => setNovoStatus(e.target.value as any)}
                  className={inputClass}
                >
                  <option value="ATIVO">ATIVO</option>
                  <option value="FERIAS">FERIAS</option>
                  <option value="AFASTADO">AFASTADO</option>
                  <option value="DESLIGADO">DESLIGADO</option>
                </select>
              </div>

              {novoStatus === 'DESLIGADO' && (
                <div className="p-3 rounded-[var(--r-lg)] bg-[var(--danger)]/10 border border-[var(--danger)]/35 text-[var(--danger)] flex items-start gap-2">
                  <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>
                    Ao confirmar o desligamento, o usuário será inativado, sessões JWT serão revogadas via token_version e credenciais offline serão invalidadas imediatamente.
                  </span>
                </div>
              )}

              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">
                  Motivo / Observação (Auditoria)
                </label>
                <input
                  value={motivoStatus}
                  onChange={(e) => setMotivoStatus(e.target.value)}
                  placeholder="Ex: Rescisão contratual / Retorno de licença"
                  className={inputClass}
                />
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-[var(--p-line)] text-xs">
              <Button type="button" variant="outline" size="sm" onClick={() => setStatusModalColab(null)}>
                Cancelar
              </Button>
              <Button
                type="button"
                variant={novoStatus === 'DESLIGADO' ? 'destructive' : 'default'}
                size="sm"
                disabled={statusMutation.isPending}
                onClick={() => statusMutation.mutate()}
              >
                Confirmar Status
              </Button>
            </div>
          </div>
        </div>
      )}

      {bioModalColab && (
        <div
          className="fixed inset-0 z-50 bg-[var(--p-ink)]/60 backdrop-blur-xs flex items-center justify-center p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="w-full max-w-lg rounded-[var(--r-xl)] bg-[var(--p-card)] border border-[var(--p-line)] shadow-[var(--shadow-float)] p-6 space-y-5 max-h-[90vh] overflow-y-auto text-[var(--p-ink)]">
            <div className="flex items-center justify-between border-b pb-3 border-[var(--p-line)]">
              <div>
                <h2 className="t-h3 text-[var(--p-ink)] flex items-center gap-2">
                  <Camera className="w-4 h-4 text-[var(--p-accent)]" />
                  Biometria Facial &amp; PIN — {bioModalColab.nome}
                </h2>
                <p className="t-micro text-[var(--p-muted)] mt-0.5">
                  Autenticação touchless para totens de autoatendimento e contingência Portaria 671
                </p>
              </div>
              <button
                type="button"
                onClick={() => setBioModalColab(null)}
                aria-label="Fechar"
                className="p-1.5 rounded-[var(--r-sm)] text-[var(--p-muted)] hover:bg-[var(--p-surface)] cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="p-3 rounded-[var(--r-lg)] bg-[var(--p-surface)] border border-[var(--p-line)] space-y-1">
                <span className="t-label text-[var(--p-muted)]">Biometria Facial</span>
                <div>
                  <StatusChip
                    variant={bioStatus?.tem_biometria ? 'ok' : 'warn'}
                    label={bioStatus?.tem_biometria ? 'Cadastrada' : 'Não cadastrada'}
                  />
                </div>
              </div>

              <div className="p-3 rounded-[var(--r-lg)] bg-[var(--p-surface)] border border-[var(--p-line)] space-y-1">
                <span className="t-label text-[var(--p-muted)]">PIN de Ponto</span>
                <div>
                  <StatusChip
                    variant={bioStatus?.tem_pin ? 'ok' : 'neutral'}
                    label={bioStatus?.tem_pin ? 'Ativo' : 'Não configurado'}
                  />
                </div>
              </div>
            </div>

            <div className="p-4 rounded-[var(--r-lg)] border border-[var(--p-line)] bg-[var(--p-surface)] space-y-3 text-xs">
              <span className="font-semibold flex items-center gap-1.5 text-[var(--p-ink)]">
                <KeyRound className="w-3.5 h-3.5 text-[var(--p-accent)]" />
                Definir PIN Numérico (4 a 6 dígitos)
              </span>
              <div className="flex items-center gap-2">
                <input
                  type="password"
                  maxLength={6}
                  placeholder="Ex: 1234"
                  value={bioPinInput}
                  onChange={(e) => setBioPinInput(e.target.value.replace(/\D/g, ''))}
                  className="flex-1 px-3 py-2 rounded-[var(--r-md)] t-mono text-center tracking-widest text-base border border-[var(--p-line)] bg-[var(--p-card)] text-[var(--p-ink)]"
                />
                <Button
                  type="button"
                  size="sm"
                  disabled={bioPinInput.length < 4 || pinMutation.isPending}
                  onClick={() => pinMutation.mutate()}
                >
                  {pinMutation.isPending ? 'Salvando…' : 'Salvar PIN'}
                </Button>
              </div>
            </div>

            <div className="p-4 rounded-[var(--r-lg)] border border-[var(--p-line)] bg-[var(--p-surface)] space-y-3 text-xs">
              <span className="font-semibold flex items-center gap-1.5 text-[var(--p-ink)]">
                <Camera className="w-3.5 h-3.5 text-[var(--p-accent)]" />
                Foto de Referência para Reconhecimento
              </span>

              <div className="flex flex-col items-center justify-center p-4 rounded-[var(--r-md)] border border-dashed border-[var(--p-line-strong)] bg-[var(--p-card)]">
                {bioFotoPreview ? (
                  <div className="relative">
                    <img
                      src={bioFotoPreview}
                      alt="Selfie"
                      className="w-32 h-32 object-cover rounded-full border-2 border-[var(--p-accent)]"
                    />
                    <button
                      type="button"
                      onClick={() => setBioFotoPreview(null)}
                      aria-label="Remover foto"
                      className="absolute -top-1 -right-1 p-1 bg-[var(--danger)] text-[var(--destructive-foreground)] rounded-full cursor-pointer"
                    >
                      <X className="w-3 h-3" />
                    </button>
                  </div>
                ) : (
                  <label className="cursor-pointer flex flex-col items-center gap-2">
                    <Camera className="w-8 h-8 text-[var(--p-muted)]" />
                    <span className="text-[11px] font-medium text-[var(--p-accent)]">
                      Clique para selecionar foto ou capturar selfie
                    </span>
                    <input
                      type="file"
                      accept="image/*"
                      capture="user"
                      className="hidden"
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (file) {
                          const reader = new FileReader();
                          reader.onload = (evt) => setBioFotoPreview(evt.target?.result as string);
                          reader.readAsDataURL(file);
                        }
                      }}
                    />
                  </label>
                )}
              </div>

              <label className="flex items-start gap-2.5 p-3 rounded-[var(--r-md)] bg-[var(--p-card)] border border-[var(--p-line)] text-[11px] text-[var(--p-muted)] cursor-pointer">
                <input
                  type="checkbox"
                  checked={bioLgpdConsent}
                  onChange={(e) => setBioLgpdConsent(e.target.checked)}
                  className="mt-0.5 rounded accent-[var(--p-accent)]"
                />
                <span className="flex-1 leading-relaxed">
                  <strong className="text-[var(--p-ink)]">Consentimento LGPD (Art. 11):</strong> Autorizo a extração e o tratamento do vetor biométrico facial exclusivamente para fins de autenticação de presença e conformidade trabalhista na Portaria MTP nº 671/2021.
                </span>
              </label>

              <Button
                type="button"
                disabled={!bioFotoPreview || !bioLgpdConsent || bioMutation.isPending}
                onClick={() => bioMutation.mutate()}
                className="w-full"
              >
                <ShieldCheck className="w-4 h-4 mr-1.5" />
                {bioMutation.isPending ? 'Processando Biometria…' : 'Salvar Biometria Facial'}
              </Button>
            </div>

            <div className="flex justify-end pt-2 border-t border-[var(--p-line)]">
              <Button type="button" variant="outline" size="sm" onClick={() => setBioModalColab(null)}>
                Fechar
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
