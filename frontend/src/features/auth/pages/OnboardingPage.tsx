import React, { useState, useMemo } from 'react';
import { useNavigate, useSearchParams, Link } from 'react-router-dom';
import { useQuery, useMutation } from '@tanstack/react-query';
import {
  Clock,
  ShieldCheck,
  Lock,
  Eye,
  EyeOff,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  ArrowRight,
  Building2,
  Mail,
  UserCheck,
  Hash,
} from 'lucide-react';
import { ThemeToggle } from '@/components/ui/ThemeToggle';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { StatusChip } from '@/components/cockpit/StatusChip';
import { apiClient, ApiError } from '@/core/api/client';
import { useAuthStore, type AuthUser } from '@/core/auth/auth-store';
import { homeFor, ROLE_LABEL } from '@/core/auth/rbac';

interface InviteValidationResponse {
  valido: boolean;
  email: string;
  role: 'admin' | 'gestor' | 'colaborador';
  colaborador_id: number | null;
  colaborador_nome: string;
  matricula: string;
  cargo: string;
  empresa_nome: string;
  expira_em: string;
}

interface OnboardingCompleteResponse {
  sucesso: boolean;
  access_token: string;
  token_type: string;
  usuario: AuthUser;
  user: AuthUser;
}

export const OnboardingPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const rawToken = searchParams.get('token') || '';
  const navigate = useNavigate();
  const { setSession, provisionOfflineCredential } = useAuthStore();

  const [senha, setSenha] = useState('');
  const [confirmacaoSenha, setConfirmacaoSenha] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [aceitouLgpd, setAceitouLgpd] = useState(false);
  const [resendMessage, setResendMessage] = useState<string | null>(null);

  const validationQuery = useQuery<InviteValidationResponse, ApiError>({
    queryKey: ['invite-validate', rawToken],
    queryFn: () =>
      apiClient<InviteValidationResponse>(
        `/api/auth/invites/validate?token=${encodeURIComponent(rawToken)}`
      ),
    enabled: Boolean(rawToken),
    retry: false,
  });

  const passwordChecks = useMemo(() => {
    const minLen = senha.length >= 8;
    const hasUpper = /[A-Z]/.test(senha);
    const hasLower = /[a-z]/.test(senha);
    const hasDigit = /\d/.test(senha);
    const matches = senha.length > 0 && senha === confirmacaoSenha;
    const score = [minLen, hasUpper, hasLower, hasDigit, matches].filter(Boolean).length;
    return {
      minLen,
      hasUpper,
      hasLower,
      hasDigit,
      matches,
      score,
      allValid: minLen && hasUpper && hasLower && hasDigit && matches,
    };
  }, [senha, confirmacaoSenha]);

  const completeMutation = useMutation<OnboardingCompleteResponse, ApiError>({
    mutationFn: () =>
      apiClient<OnboardingCompleteResponse>('/api/auth/invites/complete', {
        method: 'POST',
        body: JSON.stringify({
          token: rawToken,
          senha,
          confirmacao_senha: confirmacaoSenha,
          termo_lgpd_versao: '1.0-2026',
        }),
      }),
    onSuccess: (data) => {
      const authUser = data.usuario || data.user;
      setSession(data.access_token, authUser);
      if (authUser?.colaborador_id) {
        provisionOfflineCredential(senha).catch(() => {});
      }
      navigate(homeFor(authUser.role), { replace: true });
    },
  });

  const resendSelfMutation = useMutation<{ sucesso: boolean; mensagem: string }, ApiError, string>({
    mutationFn: (emailAlvo: string) =>
      apiClient('/api/auth/invites/resend-self', {
        method: 'POST',
        body: JSON.stringify({ email: emailAlvo }),
      }),
    onSuccess: (res) => {
      setResendMessage(res.mensagem);
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!passwordChecks.allValid || !aceitouLgpd || completeMutation.isPending) return;
    completeMutation.mutate();
  };

  const expiredEmail: string | undefined =
    validationQuery.error?.status === 410
      ? validationQuery.error?.detail?.email
      : undefined;

  const inputClass =
    'w-full rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)] pl-10 pr-10 py-2.5 text-xs text-[var(--p-ink)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]';

  return (
    <div
      id="view-onboarding"
      className="min-h-screen w-full flex items-center justify-center p-4 sm:p-6 bg-[var(--p-bg)] text-[var(--p-ink)] transition-colors duration-200"
    >
      <div className="fixed top-5 right-5 z-40 flex items-center gap-2">
        <ThemeToggle />
      </div>

      <Card className="w-full max-w-xl rounded-[var(--r-xl)] bg-[var(--p-card)] border border-[var(--p-line)] shadow-[var(--shadow-float)] p-7 sm:p-9 space-y-6">
        <div className="flex items-start justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-11 h-11 rounded-[var(--r-lg)] bg-[var(--p-action)] flex items-center justify-center text-[var(--p-action-ink)]">
              <Clock className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2 flex-wrap">
                <h1 className="t-h3 text-[var(--p-ink)]">Ativação de Credencial Kairós</h1>
                <StatusChip variant="info" label="IAM ZERO-TRUST" />
              </div>
              <p className="text-xs text-[var(--p-muted)] mt-0.5">
                Provisionamento seguro e aceite do Termo LGPD (Portaria MTP nº 671/2021)
              </p>
            </div>
          </div>
        </div>

        {!rawToken && (
          <div className="p-4 rounded-[var(--r-lg)] bg-[var(--danger)]/10 border border-[var(--danger)]/35 text-xs text-[var(--danger)] space-y-3">
            <div className="flex items-center gap-2 font-semibold">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>Link de convite ausente ou incompleto.</span>
            </div>
            <p className="text-[var(--p-ink)]">
              Verifique o link recebido no seu e-mail corporativo ou solicite um novo convite ao RH.
            </p>
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 font-semibold text-[var(--p-accent)] hover:underline"
            >
              Ir para a tela de login <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        )}

        {rawToken && validationQuery.isLoading && (
          <div className="py-10 text-center space-y-3">
            <RefreshCw className="w-7 h-7 text-[var(--p-accent)] animate-spin mx-auto" />
            <p className="t-label text-[var(--p-muted)]">
              Verificando assinatura criptográfica SHA-256 do convite...
            </p>
          </div>
        )}

        {rawToken && validationQuery.isError && validationQuery.error.status === 410 && (
          <div
            id="onboarding-expired-box"
            className="p-5 rounded-[var(--r-lg)] bg-[var(--warn)]/10 border border-[var(--warn)]/35 space-y-4"
          >
            <div className="flex items-start gap-3">
              <AlertTriangle className="w-5 h-5 text-[var(--warn)] shrink-0 mt-0.5" />
              <div className="space-y-1">
                <h2 className="text-sm font-semibold text-[var(--p-ink)]">
                  Este link de convite expirou
                </h2>
                <p className="text-xs text-[var(--p-muted)]">
                  Por segurança corporativa, links de primeiro acesso possuem validade temporária.
                  {expiredEmail && (
                    <>
                      {' '}
                      Destinatário vinculado:{' '}
                      <span className="t-mono font-semibold text-[var(--p-ink)]">
                        {expiredEmail}
                      </span>
                      .
                    </>
                  )}
                </p>
              </div>
            </div>

            {resendMessage ? (
              <div className="p-3.5 rounded-[var(--r-md)] bg-[var(--ok)]/10 border border-[var(--ok)]/35 text-xs text-[var(--ok)] flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>{resendMessage}</span>
              </div>
            ) : (
              expiredEmail && (
                <Button
                  type="button"
                  id="btn-solicitar-novo-link"
                  disabled={resendSelfMutation.isPending}
                  onClick={() => resendSelfMutation.mutate(expiredEmail)}
                  className="w-full"
                >
                  <RefreshCw
                    className={`w-3.5 h-3.5 mr-1.5 ${resendSelfMutation.isPending ? 'animate-spin' : ''}`}
                  />
                  {resendSelfMutation.isPending
                    ? 'Enviando novo link...'
                    : 'Solicitar novo link para meu e-mail'}
                </Button>
              )
            )}
          </div>
        )}

        {rawToken && validationQuery.isError && validationQuery.error.status !== 410 && (
          <div
            id="onboarding-invalid-box"
            className="p-5 rounded-[var(--r-lg)] bg-[var(--danger)]/10 border border-[var(--danger)]/35 space-y-3"
          >
            <div className="flex items-center gap-2 text-[var(--danger)] font-semibold text-xs">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>{validationQuery.error.message || 'Convite inválido ou já utilizado.'}</span>
            </div>
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--p-accent)] hover:underline"
            >
              Voltar para autenticação <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        )}

        {validationQuery.isSuccess && validationQuery.data && (
          <form id="form-onboarding" onSubmit={handleSubmit} className="space-y-5">
            <div className="p-4 rounded-[var(--r-lg)] bg-[var(--p-surface)] border border-[var(--p-line)] grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div className="flex items-start gap-2.5">
                <UserCheck className="w-4 h-4 text-[var(--p-accent)] shrink-0 mt-0.5" />
                <div>
                  <span className="block t-label text-[var(--p-muted)]">
                    Titular da Credencial
                  </span>
                  <span className="text-xs font-semibold text-[var(--p-ink)]">
                    {validationQuery.data.colaborador_nome}
                  </span>
                </div>
              </div>

              <div className="flex items-start gap-2.5">
                <Mail className="w-4 h-4 text-[var(--p-accent)] shrink-0 mt-0.5" />
                <div className="min-w-0">
                  <span className="block t-label text-[var(--p-muted)]">E-mail Corporativo</span>
                  <span className="text-xs t-mono font-medium text-[var(--p-ink)] truncate block">
                    {validationQuery.data.email}
                  </span>
                </div>
              </div>

              <div className="flex items-start gap-2.5">
                <Building2 className="w-4 h-4 text-[var(--p-muted)] shrink-0 mt-0.5" />
                <div>
                  <span className="block t-label text-[var(--p-muted)]">Empresa</span>
                  <span className="text-xs font-medium text-[var(--p-ink)]">
                    {validationQuery.data.empresa_nome}
                  </span>
                </div>
              </div>

              <div className="flex items-start gap-2.5">
                <Hash className="w-4 h-4 text-[var(--ok)] shrink-0 mt-0.5" />
                <div>
                  <span className="block t-label text-[var(--p-muted)]">
                    Matrícula / Perfil RBAC
                  </span>
                  <span className="text-xs t-mono font-medium text-[var(--p-ink)]">
                    {validationQuery.data.matricula} ·{' '}
                    {ROLE_LABEL[validationQuery.data.role] || validationQuery.data.role}
                  </span>
                </div>
              </div>
            </div>

            {completeMutation.isError && (
              <div className="p-3.5 rounded-[var(--r-md)] bg-[var(--danger)]/10 border border-[var(--danger)]/35 text-xs text-[var(--danger)] flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>{completeMutation.error.message}</span>
              </div>
            )}

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label
                  htmlFor="onboarding-senha"
                  className="block t-micro text-[var(--p-muted)] mb-1.5"
                >
                  Definir Nova Senha
                </label>
                <div className="relative">
                  <Lock className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-[var(--p-muted)]" />
                  <input
                    id="onboarding-senha"
                    type={showPassword ? 'text' : 'password'}
                    required
                    value={senha}
                    onChange={(e) => setSenha(e.target.value)}
                    placeholder="Mínimo 8 caracteres"
                    className={inputClass}
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-[var(--p-muted)] hover:text-[var(--p-accent)] cursor-pointer"
                    aria-label="Alternar visibilidade da senha"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              <div>
                <label
                  htmlFor="onboarding-confirmacao"
                  className="block t-micro text-[var(--p-muted)] mb-1.5"
                >
                  Confirmar Nova Senha
                </label>
                <div className="relative">
                  <Lock className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-[var(--p-muted)]" />
                  <input
                    id="onboarding-confirmacao"
                    type={showPassword ? 'text' : 'password'}
                    required
                    value={confirmacaoSenha}
                    onChange={(e) => setConfirmacaoSenha(e.target.value)}
                    placeholder="Repita a senha"
                    className={inputClass}
                  />
                </div>
              </div>
            </div>

            <div className="p-3.5 rounded-[var(--r-lg)] bg-[var(--p-surface)] border border-[var(--p-line)] space-y-2.5">
              <div className="flex items-center justify-between text-[11px]">
                <span className="t-label text-[var(--p-muted)]">Entropia da Credencial</span>
                <span className="t-mono font-semibold text-[var(--p-ink)]">
                  {passwordChecks.score}/5 requisitos
                </span>
              </div>
              <div className="grid grid-cols-5 gap-1.5 h-1.5">
                {[1, 2, 3, 4, 5].map((step) => (
                  <div
                    key={step}
                    className={`rounded-full transition-colors ${
                      passwordChecks.score >= step
                        ? passwordChecks.score === 5
                          ? 'bg-[var(--ok)]'
                          : 'bg-[var(--p-accent)]'
                        : 'bg-[var(--p-line)]'
                    }`}
                  />
                ))}
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5 text-[11px] pt-1">
                <div
                  className={
                    passwordChecks.minLen ? 'text-[var(--ok)] font-medium' : 'text-[var(--p-muted)]'
                  }
                >
                  ✓ Mínimo de 8 caracteres
                </div>
                <div
                  className={
                    passwordChecks.hasUpper
                      ? 'text-[var(--ok)] font-medium'
                      : 'text-[var(--p-muted)]'
                  }
                >
                  ✓ Pelo menos 1 letra maiúscula
                </div>
                <div
                  className={
                    passwordChecks.hasLower
                      ? 'text-[var(--ok)] font-medium'
                      : 'text-[var(--p-muted)]'
                  }
                >
                  ✓ Pelo menos 1 letra minúscula
                </div>
                <div
                  className={
                    passwordChecks.hasDigit
                      ? 'text-[var(--ok)] font-medium'
                      : 'text-[var(--p-muted)]'
                  }
                >
                  ✓ Pelo menos 1 número
                </div>
                <div
                  className={
                    passwordChecks.matches
                      ? 'text-[var(--ok)] font-medium sm:col-span-2'
                      : 'text-[var(--p-muted)] sm:col-span-2'
                  }
                >
                  ✓ Confirmação idêntica à nova senha
                </div>
              </div>
            </div>

            <div className="p-4 rounded-[var(--r-lg)] bg-[var(--p-surface)] border border-[var(--p-line)] space-y-2.5">
              <div className="flex items-center gap-2 text-xs font-semibold text-[var(--p-ink)]">
                <ShieldCheck className="w-4 h-4 text-[var(--p-accent)]" />
                <span>Termo de Ciência e Tratamento de Dados Pessoais (LGPD — v1.0-2026)</span>
              </div>
              <p className="text-[11px] leading-relaxed text-[var(--p-muted)]">
                Declaro ciência de que meus registros de jornada, geolocalização no ato da marcação e
                assinatura eletrônica de espelho de ponto são processados em estrito cumprimento
                legal da CLT (Art. 74) e da Portaria MTP nº 671/2021 (REP-P), com preservação
                criptográfica SHA-256 e trilha auditável.
              </p>
              <label className="flex items-center gap-2.5 pt-1 cursor-pointer select-none">
                <input
                  id="onboarding-lgpd-check"
                  type="checkbox"
                  checked={aceitouLgpd}
                  onChange={(e) => setAceitouLgpd(e.target.checked)}
                  className="w-4 h-4 rounded accent-[var(--p-accent)] cursor-pointer"
                />
                <span className="text-xs font-semibold text-[var(--p-ink)]">
                  Li e aceito o Termo de Ciência LGPD e Governança de Acesso
                </span>
              </label>
            </div>

            <Button
              type="submit"
              id="onboarding-btn-submit"
              disabled={!passwordChecks.allValid || !aceitouLgpd || completeMutation.isPending}
              className="w-full"
            >
              <span>
                {completeMutation.isPending
                  ? 'Ativando Credencial & Autenticando...'
                  : 'Concluir Ativação e Entrar na Plataforma'}
              </span>
              <ArrowRight className="w-4 h-4 ml-1.5" />
            </Button>
          </form>
        )}
      </Card>
    </div>
  );
};
