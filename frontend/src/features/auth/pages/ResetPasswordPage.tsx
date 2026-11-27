import React, { useMemo, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useMutation, useQuery } from '@tanstack/react-query';
import { Lock, Eye, EyeOff, ArrowRight, ArrowLeft, AlertTriangle, RefreshCw } from 'lucide-react';
import { ThemeToggle } from '@/components/ui/ThemeToggle';
import { apiClient, ApiError } from '@/core/api/client';
import { useAuthStore } from '@/core/auth/auth-store';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card } from '@/components/ui/card';

interface ResetValidateResponse {
  valido: boolean;
  email: string;
  expira_em: string;
}

export const ResetPasswordPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const rawToken = searchParams.get('token') || '';
  const navigate = useNavigate();

  const [senha, setSenha] = useState('');
  const [confirmacaoSenha, setConfirmacaoSenha] = useState('');
  const [showPassword, setShowPassword] = useState(false);

  const validationQuery = useQuery<ResetValidateResponse, ApiError>({
    queryKey: ['reset-password-validate', rawToken],
    queryFn: () =>
      apiClient<ResetValidateResponse>(
        `/api/auth/reset-password/validate?token=${encodeURIComponent(rawToken)}`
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
    return {
      minLen,
      hasUpper,
      hasLower,
      hasDigit,
      matches,
      allValid: minLen && hasUpper && hasLower && hasDigit && matches,
    };
  }, [senha, confirmacaoSenha]);

  const resetMutation = useMutation<{ sucesso: boolean; mensagem: string }, ApiError>({
    mutationFn: () =>
      apiClient('/api/auth/reset-password', {
        method: 'POST',
        body: JSON.stringify({
          token: rawToken,
          senha,
          confirmacao_senha: confirmacaoSenha,
        }),
      }),
    onSuccess: () => {
      useAuthStore.getState().clearLocalSession();
      navigate('/login', { replace: true, state: { resetSuccess: true } });
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!passwordChecks.allValid || resetMutation.isPending) return;
    resetMutation.mutate();
  };

  return (
    <div
      id="view-reset-password"
      className="min-h-screen w-full flex flex-col items-center justify-center p-4 sm:p-6 relative bg-[var(--p-bg)] text-[var(--p-ink)] transition-colors duration-200"
    >
      <div className="fixed top-5 right-5 z-20">
        <ThemeToggle />
      </div>

      <div className="w-full max-w-md">
        <div className="text-center mb-8 space-y-2">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-[var(--r-md)] border border-[var(--p-line)] bg-[var(--p-surface)] text-sm font-semibold text-[var(--p-accent)] shadow-[var(--shadow-float)]">
            K
          </div>
          <h1 className="t-display-m font-semibold tracking-[-0.02em] text-[var(--p-ink)]">
            Nova senha
          </h1>
          <p className="t-micro text-[var(--p-muted)]">
            Defina uma nova senha para acessar sua conta Kairós
          </p>
        </div>

        <Card className="p-7 sm:p-8 space-y-6">
          {!rawToken && (
            <div className="space-y-4">
              <div className="p-3.5 rounded-[var(--r-sm)] border border-[var(--danger)]/30 bg-[var(--danger)]/10 text-[var(--danger)] text-xs font-medium flex items-center gap-2.5">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>Link de redefinição ausente ou incompleto.</span>
              </div>
              <Link
                to="/esqueci-senha"
                className="inline-flex items-center gap-1.5 text-xs font-mono text-[var(--p-accent)] hover:underline"
              >
                Solicitar novo link <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
          )}

          {rawToken && validationQuery.isLoading && (
            <div className="py-8 text-center space-y-3">
              <RefreshCw className="w-6 h-6 text-[var(--p-accent)] animate-spin mx-auto" />
              <p className="text-xs font-mono text-[var(--p-muted)]">Validando link de redefinição...</p>
            </div>
          )}

          {rawToken && validationQuery.isError && (
            <div className="space-y-4">
              <div
                id="reset-token-erro"
                className="p-3.5 rounded-[var(--r-sm)] border border-[var(--danger)]/30 bg-[var(--danger)]/10 text-[var(--danger)] text-xs font-medium flex items-center gap-2.5"
              >
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>
                  {validationQuery.error.message || 'Link de redefinição inválido ou expirado.'}
                </span>
              </div>
              <div className="flex items-center justify-between text-xs font-mono">
                <Link
                  to="/esqueci-senha"
                  className="inline-flex items-center gap-1.5 text-[var(--p-accent)] hover:underline"
                >
                  Solicitar novo link <ArrowRight className="w-3.5 h-3.5" />
                </Link>
                <Link
                  to="/login"
                  className="inline-flex items-center gap-1.5 text-[var(--p-muted)] hover:text-[var(--p-ink)]"
                >
                  <ArrowLeft className="w-3.5 h-3.5" /> Login
                </Link>
              </div>
            </div>
          )}

          {validationQuery.isSuccess && validationQuery.data && (
            <form id="form-reset-password" onSubmit={handleSubmit} className="space-y-4">
              <div className="p-3 rounded-[var(--r-sm)] border border-[var(--p-line)] bg-[var(--p-surface)] text-xs font-mono text-[var(--p-muted)]">
                Conta: <span className="text-[var(--p-ink)]">{validationQuery.data.email}</span>
              </div>

              {resetMutation.isError && (
                <div className="p-3.5 rounded-[var(--r-sm)] border border-[var(--danger)]/30 bg-[var(--danger)]/10 text-[var(--danger)] text-xs font-medium flex items-center gap-2.5">
                  <AlertTriangle className="w-4 h-4 shrink-0" />
                  <span>{resetMutation.error.message}</span>
                </div>
              )}

              <div>
                <label htmlFor="reset-senha" className="t-label text-[var(--p-ink)]">
                  Nova senha
                </label>
                <div className="relative">
                  <Lock className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-[var(--p-muted)]" />
                  <Input
                    id="reset-senha"
                    type={showPassword ? 'text' : 'password'}
                    required
                    value={senha}
                    onChange={(e) => setSenha(e.target.value)}
                    placeholder="Mínimo 8 caracteres"
                    className="pl-10 pr-10 font-mono text-[var(--p-ink)]"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    aria-label="Exibir ou ocultar senha"
                    className="absolute right-3.5 top-1/2 -translate-y-1/2 text-[var(--p-muted)] hover:text-[var(--p-accent)] cursor-pointer"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              <div>
                <label htmlFor="reset-confirmacao" className="t-label text-[var(--p-ink)]">
                  Confirmar nova senha
                </label>
                <div className="relative">
                  <Lock className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-[var(--p-muted)]" />
                  <Input
                    id="reset-confirmacao"
                    type={showPassword ? 'text' : 'password'}
                    required
                    value={confirmacaoSenha}
                    onChange={(e) => setConfirmacaoSenha(e.target.value)}
                    placeholder="Repita a nova senha"
                    className="pl-10 font-mono text-[var(--p-ink)]"
                  />
                </div>
              </div>

              <div className="p-3 rounded-[var(--r-sm)] border border-[var(--p-line)] bg-[var(--p-surface)] grid grid-cols-1 gap-1 text-[11px] font-mono">
                <span className={passwordChecks.minLen ? 'text-[var(--ok)]' : 'text-[var(--p-muted)]'}>
                  • Mínimo de 8 caracteres
                </span>
                <span className={passwordChecks.hasUpper ? 'text-[var(--ok)]' : 'text-[var(--p-muted)]'}>
                  • Pelo menos 1 letra maiúscula
                </span>
                <span className={passwordChecks.hasLower ? 'text-[var(--ok)]' : 'text-[var(--p-muted)]'}>
                  • Pelo menos 1 letra minúscula
                </span>
                <span className={passwordChecks.hasDigit ? 'text-[var(--ok)]' : 'text-[var(--p-muted)]'}>
                  • Pelo menos 1 número
                </span>
                <span className={passwordChecks.matches ? 'text-[var(--ok)]' : 'text-[var(--p-muted)]'}>
                  • Confirmação idêntica à senha
                </span>
              </div>

              <Button
                type="submit"
                id="reset-btn-submit"
                disabled={!passwordChecks.allValid || resetMutation.isPending}
                size="lg"
                className="w-full"
              >
                {resetMutation.isPending ? 'Salvando nova senha...' : 'Redefinir senha'}
                <ArrowRight className="w-3.5 h-3.5 ml-1" />
              </Button>
            </form>
          )}
        </Card>
      </div>
    </div>
  );
};
