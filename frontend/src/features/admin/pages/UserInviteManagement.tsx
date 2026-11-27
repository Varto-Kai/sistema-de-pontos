import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Users,
  ShieldCheck,
  ShieldAlert,
  Send,
  RefreshCw,
  Lock,
  UserX,
  CheckCircle2,
  Clock,
  AlertTriangle,
  Copy,
} from 'lucide-react';
import { apiClient, ApiError } from '@/core/api/client';
import { ROLE_LABEL } from '@/core/auth/rbac';
import type { UserRole } from '@/core/auth/auth-store';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { PageMasthead } from '@/components/cockpit/PageMasthead';
import { StatusChip } from '@/components/cockpit/StatusChip';
import { EmptyState } from '@/components/cockpit/EmptyState';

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
  const queryClient = useQueryClient();

  const [emailInput, setEmailInput] = useState('');
  const [roleInput, setRoleInput] = useState<UserRole>('colaborador');
  const [colabIdInput, setColabIdInput] = useState<string>('');
  const [statusFilter, setStatusFilter] = useState<string>('');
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

  const gov = governanceQuery.data;
  const totalAdminsAtivos = gov?.total_admins_ativos ?? 0;
  const adminLockActive = totalAdminsAtivos <= 2;

  const handleCreateInvite = (e: React.FormEvent) => {
    e.preventDefault();
    if (!emailInput.trim() && !colabIdInput) return;
    createInviteMutation.mutate();
  };

  const inputClass =
    'w-full rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)] px-3 py-2 text-xs text-[var(--p-ink)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]';

  const mastheadVisual = (
    <div className="p-4 space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-[var(--p-line)]">
        <span className="t-label text-[var(--p-muted)]">Governança Multi-Admin</span>
        <StatusChip
          variant={gov?.quorum_minimo_atingido ? 'ok' : 'warn'}
          label={gov?.estado_governanca || 'CARREGANDO'}
        />
      </div>
      <div className="grid grid-cols-3 gap-3">
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Admins Ativos</span>
          <span className="t-stat-sm font-mono text-[var(--p-ink)]">{totalAdminsAtivos}</span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Usuários Ativos</span>
          <span className="t-stat-sm font-mono text-[var(--p-ink)]">
            {gov?.total_usuarios_ativos ?? 0}
          </span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Convites</span>
          <span className="t-stat-sm font-mono text-[var(--p-accent)]">{inviteItems.length}</span>
        </div>
      </div>
    </div>
  );

  return (
    <div id="view-admin-convites" className="space-y-8">
      <PageMasthead
        eyebrow="IAM & LGPD · Controle de Acesso"
        title="Provisionamento & Governança Multi-Admin"
        lead="Gestão de convites criptográficos SHA-256 e quórum mínimo de administradores corporativos."
        factLabel="administradores ativos"
        factValue={totalAdminsAtivos}
        action={
          <StatusChip
            variant={gov?.quorum_minimo_atingido ? 'ok' : 'warn'}
            label={gov?.quorum_minimo_atingido ? 'Quórum mínimo atingido' : 'Modo Bootstrap'}
          />
        }
        visual={mastheadVisual}
      />

      {gov && (
        <div
          id="banner-governanca-multiadmin"
          className={`p-5 rounded-[var(--r-xl)] border flex flex-col sm:flex-row sm:items-center justify-between gap-4 ${
            gov.quorum_minimo_atingido
              ? 'bg-[var(--ok)]/10 border-[var(--ok)]/35'
              : 'bg-[var(--warn)]/10 border-[var(--warn)]/35'
          }`}
        >
          <div className="flex items-start gap-3.5">
            {gov.quorum_minimo_atingido ? (
              <ShieldCheck className="w-6 h-6 text-[var(--ok)] shrink-0 mt-0.5" />
            ) : (
              <ShieldAlert className="w-6 h-6 text-[var(--warn)] shrink-0 mt-0.5" />
            )}
            <div className="space-y-1">
              <div className="flex items-center gap-2 flex-wrap">
                <h2 className="text-sm font-semibold text-[var(--p-ink)]">
                  Estado de Governança IAM: {gov.estado_governanca}
                </h2>
                <span className="px-2 py-0.5 rounded-[var(--r-sm)] t-micro bg-[var(--p-card)] border border-[var(--p-line)] text-[var(--p-ink)]">
                  {gov.total_admins_ativos} Admin(s) Ativo(s)
                </span>
              </div>
              {gov.quorum_minimo_atingido ? (
                <p className="text-xs text-[var(--p-muted)]">
                  Quórum mínimo de 2 administradores corporativos ativos atingido. A trava matemática{' '}
                  <code className="t-mono text-[var(--p-ink)]">(total_admins - 1) &lt; 2</code> protege o ambiente contra lockout acidental.
                </p>
              ) : (
                <p className="text-xs text-[var(--warn)]">
                  Atenção (Modo Bootstrap): Convide e ative pelo menos <strong>2 administradores corporativos do RH</strong> antes de descomissionar ou rebaixar a conta temporária de setup.
                </p>
              )}
            </div>
          </div>

          <div className="text-right t-micro text-[var(--p-muted)] shrink-0">
            <div>Estado IAM: {gov.estado_governanca}</div>
            <div>Usuários ativos: {gov.total_usuarios_ativos}</div>
          </div>
        </div>
      )}

      {feedbackBanner && (
        <div
          className={`p-4 rounded-[var(--r-lg)] border text-xs flex items-center justify-between gap-3 ${
            feedbackBanner.type === 'success'
              ? 'bg-[var(--ok)]/10 border-[var(--ok)]/35 text-[var(--ok)]'
              : 'bg-[var(--danger)]/10 border-[var(--danger)]/35 text-[var(--danger)]'
          }`}
        >
          <div className="flex items-center gap-2">
            {feedbackBanner.type === 'success' ? (
              <CheckCircle2 className="w-4 h-4 shrink-0" />
            ) : (
              <AlertTriangle className="w-4 h-4 shrink-0" />
            )}
            <span>{feedbackBanner.text}</span>
          </div>
          {lastCreatedLink && feedbackBanner.type === 'success' && (
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => navigator.clipboard?.writeText(lastCreatedLink)}
            >
              <Copy className="w-3 h-3 mr-1.5" />
              Copiar Link de Ativação
            </Button>
          )}
        </div>
      )}

      {/* Formulário de Emissão Individual */}
      <Card className="p-6 rounded-[var(--r-xl)] bg-[var(--p-card)] border border-[var(--p-line)]">
        <form id="form-emitir-convite" onSubmit={handleCreateInvite} className="space-y-4">
          <h2 className="t-h3 text-[var(--p-ink)] flex items-center gap-2">
            <Send className="w-4 h-4 text-[var(--p-accent)]" />
            Emitir Novo Convite de Acesso
          </h2>

          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
            <div className="sm:col-span-1">
              <label className="block t-micro text-[var(--p-muted)] mb-1">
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
                className={inputClass}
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
              <label className="block t-micro text-[var(--p-muted)] mb-1">
                E-mail Corporativo
              </label>
              <input
                id="input-email-convite"
                type="email"
                value={emailInput}
                onChange={(e) => setEmailInput(e.target.value)}
                placeholder="colaborador@empresa.com.br"
                className={inputClass}
              />
            </div>

            <div className="sm:col-span-1">
              <label className="block t-micro text-[var(--p-muted)] mb-1">
                Perfil RBAC &amp; Prazo TTL
              </label>
              <select
                id="select-role-convite"
                value={roleInput}
                onChange={(e) => setRoleInput(e.target.value as UserRole)}
                className={inputClass}
              >
                <option value="colaborador">Colaborador CLT (TTL 7 dias)</option>
                <option value="gestor">Gestor de Equipe (TTL 48h)</option>
                <option value="admin">Administrador RH (TTL 24h)</option>
              </select>
            </div>

            <div className="sm:col-span-1 flex items-end">
              <Button
                type="submit"
                id="btn-enviar-convite"
                disabled={createInviteMutation.isPending || (!emailInput.trim() && !colabIdInput)}
                className="w-full"
              >
                <Send className="w-3.5 h-3.5 mr-1.5" />
                {createInviteMutation.isPending ? 'Enviando...' : 'Enviar Convite'}
              </Button>
            </div>
          </div>
        </form>
      </Card>

      {/* Tabela de Convites Emitidos */}
      <Card className="p-6 rounded-[var(--r-xl)] bg-[var(--p-card)] border border-[var(--p-line)] space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <h2 className="t-h3 text-[var(--p-ink)] flex items-center gap-2">
            <Clock className="w-4 h-4 text-[var(--p-accent)]" />
            Histórico de Convites &amp; Links Temporários ({inviteItems.length})
          </h2>

          <div className="flex items-center gap-1.5 flex-wrap">
            {['', 'PENDENTE', 'EXPIRADO', 'CONCLUIDO', 'REVOGADO'].map((st) => (
              <button
                key={st || 'TODOS'}
                type="button"
                onClick={() => setStatusFilter(st)}
                className={`px-3 py-1 rounded-[var(--r-btn)] t-micro border transition-colors cursor-pointer ${
                  statusFilter === st
                    ? 'bg-[var(--p-action)] text-[var(--p-action-ink)] border-[var(--p-action)]'
                    : 'bg-[var(--p-surface)] border-[var(--p-line)] text-[var(--p-muted)] hover:text-[var(--p-ink)]'
                }`}
              >
                {st || 'TODOS'}
              </button>
            ))}
          </div>
        </div>

        {inviteItems.length === 0 ? (
          <EmptyState
            title="Nenhum convite encontrado"
            description="Nenhum convite encontrado para o filtro selecionado."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-[var(--p-line)] t-label text-[var(--p-muted)]">
                  <th className="py-2.5 px-3 font-medium">Destinatário</th>
                  <th className="py-2.5 px-3 font-medium">Perfil</th>
                  <th className="py-2.5 px-3 font-medium">Emissão</th>
                  <th className="py-2.5 px-3 font-medium">Validade</th>
                  <th className="py-2.5 px-3 font-medium">Status</th>
                  <th className="py-2.5 px-3 text-right font-medium">Ações</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--p-line)] text-xs">
                {inviteItems.map((inv) => (
                  <tr key={inv.id} className="hover:bg-[var(--p-surface)] transition-colors">
                    <td className="py-3 px-3">
                      <div className="font-semibold text-[var(--p-ink)]">
                        {inv.colaborador_nome || 'Conta Nominal / Setup'}
                      </div>
                      <div className="t-micro text-[var(--p-muted)]">{inv.email}</div>
                    </td>
                    <td className="py-3 px-3 t-micro text-[var(--p-ink)]">
                      {ROLE_LABEL[inv.role] || inv.role}
                    </td>
                    <td className="py-3 px-3 t-micro text-[var(--p-muted)]">{inv.criado_em}</td>
                    <td className="py-3 px-3 t-micro">
                      {inv.status === 'PENDENTE' ? (
                        <span className="text-[var(--ok)] font-medium">
                          {inv.horas_restantes}h restantes
                        </span>
                      ) : (
                        <span className="text-[var(--p-muted)]">{inv.expira_em}</span>
                      )}
                    </td>
                    <td className="py-3 px-3">
                      <StatusChip
                        variant={
                          inv.status === 'CONCLUÍDO'
                            ? 'ok'
                            : inv.status === 'PENDENTE'
                            ? 'info'
                            : inv.status === 'EXPIRADO'
                            ? 'warn'
                            : 'neutral'
                        }
                        label={inv.status}
                      />
                    </td>
                    <td className="py-3 px-3 text-right">
                      {inv.status !== 'CONCLUÍDO' && (
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          disabled={resendMutation.isPending}
                          onClick={() => resendMutation.mutate(inv.id)}
                        >
                          <RefreshCw className="w-3 h-3 mr-1" />
                          Reenviar Convite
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

      {/* Tabela de Contas de Usuário */}
      <Card className="p-6 rounded-[var(--r-xl)] bg-[var(--p-card)] border border-[var(--p-line)] space-y-4">
        <h2 className="t-h3 text-[var(--p-ink)] flex items-center gap-2">
          <Users className="w-4 h-4 text-[var(--p-accent)]" />
          Contas Ativas &amp; Governança de Administradores
        </h2>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-[var(--p-line)] t-label text-[var(--p-muted)]">
                <th className="py-2.5 px-3 font-medium">Usuário / E-mail</th>
                <th className="py-2.5 px-3 font-medium">Vínculo CLT</th>
                <th className="py-2.5 px-3 font-medium">Perfil RBAC</th>
                <th className="py-2.5 px-3 font-medium">Estado</th>
                <th className="py-2.5 px-3 text-right font-medium">Governança</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--p-line)] text-xs">
              {gov?.usuarios.map((u) => {
                const isProtectedAdmin = Boolean(u.ativo) && u.role === 'admin' && adminLockActive;
                return (
                  <tr key={u.id} className="hover:bg-[var(--p-surface)] transition-colors">
                    <td className="py-3 px-3">
                      <div className="font-semibold text-[var(--p-ink)]">
                        {u.colaborador_nome || 'Conta Técnica / Setup Day-0'}
                      </div>
                      <div className="t-micro text-[var(--p-muted)]">{u.email}</div>
                    </td>
                    <td className="py-3 px-3 t-micro text-[var(--p-muted)]">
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
                        className="rounded-[var(--r-sm)] bg-[var(--p-surface)] border border-[var(--p-line)] px-2.5 py-1 text-xs font-medium text-[var(--p-ink)]"
                      >
                        <option value="colaborador">Colaborador CLT</option>
                        <option value="gestor">Gestor</option>
                        <option value="admin">Admin RH</option>
                      </select>
                    </td>
                    <td className="py-3 px-3">
                      <StatusChip
                        variant={u.ativo ? 'ok' : 'neutral'}
                        label={u.ativo ? 'ATIVO' : 'DESCOMISSIONADO'}
                      />
                    </td>
                    <td className="py-3 px-3 text-right">
                      {u.ativo ? (
                        <Button
                          type="button"
                          variant={isProtectedAdmin ? 'outline' : 'destructive'}
                          size="sm"
                          disabled={isProtectedAdmin || deactivateMutation.isPending}
                          onClick={() => deactivateMutation.mutate(u.id)}
                          title={
                            isProtectedAdmin
                              ? 'Bloqueado pela Governança Multi-Admin: Mínimo de 2 administradores ativos exigido.'
                              : 'Descomissionar / Inativar conta'
                          }
                        >
                          {isProtectedAdmin ? (
                            <>
                              <Lock className="w-3 h-3 mr-1" />
                              Quórum Protegido
                            </>
                          ) : (
                            <>
                              <UserX className="w-3 h-3 mr-1" />
                              Descomissionar
                            </>
                          )}
                        </Button>
                      ) : (
                        <span className="t-micro text-[var(--p-muted)]">Inativo</span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
