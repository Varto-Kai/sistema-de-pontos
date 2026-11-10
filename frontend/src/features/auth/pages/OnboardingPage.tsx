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

  return (
    <div
      id="view-onboarding"
      className="min-h-screen w-full flex items-center justify-center p-4 sm:p-6 relative overflow-hidden bg-slate-50 dark:bg-slate-950 bg-mesh-kairos transition-colors duration-200"
    >
      {/* Halos atmosféricos GBSN Orange & Deep Indigo */}
      <div
        className="pointer-events-none fixed -top-32 -left-32 w-96 h-96 rounded-full opacity-20 blur-3xl"
        style={{ background: 'radial-gradient(circle, #FF4800 0%, transparent 70%)' }}
      />
      <div
        className="pointer-events-none fixed -bottom-32 -right-32 w-96 h-96 rounded-full opacity-20 blur-3xl"
        style={{ background: 'radial-gradient(circle, #5646CE 0%, transparent 70%)' }}
      />

      <div className="fixed top-5 right-5 z-40 flex items-center gap-2">
        <ThemeToggle />
      </div>

      <div className="w-full max-w-xl rounded-2xl bg-white/95 dark:bg-slate-900/95 border border-slate-200/80 dark:border-slate-800 shadow-xl backdrop-blur-md relative z-10 p-7 sm:p-9 space-y-6">
        {/* Cabeçalho Kairós */}
        <div className="flex items-start justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-11 h-11 rounded-2xl bg-gradient-to-tr from-[#FF4800] to-[#FF671C] flex items-center justify-center text-white shadow-md shadow-[#FF4800]/25">
              <Clock className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-extrabold tracking-tight font-display text-slate-900 dark:text-white">
                  Ativação de Credencial Kairós
                </h1>
                <span className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded-full bg-[#5646CE]/10 text-[#5646CE] dark:text-indigo-300 border border-[#5646CE]/20">
                  IAM ZERO-TRUST
                </span>
              </div>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                Provisionamento seguro e aceite do Termo LGPD (Portaria MTP nº 671/2021)
              </p>
            </div>
          </div>
        </div>

        {/* Estado sem token */}
        {!rawToken && (
          <div className="p-4 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-xs text-rose-800 dark:text-rose-200 space-y-3">
            <div className="flex items-center gap-2 font-semibold">
              <AlertTriangle className="w-4 h-4 text-[#E95095]" />
              <span>Link de convite ausente ou incompleto.</span>
            </div>
            <p>Verifique o link recebido no seu e-mail corporativo ou solicite um novo convite ao RH.</p>
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 font-semibold text-[#FF4800] hover:underline"
            >
              Ir para a tela de login <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        )}

        {/* Carregando validação */}
        {rawToken && validationQuery.isLoading && (
          <div className="py-10 text-center space-y-3">
            <RefreshCw className="w-7 h-7 text-[#FF4800] animate-spin mx-auto" />
            <p className="text-xs font-mono uppercase tracking-wider text-slate-500">
              Verificando assinatura criptográfica SHA-256 do convite...
            </p>
          </div>
        )}

        {/* Convite Expirado (HTTP 410) com Auto-Serviço de Reenvio */}
        {rawToken && validationQuery.isError && validationQuery.error.status === 410 && (
          <div
            id="onboarding-expired-box"
            className="p-5 rounded-2xl bg-amber-50/90 dark:bg-amber-950/30 border border-amber-300 dark:border-amber-800/80 space-y-4"
          >
            <div className="flex items-start gap-3">
              <AlertTriangle className="w-5 h-5 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
              <div className="space-y-1">
                <h2 className="text-sm font-display font-bold text-amber-950 dark:text-amber-200">
                  Este link de convite expirou
                </h2>
                <p className="text-xs text-amber-800 dark:text-amber-300">
                  Por segurança corporativa, links de primeiro acesso possuem validade temporária.
                  {expiredEmail && (
                    <>
                      {' '}
                      Destinatário vinculado:{' '}
                      <span className="font-mono font-semibold">{expiredEmail}</span>.
                    </>
                  )}
                </p>
              </div>
            </div>

            {resendMessage ? (
              <div className="p-3.5 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-300 dark:border-emerald-800 text-xs text-emerald-900 dark:text-emerald-200 flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-[#46C655] shrink-0" />
                <span>{resendMessage}</span>
              </div>
            ) : (
              expiredEmail && (
                <button
                  type="button"
                  id="btn-solicitar-novo-link"
                  disabled={resendSelfMutation.isPending}
                  onClick={() => resendSelfMutation.mutate(expiredEmail)}
                  className="w-full py-2.5 px-4 rounded-xl bg-[#FF4800] hover:bg-[#E03E00] disabled:opacity-60 text-white text-xs font-semibold flex items-center justify-center gap-2 shadow-md shadow-[#FF4800]/20 transition cursor-pointer"
                >
                  <RefreshCw
                    className={`w-3.5 h-3.5 ${resendSelfMutation.isPending ? 'animate-spin' : ''}`}
                  />
                  <span>
                    {resendSelfMutation.isPending
                      ? 'Enviando novo link...'
                      : 'Solicitar novo link para meu e-mail'}
                  </span>
                </button>
              )
            )}
          </div>
        )}

        {/* Convite Inválido / Revogado (HTTP 400 / Outros) */}
        {rawToken && validationQuery.isError && validationQuery.error.status !== 410 && (
          <div
            id="onboarding-invalid-box"
            className="p-5 rounded-2xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 space-y-3"
          >
            <div className="flex items-center gap-2 text-rose-800 dark:text-rose-300 font-semibold text-xs">
              <AlertTriangle className="w-4 h-4 text-[#E95095] shrink-0" />
              <span>{validationQuery.error.message || 'Convite inválido ou já utilizado.'}</span>
            </div>
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#FF4800] hover:underline"
            >
              Voltar para autenticação <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        )}

        {/* Formulário de Onboarding quando token é válido */}
        {validationQuery.isSuccess && validationQuery.data && (
          <form id="form-onboarding" onSubmit={handleSubmit} className="space-y-5">
            {/* Cartão Somente Leitura dos Dados Cadastrais */}
            <div className="p-4 rounded-xl bg-slate-100/80 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/70 grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div className="flex items-start gap-2.5">
                <UserCheck className="w-4 h-4 text-[#FF4800] shrink-0 mt-0.5" />
                <div>
                  <span className="block text-[10px] font-mono uppercase tracking-wider text-slate-500">
                    Titular da Credencial
                  </span>
                  <span className="text-xs font-semibold text-slate-900 dark:text-white">
                    {validationQuery.data.colaborador_nome}
                  </span>
                </div>
              </div>

              <div className="flex items-start gap-2.5">
                <Mail className="w-4 h-4 text-[#141CC9] dark:text-indigo-400 shrink-0 mt-0.5" />
                <div className="min-w-0">
                  <span className="block text-[10px] font-mono uppercase tracking-wider text-slate-500">
                    E-mail Corporativo
                  </span>
                  <span className="text-xs font-mono font-medium text-slate-800 dark:text-slate-200 truncate block">
                    {validationQuery.data.email}
                  </span>
                </div>
              </div>

              <div className="flex items-start gap-2.5">
                <Building2 className="w-4 h-4 text-[#5646CE] shrink-0 mt-0.5" />
                <div>
                  <span className="block text-[10px] font-mono uppercase tracking-wider text-slate-500">
                    Empresa
                  </span>
                  <span className="text-xs font-medium text-slate-800 dark:text-slate-200">
                    {validationQuery.data.empresa_nome}
                  </span>
                </div>
              </div>

              <div className="flex items-start gap-2.5">
                <Hash className="w-4 h-4 text-[#46C655] shrink-0 mt-0.5" />
                <div>
                  <span className="block text-[10px] font-mono uppercase tracking-wider text-slate-500">
                    Matrícula / Perfil RBAC
                  </span>
                  <span className="text-xs font-mono font-medium text-slate-800 dark:text-slate-200">
                    {validationQuery.data.matricula} ·{' '}
                    {ROLE_LABEL[validationQuery.data.role] || validationQuery.data.role}
                  </span>
                </div>
              </div>
            </div>

            {completeMutation.isError && (
              <div className="p-3.5 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-xs text-rose-800 dark:text-rose-200 flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-[#E95095] shrink-0" />
                <span>{completeMutation.error.message}</span>
              </div>
            )}

            {/* Campos de Senha e Confirmação */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label
                  htmlFor="onboarding-senha"
                  className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5"
                >
                  Definir Nova Senha
                </label>
                <div className="relative">
                  <Lock className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
                  <input
                    id="onboarding-senha"
                    type={showPassword ? 'text' : 'password'}
                    required
                    value={senha}
                    onChange={(e) => setSenha(e.target.value)}
                    placeholder="Mínimo 8 caracteres"
                    className="w-full rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 pl-10 pr-10 py-2.5 text-xs text-slate-900 dark:text-white focus:outline-none focus:border-[#FF4800] focus:ring-2 focus:ring-[#FF4800]/15 transition"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-[#FF4800] cursor-pointer"
                    aria-label="Alternar visibilidade da senha"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              <div>
                <label
                  htmlFor="onboarding-confirmacao"
                  className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5"
                >
                  Confirmar Nova Senha
                </label>
                <div className="relative">
                  <Lock className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
                  <input
                    id="onboarding-confirmacao"
                    type={showPassword ? 'text' : 'password'}
                    required
                    value={confirmacaoSenha}
                    onChange={(e) => setConfirmacaoSenha(e.target.value)}
                    placeholder="Repita a senha"
                    className="w-full rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 pl-10 pr-4 py-2.5 text-xs text-slate-900 dark:text-white focus:outline-none focus:border-[#FF4800] focus:ring-2 focus:ring-[#FF4800]/15 transition"
                  />
                </div>
              </div>
            </div>

            {/* Medidor Visual de Entropia & Checklist */}
            <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200/80 dark:border-slate-800 space-y-2.5">
              <div className="flex items-center justify-between text-[11px]">
                <span className="font-mono uppercase tracking-wider text-slate-500">
                  Entropia da Credencial
                </span>
                <span className="font-mono font-semibold text-slate-700 dark:text-slate-300">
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
                          ? 'bg-[#46C655]'
                          : 'bg-[#FF4800]'
                        : 'bg-slate-200 dark:bg-slate-700'
                    }`}
                  />
                ))}
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5 text-[11px] pt-1">
                <div
                  className={
                    passwordChecks.minLen
                      ? 'text-[#46C655] font-medium'
                      : 'text-slate-500 dark:text-slate-400'
                  }
                >
                  ✓ Mínimo de 8 caracteres
                </div>
                <div
                  className={
                    passwordChecks.hasUpper
                      ? 'text-[#46C655] font-medium'
                      : 'text-slate-500 dark:text-slate-400'
                  }
                >
                  ✓ Pelo menos 1 letra maiúscula
                </div>
                <div
                  className={
                    passwordChecks.hasLower
                      ? 'text-[#46C655] font-medium'
                      : 'text-slate-500 dark:text-slate-400'
                  }
                >
                  ✓ Pelo menos 1 letra minúscula
                </div>
                <div
                  className={
                    passwordChecks.hasDigit
                      ? 'text-[#46C655] font-medium'
                      : 'text-slate-500 dark:text-slate-400'
                  }
                >
                  ✓ Pelo menos 1 número
                </div>
                <div
                  className={
                    passwordChecks.matches
                      ? 'text-[#46C655] font-medium sm:col-span-2'
                      : 'text-slate-500 dark:text-slate-400 sm:col-span-2'
                  }
                >
                  ✓ Confirmação idêntica à nova senha
                </div>
              </div>
            </div>

            {/* Termo de Consentimento e Ciência LGPD */}
            <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700/80 space-y-2.5">
              <div className="flex items-center gap-2 text-xs font-semibold text-slate-800 dark:text-slate-200">
                <ShieldCheck className="w-4 h-4 text-[#5646CE]" />
                <span>Termo de Ciência e Tratamento de Dados Pessoais (LGPD — v1.0-2026)</span>
              </div>
              <p className="text-[11px] leading-relaxed text-slate-600 dark:text-slate-400">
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
                  className="w-4 h-4 rounded accent-[#FF4800] cursor-pointer"
                />
                <span className="text-xs font-semibold text-slate-800 dark:text-slate-200">
                  Li e aceito o Termo de Ciência LGPD e Governança de Acesso
                </span>
              </label>
            </div>

            <button
              type="submit"
              id="onboarding-btn-submit"
              disabled={!passwordChecks.allValid || !aceitouLgpd || completeMutation.isPending}
              className="w-full py-3 bg-[#FF4800] hover:bg-[#E03E00] disabled:opacity-50 text-white font-semibold text-xs rounded-xl shadow-md shadow-[#FF4800]/20 transition flex items-center justify-center gap-2 cursor-pointer"
            >
              <span>
                {completeMutation.isPending
                  ? 'Ativando Credencial & Autenticando...'
                  : 'Concluir Ativação e Entrar na Plataforma'}
              </span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>
        )}
      </div>
    </div>
  );
};
