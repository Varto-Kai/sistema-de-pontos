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

export interface ColaboradorItem {
  id: number;
  nome: string;
  cpf_mascarado: string;
  matricula: string;
  email: string | null;
  telefone?: string | null;
  cargo: string;
  departamento: string;
  unidade_id?: number | null;
  setor_id?: number | null;
  equipe_id?: number | null;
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

interface UnidadeItem {
  id: number;
  nome: string;
  codigo: string;
  cidade: string;
  estado: string;
}

interface SetorItem {
  id: number;
  unidade_id: number;
  nome: string;
  codigo: string;
}

interface EquipeItem {
  id: number;
  setor_id: number;
  nome: string;
  codigo: string;
}

interface OrganogramaEstrutura {
  unidades: UnidadeItem[];
  setores: SetorItem[];
  equipes: EquipeItem[];
}

const STATUS_BADGES: Record<string, string> = {
  ATIVO: 'bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border-emerald-500/20',
  FERIAS: 'bg-sky-500/10 text-sky-700 dark:text-sky-300 border-sky-500/20',
  AFASTADO: 'bg-amber-500/10 text-amber-700 dark:text-amber-300 border-amber-500/20',
  DESLIGADO: 'bg-rose-500/10 text-rose-700 dark:text-rose-300 border-rose-500/20',
};

export const ColaboradoresPage: React.FC = () => {
  const { user } = useAuthStore();
  const isAdmin = user?.role === 'admin';
  const queryClient = useQueryClient();

  const [busca, setBusca] = useState('');
  const [statusFiltro, setStatusFiltro] = useState('TODOS');
  const [unidadeFiltro, setUnidadeFiltro] = useState('TODOS');
  const [departamentoFiltro, setDepartamentoFiltro] = useState('TODOS');
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [editingColab, setEditingColab] = useState<ColaboradorItem | null>(null);
  const [statusModalColab, setStatusModalColab] = useState<ColaboradorItem | null>(null);
  const [bioModalColab, setBioModalColab] = useState<ColaboradorItem | null>(null);
  const [bioPinInput, setBioPinInput] = useState('');
  const [bioFotoPreview, setBioFotoPreview] = useState<string | null>(null);
  const [bioLgpdConsent, setBioLgpdConsent] = useState(false);

  // Consulta do organograma corporativo (ADR-008 / FEAT-10)
  const { data: organograma } = useQuery<OrganogramaEstrutura>({
    queryKey: ['organograma-estrutura'],
    queryFn: () => apiClient<OrganogramaEstrutura>('/api/organograma/estrutura'),
  });

  // Create form state
  const [form, setForm] = useState({
    nome: '',
    cpf: '',
    email: '',
    telefone: '',
    cargo: 'Analista',
    departamento: 'Operações',
    unidade_id: '',
    setor_id: '',
    equipe_id: '',
    gestor_id: '',
    tipo_contrato: 'CLT',
    escala_tipo: '5x2',
    data_admissao: new Date().toISOString().slice(0, 10),
    salario_base: '',
    enviar_convite: true,
    role_convite: 'colaborador',
  });

  // Edit form state
  const [editForm, setEditForm] = useState({
    nome: '',
    email: '',
    telefone: '',
    cargo: '',
    departamento: '',
    unidade_id: '',
    setor_id: '',
    equipe_id: '',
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

  const colaboradoresFiltrados = useMemo(() => {
    if (unidadeFiltro === 'TODOS') return colaboradores;
    return colaboradores.filter((c) => c.unidade_id != null && String(c.unidade_id) === unidadeFiltro);
  }, [colaboradores, unidadeFiltro]);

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
          unidade_id: form.unidade_id ? Number(form.unidade_id) : null,
          setor_id: form.setor_id ? Number(form.setor_id) : null,
          equipe_id: form.equipe_id ? Number(form.equipe_id) : null,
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
        unidade_id: '',
        setor_id: '',
        equipe_id: '',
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
          unidade_id: editForm.unidade_id ? Number(editForm.unidade_id) : null,
          setor_id: editForm.setor_id ? Number(editForm.setor_id) : null,
          equipe_id: editForm.equipe_id ? Number(editForm.equipe_id) : null,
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
      unidade_id: c.unidade_id != null ? String(c.unidade_id) : '',
      setor_id: c.setor_id != null ? String(c.setor_id) : '',
      equipe_id: c.equipe_id != null ? String(c.equipe_id) : '',
      escala_tipo: c.escala_tipo || '5x2',
      tipo_contrato: c.tipo_contrato || 'CLT',
      salario_base: c.salario_base != null ? String(c.salario_base) : '',
    });
  };

  return (
    <div id="view-colaboradores" className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
              Diretório & Ciclo Contratual
            </h1>
            <span className="px-2.5 py-0.5 rounded-full text-[11px] font-mono font-semibold bg-[#0EA5E9]/10 text-[#0284C7] dark:text-[#38BDF8] border border-[#0EA5E9]/20">
              {contadores.total} registros
            </span>
          </div>
          <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 mt-1">
            Gestão unificada de quadro funcional, escalas, salários (RH/Admin) e revogação instantânea no desligamento
          </p>
        </div>

        {isAdmin && (
          <button
            type="button"
            id="btn-novo-colaborador"
            onClick={() => setIsCreateOpen(true)}
            className="px-4 py-2.5 rounded-2xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold shadow-lg shadow-[#0284C7]/20 flex items-center gap-2 transition cursor-pointer self-start sm:self-auto"
          >
            <UserPlus className="w-4 h-4" />
            <span>Novo Colaborador</span>
          </button>
        )}
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="p-4 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
          <div className="text-[11px] font-mono uppercase text-slate-400">Ativos</div>
          <div className="text-2xl font-extrabold font-mono text-emerald-600 dark:text-emerald-400 mt-1">
            {contadores.ativos}
          </div>
        </Card>
        <Card className="p-4 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
          <div className="text-[11px] font-mono uppercase text-slate-400">Em Férias</div>
          <div className="text-2xl font-extrabold font-mono text-[#0EA5E9] mt-1">{contadores.ferias}</div>
        </Card>
        <Card className="p-4 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
          <div className="text-[11px] font-mono uppercase text-slate-400">Afastados</div>
          <div className="text-2xl font-extrabold font-mono text-amber-500 mt-1">{contadores.afastados}</div>
        </Card>
        <Card className="p-4 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
          <div className="text-[11px] font-mono uppercase text-slate-400">Desligados</div>
          <div className="text-2xl font-extrabold font-mono text-rose-500 mt-1">{contadores.desligados}</div>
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
          <div className="flex items-center gap-2">
            {feedback.type === 'success' ? (
              <CheckCircle2 className="w-4 h-4 shrink-0" />
            ) : (
              <AlertTriangle className="w-4 h-4 shrink-0" />
            )}
            <span>{feedback.text}</span>
          </div>
          <button onClick={() => setFeedback(null)} className="hover:underline cursor-pointer">
            Fechar
          </button>
        </div>
      )}

      {/* Filtros */}
      <Card className="p-4 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={busca}
              onChange={(e) => setBusca(e.target.value)}
              placeholder="Buscar nome, matrícula, e-mail ou CPF..."
              className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] text-xs focus:outline-none focus:ring-2 focus:ring-[#0EA5E9]"
            />
          </div>

          <select
            value={statusFiltro}
            onChange={(e) => setStatusFiltro(e.target.value)}
            className="px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] text-xs"
          >
            <option value="TODOS">Todos os Status Contratuais</option>
            <option value="ATIVO">Ativos</option>
            <option value="FERIAS">Em Férias</option>
            <option value="AFASTADO">Afastados</option>
            <option value="DESLIGADO">Desligados</option>
          </select>

          <select
            value={unidadeFiltro}
            onChange={(e) => setUnidadeFiltro(e.target.value)}
            className="px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] text-xs"
          >
            <option value="TODOS">Todas as Unidades (Organograma)</option>
            {(organograma?.unidades || []).map((u) => (
              <option key={u.id} value={String(u.id)}>
                {u.nome} ({u.cidade}/{u.estado})
              </option>
            ))}
          </select>

          <select
            value={departamentoFiltro}
            onChange={(e) => setDepartamentoFiltro(e.target.value)}
            className="px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] text-xs"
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

      {/* Tabela */}
      <Card className="rounded-3xl overflow-hidden border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 dark:border-[#1E2D44] text-[11px] font-mono uppercase text-slate-400 bg-slate-50/70 dark:bg-[#131E33]/60">
                <th className="py-3.5 px-4">Colaborador</th>
                <th className="py-3.5 px-4">Matrícula / CPF</th>
                <th className="py-3.5 px-4">Cargo & Área</th>
                <th className="py-3.5 px-4">Contrato & Escala</th>
                {isAdmin && <th className="py-3.5 px-4">Salário Base</th>}
                <th className="py-3.5 px-4">Status</th>
                {isAdmin && <th className="py-3.5 px-4 text-right">Ações</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-[#1E2D44] text-xs">
              {isLoading ? (
                <tr>
                  <td colSpan={isAdmin ? 7 : 5} className="py-10 text-center font-mono text-slate-400">
                    Carregando quadro funcional...
                  </td>
                </tr>
              ) : colaboradoresFiltrados.length === 0 ? (
                <tr>
                  <td colSpan={isAdmin ? 7 : 5} className="py-10 text-center text-slate-400">
                    Nenhum colaborador encontrado para os filtros aplicados.
                  </td>
                </tr>
              ) : (
                colaboradoresFiltrados.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50/70 dark:hover:bg-[#131E33]/50 transition">
                    <td className="py-3.5 px-4">
                      <div className="font-bold text-slate-900 dark:text-white">{c.nome}</div>
                      <div className="text-[11px] text-slate-500 flex items-center gap-2 mt-0.5">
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
                    <td className="py-3.5 px-4 font-mono">
                      <div className="font-semibold text-slate-800 dark:text-slate-200">{c.matricula}</div>
                      <div className="text-[11px] text-slate-400">{c.cpf_mascarado}</div>
                    </td>
                    <td className="py-3.5 px-4">
                      <div className="font-semibold text-slate-800 dark:text-slate-200">{c.cargo}</div>
                      <div className="text-[11px] text-slate-500 flex items-center gap-1 mt-0.5">
                        <Building2 className="w-3 h-3" /> {c.departamento}
                      </div>
                    </td>
                    <td className="py-3.5 px-4 font-mono">
                      <span className="px-2 py-0.5 rounded-lg bg-slate-100 dark:bg-[#131E33] text-slate-700 dark:text-slate-300 text-[11px] font-bold">
                        {c.tipo_contrato} • {c.escala_tipo}
                      </span>
                      {c.data_admissao && (
                        <div className="text-[10px] text-slate-400 mt-1">Adm: {c.data_admissao}</div>
                      )}
                    </td>
                    {isAdmin && (
                      <td className="py-3.5 px-4 font-mono font-bold text-slate-800 dark:text-slate-200">
                        {c.salario_base != null
                          ? `R$ ${Number(c.salario_base).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}`
                          : '—'}
                      </td>
                    )}
                    <td className="py-3.5 px-4">
                      <Badge
                        variant="outline"
                        className={`font-mono text-[10px] ${STATUS_BADGES[c.status_contratual] || ''}`}
                      >
                        {c.status_contratual}
                      </Badge>
                    </td>
                    {isAdmin && (
                      <td className="py-3.5 px-4 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => {
                              setBioModalColab(c);
                              setBioPinInput('');
                              setBioFotoPreview(null);
                              setBioLgpdConsent(false);
                            }}
                            className="px-2.5 py-1.5 rounded-xl border border-[#0EA5E9]/30 bg-[#0EA5E9]/10 text-[#0284C7] dark:text-[#38BDF8] hover:bg-[#0EA5E9]/20 text-[11px] font-semibold inline-flex items-center gap-1 cursor-pointer transition"
                            title="Gerenciar Biometria Facial e PIN de Ponto"
                          >
                            <Camera className="w-3 h-3" /> Biometria / PIN
                          </button>
                          <button
                            type="button"
                            onClick={() => openEditModal(c)}
                            className="px-2.5 py-1.5 rounded-xl border border-slate-200 dark:border-[#1E2D44] hover:border-[#0EA5E9] text-[11px] font-semibold inline-flex items-center gap-1 cursor-pointer"
                          >
                            <Edit3 className="w-3 h-3" /> Editar
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setStatusModalColab(c);
                              setNovoStatus(c.status_contratual);
                            }}
                            className="px-2.5 py-1.5 rounded-xl bg-rose-50 dark:bg-rose-950/40 text-rose-600 dark:text-rose-300 hover:bg-rose-500 hover:text-white text-[11px] font-semibold inline-flex items-center gap-1 cursor-pointer transition"
                          >
                            <UserX className="w-3 h-3" /> Status
                          </button>
                        </div>
                      </td>
                    )}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Modal Criar Colaborador */}
      {isCreateOpen && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-2xl rounded-3xl bg-white dark:bg-[#0D1524] border border-slate-200 dark:border-[#1E2D44] shadow-2xl p-6 max-h-[90vh] overflow-y-auto space-y-5">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-extrabold text-slate-900 dark:text-white">
                Cadastrar Novo Colaborador
              </h2>
              <button onClick={() => setIsCreateOpen(false)} className="p-1.5 rounded-xl hover:bg-slate-100 dark:hover:bg-[#131E33] cursor-pointer">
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
                <label className="block font-semibold mb-1">Nome Completo *</label>
                <input
                  required
                  value={form.nome}
                  onChange={(e) => setForm({ ...form, nome: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                />
              </div>
              <div>
                <label className="block font-semibold mb-1">CPF (11 dígitos) *</label>
                <input
                  required
                  value={form.cpf}
                  onChange={(e) => setForm({ ...form, cpf: e.target.value })}
                  placeholder="000.000.000-00"
                  className="w-full px-3 py-2 rounded-xl font-mono border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                />
              </div>
              <div>
                <label className="block font-semibold mb-1">E-mail Corporativo</label>
                <input
                  type="email"
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                />
              </div>
              <div>
                <label className="block font-semibold mb-1">Telefone</label>
                <input
                  value={form.telefone}
                  onChange={(e) => setForm({ ...form, telefone: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                />
              </div>
              <div>
                <label className="block font-semibold mb-1">Cargo *</label>
                <input
                  required
                  value={form.cargo}
                  onChange={(e) => setForm({ ...form, cargo: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                />
              </div>
              <div>
                <label className="block font-semibold mb-1">Departamento *</label>
                <input
                  required
                  value={form.departamento}
                  onChange={(e) => setForm({ ...form, departamento: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                />
              </div>

              <div className="sm:col-span-2 pt-2 border-t border-slate-200 dark:border-[#1E2D44]">
                <span className="text-[11px] font-mono uppercase text-slate-400 font-bold">
                  Hierarquia Organizacional Multi-Nível (Organograma)
                </span>
              </div>
              <div>
                <label className="block font-semibold mb-1">Unidade / Filial</label>
                <select
                  value={form.unidade_id}
                  onChange={(e) => setForm({ ...form, unidade_id: e.target.value, setor_id: '', equipe_id: '' })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                >
                  <option value="">Selecione a Unidade (Opcional)</option>
                  {(organograma?.unidades || []).map((u) => (
                    <option key={u.id} value={String(u.id)}>
                      {u.nome} ({u.cidade}/{u.estado})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block font-semibold mb-1">Setor</label>
                <select
                  value={form.setor_id}
                  onChange={(e) => {
                    const sid = e.target.value;
                    const st = (organograma?.setores || []).find((s) => String(s.id) === sid);
                    setForm({
                      ...form,
                      setor_id: sid,
                      equipe_id: '',
                      departamento: st ? st.nome : form.departamento,
                    });
                  }}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                >
                  <option value="">Selecione o Setor (Opcional)</option>
                  {(organograma?.setores || [])
                    .filter((s) => !form.unidade_id || String(s.unidade_id) === form.unidade_id)
                    .map((s) => (
                      <option key={s.id} value={String(s.id)}>
                        {s.nome} ({s.codigo})
                      </option>
                    ))}
                </select>
              </div>
              <div className="sm:col-span-2">
                <label className="block font-semibold mb-1">Equipe Operacional</label>
                <select
                  value={form.equipe_id}
                  onChange={(e) => setForm({ ...form, equipe_id: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                >
                  <option value="">Selecione a Equipe (Opcional)</option>
                  {(organograma?.equipes || [])
                    .filter((eq) => !form.setor_id || String(eq.setor_id) === form.setor_id)
                    .map((eq) => (
                      <option key={eq.id} value={String(eq.id)}>
                        {eq.nome} ({eq.codigo})
                      </option>
                    ))}
                </select>
              </div>
              <div>
                <label className="block font-semibold mb-1">Tipo de Contrato</label>
                <select
                  value={form.tipo_contrato}
                  onChange={(e) => setForm({ ...form, tipo_contrato: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                >
                  <option value="CLT">CLT</option>
                  <option value="ESTAGIO">Estágio</option>
                  <option value="TEMPORARIO">Temporário</option>
                  <option value="APRENDIZ">Jovem Aprendiz</option>
                  <option value="PJ_ISENTO">PJ Isento</option>
                </select>
              </div>
              <div>
                <label className="block font-semibold mb-1">Escala</label>
                <select
                  value={form.escala_tipo}
                  onChange={(e) => setForm({ ...form, escala_tipo: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                >
                  <option value="5x2">5x2 Comercial</option>
                  <option value="6x1">6x1 Operacional</option>
                  <option value="12x36">12x36 Plantão</option>
                </select>
              </div>
              <div>
                <label className="block font-semibold mb-1">Data de Admissão</label>
                <input
                  type="date"
                  value={form.data_admissao}
                  onChange={(e) => setForm({ ...form, data_admissao: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl font-mono border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                />
              </div>
              <div>
                <label className="block font-semibold mb-1">Salário Base (R$)</label>
                <input
                  type="number"
                  step="0.01"
                  value={form.salario_base}
                  onChange={(e) => setForm({ ...form, salario_base: e.target.value })}
                  placeholder="Ex: 4500.00"
                  className="w-full px-3 py-2 rounded-xl font-mono border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                />
              </div>
              <div>
                <label className="block font-semibold mb-1">Gestor Direto</label>
                <select
                  value={form.gestor_id}
                  onChange={(e) => setForm({ ...form, gestor_id: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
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
                <label className="block font-semibold mb-1">Perfil de Acesso (Convite)</label>
                <select
                  value={form.role_convite}
                  onChange={(e) => setForm({ ...form, role_convite: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                >
                  <option value="colaborador">Colaborador</option>
                  <option value="gestor">Gestor</option>
                  <option value="admin">Admin / RH</option>
                </select>
              </div>

              <label className="sm:col-span-2 flex items-center gap-2 pt-1 cursor-pointer">
                <input
                  type="checkbox"
                  checked={form.enviar_convite}
                  onChange={(e) => setForm({ ...form, enviar_convite: e.target.checked })}
                />
                <span>Enviar convite criptográfico de onboarding imediatamente para o e-mail informado</span>
              </label>

              <div className="sm:col-span-2 flex justify-end gap-2 pt-3 border-t border-slate-200 dark:border-[#1E2D44]">
                <button
                  type="button"
                  onClick={() => setIsCreateOpen(false)}
                  className="px-4 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] font-semibold cursor-pointer"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  disabled={createMutation.isPending}
                  className="px-5 py-2 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white font-bold cursor-pointer disabled:opacity-60"
                >
                  {createMutation.isPending ? 'Salvando...' : 'Salvar Colaborador'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Modal Editar */}
      {editingColab && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-lg rounded-3xl bg-white dark:bg-[#0D1524] border border-slate-200 dark:border-[#1E2D44] p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-extrabold">Editar {editingColab.nome}</h2>
              <button onClick={() => setEditingColab(null)} className="cursor-pointer">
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
                <label className="block font-semibold mb-1">Nome</label>
                <input
                  value={editForm.nome}
                  onChange={(e) => setEditForm({ ...editForm, nome: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                />
              </div>
              <div>
                <label className="block font-semibold mb-1">Cargo</label>
                <input
                  value={editForm.cargo}
                  onChange={(e) => setEditForm({ ...editForm, cargo: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                />
              </div>
              <div>
                <label className="block font-semibold mb-1">Departamento</label>
                <input
                  value={editForm.departamento}
                  onChange={(e) => setEditForm({ ...editForm, departamento: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                />
              </div>

              <div className="sm:col-span-2 pt-2 border-t border-slate-200 dark:border-[#1E2D44]">
                <span className="text-[11px] font-mono uppercase text-slate-400 font-bold">
                  Hierarquia Organizacional Multi-Nível (Organograma)
                </span>
              </div>
              <div>
                <label className="block font-semibold mb-1">Unidade / Filial</label>
                <select
                  value={editForm.unidade_id}
                  onChange={(e) => setEditForm({ ...editForm, unidade_id: e.target.value, setor_id: '', equipe_id: '' })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                >
                  <option value="">Selecione a Unidade (Opcional)</option>
                  {(organograma?.unidades || []).map((u) => (
                    <option key={u.id} value={String(u.id)}>
                      {u.nome} ({u.cidade}/{u.estado})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block font-semibold mb-1">Setor</label>
                <select
                  value={editForm.setor_id}
                  onChange={(e) => {
                    const sid = e.target.value;
                    const st = (organograma?.setores || []).find((s) => String(s.id) === sid);
                    setEditForm({
                      ...editForm,
                      setor_id: sid,
                      equipe_id: '',
                      departamento: st ? st.nome : editForm.departamento,
                    });
                  }}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                >
                  <option value="">Selecione o Setor (Opcional)</option>
                  {(organograma?.setores || [])
                    .filter((s) => !editForm.unidade_id || String(s.unidade_id) === editForm.unidade_id)
                    .map((s) => (
                      <option key={s.id} value={String(s.id)}>
                        {s.nome} ({s.codigo})
                      </option>
                    ))}
                </select>
              </div>
              <div className="sm:col-span-2">
                <label className="block font-semibold mb-1">Equipe Operacional</label>
                <select
                  value={editForm.equipe_id}
                  onChange={(e) => setEditForm({ ...editForm, equipe_id: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                >
                  <option value="">Selecione a Equipe (Opcional)</option>
                  {(organograma?.equipes || [])
                    .filter((eq) => !editForm.setor_id || String(eq.setor_id) === editForm.setor_id)
                    .map((eq) => (
                      <option key={eq.id} value={String(eq.id)}>
                        {eq.nome} ({eq.codigo})
                      </option>
                    ))}
                </select>
              </div>
              <div>
                <label className="block font-semibold mb-1">E-mail</label>
                <input
                  value={editForm.email}
                  onChange={(e) => setEditForm({ ...editForm, email: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                />
              </div>
              <div>
                <label className="block font-semibold mb-1">Salário Base (R$)</label>
                <input
                  type="number"
                  step="0.01"
                  value={editForm.salario_base}
                  onChange={(e) => setEditForm({ ...editForm, salario_base: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl font-mono border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                />
              </div>
              <div className="sm:col-span-2 flex justify-end gap-2 pt-3 border-t border-slate-200 dark:border-[#1E2D44]">
                <button
                  type="button"
                  onClick={() => setEditingColab(null)}
                  className="px-4 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] cursor-pointer"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  disabled={updateMutation.isPending}
                  className="px-5 py-2 rounded-xl bg-[#0284C7] text-white font-bold cursor-pointer"
                >
                  Atualizar
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Modal Alterar Status Contratual */}
      {statusModalColab && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md rounded-3xl bg-white dark:bg-[#0D1524] border border-slate-200 dark:border-[#1E2D44] p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-extrabold">Alterar Status — {statusModalColab.nome}</h2>
              <button onClick={() => setStatusModalColab(null)} className="cursor-pointer">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold mb-1">Novo Status Contratual</label>
                <select
                  value={novoStatus}
                  onChange={(e) => setNovoStatus(e.target.value as any)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                >
                  <option value="ATIVO">ATIVO</option>
                  <option value="FERIAS">FERIAS</option>
                  <option value="AFASTADO">AFASTADO</option>
                  <option value="DESLIGADO">DESLIGADO</option>
                </select>
              </div>

              {novoStatus === 'DESLIGADO' && (
                <div className="p-3 rounded-2xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-rose-800 dark:text-rose-200 flex items-start gap-2">
                  <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>
                    Ao confirmar o desligamento, o usuário será inativado, sessões JWT serão revogadas via token_version e credenciais offline serão invalidadas imediatamente.
                  </span>
                </div>
              )}

              <div>
                <label className="block font-semibold mb-1">Motivo / Observação (Auditoria)</label>
                <input
                  value={motivoStatus}
                  onChange={(e) => setMotivoStatus(e.target.value)}
                  placeholder="Ex: Rescisão contratual / Retorno de licença"
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
                />
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-slate-200 dark:border-[#1E2D44] text-xs">
              <button
                type="button"
                onClick={() => setStatusModalColab(null)}
                className="px-4 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] cursor-pointer"
              >
                Cancelar
              </button>
              <button
                type="button"
                disabled={statusMutation.isPending}
                onClick={() => statusMutation.mutate()}
                className={`px-5 py-2 rounded-xl text-white font-bold cursor-pointer ${
                  novoStatus === 'DESLIGADO' ? 'bg-rose-600 hover:bg-rose-700' : 'bg-[#0284C7] hover:bg-[#0369A1]'
                }`}
              >
                Confirmar Status
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Modal Biometria Facial & PIN de Ponto */}
      {bioModalColab && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-lg rounded-3xl bg-white dark:bg-[#0D1524] border border-slate-200 dark:border-[#1E2D44] p-6 space-y-5 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b pb-3 border-slate-200 dark:border-[#1E2D44]">
              <div>
                <h2 className="text-base font-extrabold text-slate-900 dark:text-white flex items-center gap-2">
                  <Camera className="w-4 h-4 text-[#0EA5E9]" />
                  Biometria Facial & PIN — {bioModalColab.nome}
                </h2>
                <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                  Autenticação touchless para totens de autoatendimento e contingência Portaria 671
                </p>
              </div>
              <button
                type="button"
                onClick={() => setBioModalColab(null)}
                className="p-1.5 rounded-xl hover:bg-slate-100 dark:hover:bg-[#131E33] cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Status Atual */}
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="p-3 rounded-2xl bg-slate-50 dark:bg-[#131E33] border border-slate-200 dark:border-[#1E2D44] space-y-1">
                <span className="text-[10px] uppercase font-mono text-slate-400">Biometria Facial</span>
                <div className="flex items-center gap-1.5 font-bold">
                  {bioStatus?.tem_biometria ? (
                    <span className="text-emerald-500 flex items-center gap-1">
                      <CheckCircle2 className="w-3.5 h-3.5" /> Cadastrada
                    </span>
                  ) : (
                    <span className="text-amber-500 flex items-center gap-1">
                      <AlertTriangle className="w-3.5 h-3.5" /> Não cadastrada
                    </span>
                  )}
                </div>
              </div>

              <div className="p-3 rounded-2xl bg-slate-50 dark:bg-[#131E33] border border-slate-200 dark:border-[#1E2D44] space-y-1">
                <span className="text-[10px] uppercase font-mono text-slate-400">PIN de Ponto</span>
                <div className="flex items-center gap-1.5 font-bold">
                  {bioStatus?.tem_pin ? (
                    <span className="text-emerald-500 flex items-center gap-1">
                      <CheckCircle2 className="w-3.5 h-3.5" /> Ativo
                    </span>
                  ) : (
                    <span className="text-slate-400 flex items-center gap-1">
                      <KeyRound className="w-3.5 h-3.5" /> Não configurado
                    </span>
                  )}
                </div>
              </div>
            </div>

            {/* Seção 1: PIN de Ponto Numérico */}
            <div className="p-4 rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50/50 dark:bg-[#131E33]/40 space-y-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-bold flex items-center gap-1.5 text-slate-800 dark:text-slate-200">
                  <KeyRound className="w-3.5 h-3.5 text-[#0EA5E9]" />
                  Definir PIN Numérico (4 a 6 dígitos)
                </span>
              </div>
              <div className="flex items-center gap-2">
                <input
                  type="password"
                  maxLength={6}
                  placeholder="Ex: 1234"
                  value={bioPinInput}
                  onChange={(e) => setBioPinInput(e.target.value.replace(/\D/g, ''))}
                  className="flex-1 px-3 py-2 rounded-xl font-mono text-center tracking-widest text-base border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]"
                />
                <button
                  type="button"
                  disabled={bioPinInput.length < 4 || pinMutation.isPending}
                  onClick={() => pinMutation.mutate()}
                  className="px-4 py-2 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] disabled:opacity-50 text-white font-bold cursor-pointer transition"
                >
                  {pinMutation.isPending ? 'Salvando…' : 'Salvar PIN'}
                </button>
              </div>
            </div>

            {/* Seção 2: Biometria Facial */}
            <div className="p-4 rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50/50 dark:bg-[#131E33]/40 space-y-3 text-xs">
              <span className="font-bold flex items-center gap-1.5 text-slate-800 dark:text-slate-200">
                <Camera className="w-3.5 h-3.5 text-[#0EA5E9]" />
                Foto de Referência para Reconhecimento
              </span>

              <div className="flex flex-col items-center justify-center p-4 rounded-xl border border-dashed border-slate-300 dark:border-slate-700 bg-white dark:bg-[#0D1524]">
                {bioFotoPreview ? (
                  <div className="relative">
                    <img
                      src={bioFotoPreview}
                      alt="Selfie"
                      className="w-32 h-32 object-cover rounded-full border-2 border-[#0EA5E9]"
                    />
                    <button
                      type="button"
                      onClick={() => setBioFotoPreview(null)}
                      className="absolute -top-1 -right-1 p-1 bg-rose-500 text-white rounded-full cursor-pointer"
                    >
                      <X className="w-3 h-3" />
                    </button>
                  </div>
                ) : (
                  <label className="cursor-pointer flex flex-col items-center gap-2">
                    <Camera className="w-8 h-8 text-slate-400" />
                    <span className="text-[11px] font-semibold text-[#0EA5E9]">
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

              {/* Consentimento LGPD */}
              <label className="flex items-start gap-2.5 p-3 rounded-xl bg-[#0EA5E9]/5 border border-[#0EA5E9]/20 text-[11px] text-slate-600 dark:text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={bioLgpdConsent}
                  onChange={(e) => setBioLgpdConsent(e.target.checked)}
                  className="mt-0.5 rounded text-[#0EA5E9]"
                />
                <span className="flex-1 leading-relaxed">
                  <strong className="text-slate-900 dark:text-white">Consentimento LGPD (Art. 11):</strong> Autorizo a extração e o tratamento do vetor biométrico facial exclusivamente para fins de autenticação de presença e conformidade trabalhista na Portaria MTP nº 671/2021.
                </span>
              </label>

              <button
                type="button"
                disabled={!bioFotoPreview || !bioLgpdConsent || bioMutation.isPending}
                onClick={() => bioMutation.mutate()}
                className="w-full py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white font-bold cursor-pointer transition flex items-center justify-center gap-2"
              >
                <ShieldCheck className="w-4 h-4" />
                {bioMutation.isPending ? 'Processando Biometria…' : 'Salvar Biometria Facial'}
              </button>
            </div>

            <div className="flex justify-end pt-2 border-t border-slate-200 dark:border-[#1E2D44]">
              <button
                type="button"
                onClick={() => setBioModalColab(null)}
                className="px-4 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] text-xs font-semibold cursor-pointer"
              >
                Fechar
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
