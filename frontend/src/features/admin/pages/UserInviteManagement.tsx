import React, { useState } from 'react';
import { useLocation } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Users,
  ShieldCheck,
  ShieldAlert,
  Send,
  RefreshCw,
  Lock,
  UserX,
  UploadCloud,
  CheckCircle2,
  Clock,
  AlertTriangle,
  Copy,
} from 'lucide-react';
import { apiClient, ApiError } from '@/core/api/client';
import { ROLE_LABEL } from '@/core/auth/rbac';
import type { UserRole } from '@/core/auth/auth-store';
import { SolidesMigrationModal } from '@/features/admin/components/SolidesMigrationModal';

interface InviteItem {
  id: number;
  email: string;
  role: UserRole;
  colaborador_id: number | null;
  colaborador_nome: string | null;
  criado_em: string;
  expira_em: string;
  usado_em: string | null;
  revogado: number;
  status: 'PENDENTE' | 'EXPIRADO' | 'CONCLUÍDO' | 'REVOGADO';
  horas_restantes: number;
}

interface InviteListResponse {
  items: InviteItem[];
  total: number;
  limit: number;
  offset: number;
}

interface GovernanceUser {
  id: number;
  email: string;
  role: UserRole;
  ativo: number;
  colaborador_id: number | null;
  colaborador_nome: string | null;
  termo_lgpd_aceito: number;
}

interface GovernanceStateResponse {
  estado_governanca: 'ZERO_STATE' | 'BOOTSTRAP' | 'DEV_ACTIVE' | 'FULLY_GOVERNED' | 'DECOMMISSIONED';
  total_admins_ativos: number;
  total_usuarios_ativos: number;
  quorum_minimo_atingido: boolean;
  solides_migracao_status: string;
  solides_migracao_timestamp: string | null;
  usuarios: GovernanceUser[];
}

interface ColaboradorOption {
  id: number;
  nome: string;
  email?: string | null;
  cargo: string;
  matricula: string;
}

export const UserInviteManagement: React.FC = () => {
  const location = useLocation();
  const queryClient = useQueryClient();
  const isMigracaoRoute = location.pathname === '/admin/migracao';

  const [emailInput, setEmailInput] = useState('');
  const [roleInput, setRoleInput] = useState<UserRole>('colaborador');
  const [colabIdInput, setColabIdInput] = useState<string>('');
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [isSolidesModalOpen, setIsSolidesModalOpen] = useState(false);
  const [lastCreatedLink, setLastCreatedLink] = useState<string | null>(null);
  const [feedbackBanner, setFeedbackBanner] = useState<{
    type: 'success' | 'error';
    text: string;
  } | null>(null);

  const governanceQuery = useQuery<GovernanceStateResponse, ApiError>({
    queryKey: ['admin-governance'],
    queryFn: () => apiClient<GovernanceStateResponse>('/api/auth/governance'),
  });

  const invitesQuery = useQuery<InviteItem[] | InviteListResponse, ApiError>({
    queryKey: ['admin-invites', statusFilter],
    queryFn: () => {
      const qs = statusFilter ? `?status=${encodeURIComponent(statusFilter)}` : '';
      return apiClient<InviteItem[] | InviteListResponse>(`/api/auth/invites${qs}`);
    },
  });
  const inviteItems: InviteItem[] = Array.isArray(invitesQuery.data)
    ? invitesQuery.data
    : invitesQuery.data?.items || [];

  const colaboradoresQuery = useQuery<ColaboradorOption[], ApiError>({
    queryKey: ['colaboradores'],
    queryFn: () => apiClient<ColaboradorOption[]>('/api/colaboradores'),
  });

  const createInviteMutation = useMutation<any, ApiError>({
    mutationFn: () =>
      apiClient('/api/auth/invites', {
        method: 'POST',
        body: JSON.stringify({
          email: emailInput.trim() || undefined,
          role: roleInput,
          colaborador_id: colabIdInput ? Number(colabIdInput) : null,
        }),
      }),
    onSuccess: (data) => {
      setEmailInput('');
      setColabIdInput('');
      setLastCreatedLink(data.link_onboarding || null);
      setFeedbackBanner({
        type: 'success',
        text: `Convite emitido para ${data.email} (${ROLE_LABEL[data.role as UserRole] || data.role}).`,
      });
      queryClient.invalidateQueries({ queryKey: ['admin-invites'] });
    },
    onError: (err) => {
      setFeedbackBanner({ type: 'error', text: err.message });
    },
  });

  const resendMutation = useMutation<any, ApiError, number>({
    mutationFn: (inviteId: number) =>
      apiClient(`/api/auth/invites/${inviteId}/resend`, { method: 'POST' }),
    onSuccess: (data) => {
      setLastCreatedLink(data.link_onboarding || null);
      setFeedbackBanner({
        type: 'success',
        text: `Novo link de convite emitido e enviado para ${data.email}.`,
      });
      queryClient.invalidateQueries({ queryKey: ['admin-invites'] });
    },
    onError: (err) => {
      setFeedbackBanner({ type: 'error', text: err.message });
    },
  });

  const changeRoleMutation = useMutation<any, ApiError, { userId: number; novaRole: UserRole }>({
    mutationFn: ({ userId, novaRole }) =>
      apiClient(`/api/auth/users/${userId}/role`, {
        method: 'PATCH',
        body: JSON.stringify({ nova_role: novaRole }),
      }),
    onSuccess: (data) => {
      setFeedbackBanner({
        type: 'success',
        text: `Perfil de ${data.email} atualizado para ${ROLE_LABEL[data.nova_role as UserRole] || data.nova_role}.`,
      });
      queryClient.invalidateQueries({ queryKey: ['admin-governance'] });
    },
    onError: (err) => {
      setFeedbackBanner({ type: 'error', text: err.message });
    },
  });

  const deactivateMutation = useMutation<any, ApiError, number>({
    mutationFn: (userId: number) =>
      apiClient(`/api/auth/users/${userId}`, { method: 'DELETE' }),
    onSuccess: (data) => {
      setFeedbackBanner({
        type: 'success',
        text: `Credencial ${data.email} descomissionada com segurança.`,
      });
      queryClient.invalidateQueries({ queryKey: ['admin-governance'] });
    },
    onError: (err) => {
      setFeedbackBanner({ type: 'error', text: err.message });
    },
  });

  if (isMigracaoRoute) {
    return (
      <div className="space-y-6">
        <SolidesMigrationModal isOpen={true} inline={true} />
      </div>
    );
  }

  const gov = governanceQuery.data;
  const totalAdminsAtivos = gov?.total_admins_ativos ?? 0;
  const adminLockActive = totalAdminsAtivos <= 2;

  const handleCreateInvite = (e: React.FormEvent) => {
    e.preventDefault();
    if (!emailInput.trim() && !colabIdInput) return;
    createInviteMutation.mutate();
  };

  return (
    <div id="view-admin-convites" className="space-y-6">
      {/* Cabeçalho da Página */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-2xl sm:text-3xl font-display font-extrabold text-slate-900 dark:text-white">
              Provisionamento & Governança Multi-Admin
            </h1>
            <span className="px-2.5 py-0.5 rounded-full text-[11px] font-mono font-semibold bg-sky-500/10 text-sky-600 dark:text-sky-400 border border-sky-500/20">
              IAM & LGPD
            </span>
          </div>
          <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 mt-1">
            Gestão de convites criptográficos SHA-256, migração cadastral Solides Ponto e quórum mínimo de administradores
          </p>
        </div>

        <button
          type="button"
          id="btn-abrir-modal-solides"
          onClick={() => setIsSolidesModalOpen(true)}
          className="px-4 py-2.5 rounded-xl bg-[#5646CE] hover:bg-[#4535B8] text-white text-xs font-semibold shadow-md shadow-[#5646CE]/20 flex items-center gap-2 transition cursor-pointer self-start sm:self-auto"
        >
          <UploadCloud className="w-4 h-4" />
          <span>Importar Planilha Solides (.CSV / .XLSX)</span>
        </button>
      </div>

      {/* Banner de Governança Multi-Admin */}
      {gov && (
        <div
          id="banner-governanca-multiadmin"
          className={`p-5 rounded-2xl border flex flex-col sm:flex-row sm:items-center justify-between gap-4 ${
            gov.quorum_minimo_atingido
              ? 'bg-emerald-50/70 dark:bg-emerald-950/25 border-emerald-200 dark:border-emerald-800/70'
              : 'bg-amber-50/80 dark:bg-amber-950/30 border-amber-300 dark:border-amber-800/80'
          }`}
        >
          <div className="flex items-start gap-3.5">
            {gov.quorum_minimo_atingido ? (
              <ShieldCheck className="w-6 h-6 text-[#46C655] shrink-0 mt-0.5" />
            ) : (
              <ShieldAlert className="w-6 h-6 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
            )}
            <div className="space-y-1">
              <div className="flex items-center gap-2 flex-wrap">
                <h2 className="text-sm font-display font-bold text-slate-900 dark:text-white">
                  Estado de Governança IAM: {gov.estado_governanca}
                </h2>
                <span className="px-2 py-0.5 rounded-md text-[10px] font-mono font-bold bg-slate-900/10 dark:bg-white/10 text-slate-800 dark:text-slate-200">
                  {gov.total_admins_ativos} Admin(s) Ativo(s)
                </span>
              </div>
              {gov.quorum_minimo_atingido ? (
                <p className="text-xs text-slate-600 dark:text-slate-300">
                  Quórum mínimo de 2 administradores corporativos ativos atingido. A trava matemática{' '}
                  <code className="font-mono">(total_admins - 1) &lt; 2</code> protege o ambiente contra lockout acidental.
                </p>
              ) : (
                <p className="text-xs text-amber-900 dark:text-amber-200">
                  Atenção (Modo Bootstrap): Convide e ative pelo menos <strong>2 administradores corporativos do RH</strong> antes de descomissionar ou rebaixar a conta temporária de setup.
                </p>
              )}
            </div>
          </div>

          <div className="text-right font-mono text-[11px] text-slate-500 shrink-0">
            <div>Migração Solides: {gov.solides_migracao_status}</div>
            <div>Usuários ativos: {gov.total_usuarios_ativos}</div>
          </div>
        </div>
      )}

      {/* Feedback Banner */}
      {feedbackBanner && (
        <div
          className={`p-4 rounded-xl border text-xs flex items-center justify-between gap-3 ${
            feedbackBanner.type === 'success'
              ? 'bg-emerald-50 dark:bg-emerald-950/40 border-emerald-300 dark:border-emerald-800 text-emerald-900 dark:text-emerald-200'
              : 'bg-rose-50 dark:bg-rose-950/40 border-rose-300 dark:border-rose-800 text-rose-900 dark:text-rose-200'
          }`}
        >
          <div className="flex items-center gap-2">
            {feedbackBanner.type === 'success' ? (
              <CheckCircle2 className="w-4 h-4 text-[#46C655] shrink-0" />
            ) : (
              <AlertTriangle className="w-4 h-4 text-[#E95095] shrink-0" />
            )}
            <span>{feedbackBanner.text}</span>
          </div>
          {lastCreatedLink && feedbackBanner.type === 'success' && (
            <button
              type="button"
              onClick={() => navigator.clipboard?.writeText(lastCreatedLink)}
              className="px-2.5 py-1 rounded-lg bg-white/80 dark:bg-slate-800 border border-emerald-300 dark:border-emerald-700 font-mono text-[11px] flex items-center gap-1.5 hover:bg-white cursor-pointer"
            >
              <Copy className="w-3 h-3" />
              Copiar Link de Ativação
            </button>
          )}
        </div>
      )}

      {/* Formulário de Emissão Individual de Convite */}
      <form
        id="form-emitir-convite"
        onSubmit={handleCreateInvite}
        className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4"
      >
        <h2 className="text-base font-display font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <Send className="w-4 h-4 text-sky-600 dark:text-sky-400" />
          Emitir Novo Convite de Acesso
        </h2>

        <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
          <div className="sm:col-span-1">
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Vincular Colaborador (Opcional)
            </label>
            <select
              id="select-colaborador-convite"
              value={colabIdInput}
              onChange={(e) => {
                const val = e.target.value;
                setColabIdInput(val);
                if (val && colaboradoresQuery.data) {
                  const found = colaboradoresQuery.data.find((c) => String(c.id) === val);
                  if (found?.email) setEmailInput(found.email);
                }
              }}
              className="w-full rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs text-slate-900 dark:text-white"
            >
              <option value="">Sem vínculo / Selecionar...</option>
              {colaboradoresQuery.data?.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.nome} ({c.matricula})
                </option>
              ))}
            </select>
          </div>

          <div className="sm:col-span-1">
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
              E-mail Corporativo
            </label>
            <input
              id="input-email-convite"
              type="email"
              value={emailInput}
              onChange={(e) => setEmailInput(e.target.value)}
              placeholder="colaborador@empresa.com.br"
              className="w-full rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs text-slate-900 dark:text-white"
            />
          </div>

          <div className="sm:col-span-1">
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Perfil RBAC & Prazo TTL
            </label>
            <select
              id="select-role-convite"
              value={roleInput}
              onChange={(e) => setRoleInput(e.target.value as UserRole)}
              className="w-full rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs text-slate-900 dark:text-white"
            >
              <option value="colaborador">Colaborador CLT (TTL 7 dias)</option>
              <option value="gestor">Gestor de Equipe (TTL 48h)</option>
              <option value="admin">Administrador RH (TTL 24h)</option>
            </select>
          </div>

          <div className="sm:col-span-1 flex items-end">
            <button
              type="submit"
              id="btn-enviar-convite"
              disabled={createInviteMutation.isPending || (!emailInput.trim() && !colabIdInput)}
              className="w-full py-2.5 px-4 rounded-xl bg-sky-600 hover:bg-sky-500 disabled:opacity-50 text-white text-xs font-semibold shadow-xs shadow-sky-600/20 flex items-center justify-center gap-2 transition cursor-pointer"
            >
              <Send className="w-3.5 h-3.5" />
              <span>{createInviteMutation.isPending ? 'Enviando...' : 'Enviar Convite'}</span>
            </button>
          </div>
        </div>
      </form>

      {/* Tabela de Convites Emitidos */}
      <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <h2 className="text-base font-display font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Clock className="w-4 h-4 text-sky-600 dark:text-sky-400" />
            Histórico de Convites & Links Temporários ({inviteItems.length})
          </h2>

          <div className="flex items-center gap-1.5 flex-wrap">
            {['', 'PENDENTE', 'EXPIRADO', 'CONCLUIDO', 'REVOGADO'].map((st) => (
              <button
                key={st || 'TODOS'}
                type="button"
                onClick={() => setStatusFilter(st)}
                className={`px-2.5 py-1 rounded-lg text-[11px] font-mono font-semibold transition cursor-pointer ${
                  statusFilter === st
                    ? 'bg-sky-600 text-white'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-200'
                }`}
              >
                {st || 'TODOS'}
              </button>
            ))}
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800 text-[11px] font-mono uppercase text-slate-500">
                <th className="py-2.5 px-3">Destinatário</th>
                <th className="py-2.5 px-3">Perfil</th>
                <th className="py-2.5 px-3">Emissão</th>
                <th className="py-2.5 px-3">Validade</th>
                <th className="py-2.5 px-3">Status</th>
                <th className="py-2.5 px-3 text-right">Ações</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70 text-xs">
              {inviteItems.map((inv) => (
                <tr key={inv.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                  <td className="py-3 px-3">
                    <div className="font-semibold text-slate-900 dark:text-white">
                      {inv.colaborador_nome || 'Conta Nominal / Setup'}
                    </div>
                    <div className="font-mono text-[11px] text-slate-500">{inv.email}</div>
                  </td>
                  <td className="py-3 px-3 font-mono text-[11px]">
                    {ROLE_LABEL[inv.role] || inv.role}
                  </td>
                  <td className="py-3 px-3 font-mono text-[11px] text-slate-500">
                    {inv.criado_em}
                  </td>
                  <td className="py-3 px-3 font-mono text-[11px]">
                    {inv.status === 'PENDENTE' ? (
                      <span className="text-emerald-600 dark:text-emerald-400 font-semibold">
                        {inv.horas_restantes}h restantes
                      </span>
                    ) : (
                      <span className="text-slate-400">{inv.expira_em}</span>
                    )}
                  </td>
                  <td className="py-3 px-3">
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-mono font-bold ${
                        inv.status === 'CONCLUÍDO'
                          ? 'bg-emerald-100 dark:bg-emerald-950/60 text-emerald-800 dark:text-emerald-300'
                          : inv.status === 'PENDENTE'
                            ? 'bg-indigo-100 dark:bg-indigo-950/60 text-indigo-800 dark:text-indigo-300'
                            : inv.status === 'EXPIRADO'
                              ? 'bg-amber-100 dark:bg-amber-950/60 text-amber-800 dark:text-amber-300'
                              : 'bg-slate-100 dark:bg-slate-800 text-slate-500'
                      }`}
                    >
                      {inv.status}
                    </span>
                  </td>
                  <td className="py-3 px-3 text-right">
                    {inv.status !== 'CONCLUÍDO' && (
                      <button
                        type="button"
                        disabled={resendMutation.isPending}
                        onClick={() => resendMutation.mutate(inv.id)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-sky-600 hover:text-white text-slate-700 dark:text-slate-200 text-[11px] font-semibold transition cursor-pointer"
                      >
                        <RefreshCw className="w-3 h-3" />
                        <span>Reenviar Convite</span>
                      </button>
                    )}
                  </td>
                </tr>
              ))}
              {inviteItems.length === 0 && (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-xs text-slate-400">
                    Nenhum convite encontrado para o filtro selecionado.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Tabela de Contas de Usuário & Descomissionamento Multi-Admin */}
      <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4">
        <h2 className="text-base font-display font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <Users className="w-4 h-4 text-[#5646CE]" />
          Contas Ativas & Governança de Administradores
        </h2>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800 text-[11px] font-mono uppercase text-slate-500">
                <th className="py-2.5 px-3">Usuário / E-mail</th>
                <th className="py-2.5 px-3">Vínculo CLT</th>
                <th className="py-2.5 px-3">Perfil RBAC</th>
                <th className="py-2.5 px-3">Estado</th>
                <th className="py-2.5 px-3 text-right">Governança</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70 text-xs">
              {gov?.usuarios.map((u) => {
                const isProtectedAdmin = Boolean(u.ativo) && u.role === 'admin' && adminLockActive;
                return (
                  <tr key={u.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className="py-3 px-3">
                      <div className="font-semibold text-slate-900 dark:text-white">
                        {u.colaborador_nome || 'Conta Técnica / Setup Day-0'}
                      </div>
                      <div className="font-mono text-[11px] text-slate-500">{u.email}</div>
                    </td>
                    <td className="py-3 px-3 font-mono text-[11px] text-slate-500">
                      {u.colaborador_id ? `ID #${u.colaborador_id}` : 'Sem vínculo (Setup)'}
                    </td>
                    <td className="py-3 px-3">
                      <select
                        value={u.role}
                        disabled={!u.ativo || changeRoleMutation.isPending}
                        onChange={(e) =>
                          changeRoleMutation.mutate({
                            userId: u.id,
                            novaRole: e.target.value as UserRole,
                          })
                        }
                        className="rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 px-2.5 py-1 text-xs font-medium text-slate-800 dark:text-slate-200"
                      >
                        <option value="colaborador">Colaborador CLT</option>
                        <option value="gestor">Gestor</option>
                        <option value="admin">Admin RH</option>
                      </select>
                    </td>
                    <td className="py-3 px-3">
                      {u.ativo ? (
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold bg-emerald-100 dark:bg-emerald-950/60 text-emerald-800 dark:text-emerald-300">
                          ATIVO
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold bg-slate-200 dark:bg-slate-800 text-slate-500">
                          DESCOMISSIONADO
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-3 text-right">
                      {u.ativo ? (
                        <button
                          type="button"
                          disabled={isProtectedAdmin || deactivateMutation.isPending}
                          onClick={() => deactivateMutation.mutate(u.id)}
                          title={
                            isProtectedAdmin
                              ? 'Bloqueado pela Governança Multi-Admin: Mínimo de 2 administradores ativos exigido.'
                              : 'Descomissionar / Inativar conta'
                          }
                          className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[11px] font-semibold transition ${
                            isProtectedAdmin
                              ? 'bg-slate-100 dark:bg-slate-800 text-slate-400 cursor-not-allowed'
                              : 'bg-rose-50 dark:bg-rose-950/50 text-[#E95095] hover:bg-[#E95095] hover:text-white cursor-pointer'
                          }`}
                        >
                          {isProtectedAdmin ? (
                            <>
                              <Lock className="w-3 h-3" />
                              <span>Quórum Protegido</span>
                            </>
                          ) : (
                            <>
                              <UserX className="w-3 h-3" />
                              <span>Descomissionar</span>
                            </>
                          )}
                        </button>
                      ) : (
                        <span className="text-[11px] font-mono text-slate-400">Inativo</span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      <SolidesMigrationModal
        isOpen={isSolidesModalOpen}
        onClose={() => setIsSolidesModalOpen(false)}
      />
    </div>
  );
};
