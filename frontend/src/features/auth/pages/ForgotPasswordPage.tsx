import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Mail, ArrowLeft, ArrowRight, CheckCircle2, AlertTriangle } from 'lucide-react';
import { ThemeToggle } from '@/components/ui/ThemeToggle';
import { apiClient, ApiError } from '@/core/api/client';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card } from '@/components/ui/card';

export const ForgotPasswordPage: React.FC = () => {
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email.trim() || loading) return;

    setLoading(true);
    setErrorMsg(null);
    setSuccessMsg(null);

    try {
      const data = await apiClient<{ sucesso: boolean; mensagem: string }>(
        '/api/auth/forgot-password',
        {
          method: 'POST',
          body: JSON.stringify({ email: email.trim() }),
        }
      );
      setSuccessMsg(
        data.mensagem ||
          'Se o e-mail informado estiver cadastrado e ativo, enviaremos um link de redefinição de senha.'
      );
    } catch (err) {
      if (err instanceof ApiError) {
        setErrorMsg(err.message);
      } else {
        setErrorMsg('Falha de comunicação com o servidor. Tente novamente.');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      id="view-forgot-password"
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
            Recuperar acesso
          </h1>
          <p className="t-micro text-[var(--p-muted)]">
            Informe seu e-mail corporativo para receber o link de redefinição
          </p>
        </div>

        <Card className="p-7 sm:p-8 space-y-6">
          {errorMsg && (
            <div
              id="forgot-alerta"
              className="p-3.5 rounded-[var(--r-sm)] border border-[var(--danger)]/30 bg-[var(--danger)]/10 text-[var(--danger)] text-xs font-medium flex items-center space-x-2.5"
            >
              <AlertTriangle className="w-4 h-4 text-[var(--danger)] shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}

          {successMsg ? (
            <div className="space-y-4">
              <div
                id="forgot-sucesso"
                className="p-4 rounded-[var(--r-sm)] border border-[var(--ok)]/40 bg-[var(--ok)]/10 text-[var(--ok)] text-xs font-medium flex items-start space-x-2.5"
              >
                <CheckCircle2 className="w-4 h-4 text-[var(--ok)] shrink-0 mt-0.5" />
                <span>{successMsg}</span>
              </div>
              <Link
                to="/login"
                className="inline-flex items-center gap-1.5 text-xs font-mono text-[var(--p-accent)] hover:underline"
              >
                <ArrowLeft className="w-3.5 h-3.5" />
                Voltar para o login
              </Link>
            </div>
          ) : (
            <form id="form-forgot-password" onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label htmlFor="forgot-email" className="t-label text-[var(--p-ink)]">
                  E-mail corporativo
                </label>
                <div className="relative">
                  <Mail className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-[var(--p-muted)]" />
                  <Input
                    type="email"
                    id="forgot-email"
                    required
                    autoFocus
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="usuario@kairos.local"
                    className="pl-10 font-mono text-[var(--p-ink)]"
                  />
                </div>
              </div>

              <Button
                type="submit"
                id="forgot-btn-submit"
                disabled={loading}
                size="lg"
                className="w-full"
              >
                {loading ? 'Enviando...' : 'Enviar link de redefinição'}
                <ArrowRight className="w-3.5 h-3.5 ml-1" />
              </Button>

              <div className="pt-2 text-center">
                <Link
                  to="/login"
                  className="inline-flex items-center gap-1.5 text-xs font-mono text-[var(--p-muted)] hover:text-[var(--p-ink)]"
                >
                  <ArrowLeft className="w-3.5 h-3.5" />
                  Voltar para o login
                </Link>
              </div>
            </form>
          )}
        </Card>
      </div>
    </div>
  );
};
