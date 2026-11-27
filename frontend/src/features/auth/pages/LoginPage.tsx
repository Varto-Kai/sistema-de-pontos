/// <reference types="vite/client" />
import React, { useState, useEffect } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Mail, Lock, Eye, EyeOff, ArrowRight, AlertTriangle, RotateCcw, CheckCircle2 } from 'lucide-react';
import { ThemeToggle } from '@/components/ui/ThemeToggle';
import { useAuthStore } from '@/core/auth/auth-store';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card } from '@/components/ui/card';

/**
 * Tela de Login — Cockpit Editorial (Papel & Selo).
 * O bloco de demonstração só aparece atrás do flag VITE_DEMO_MODE e nunca
 * exibe credenciais de marca concorrente (tangerino foi removido).
 */
const DEMO_MODE = import.meta.env.VITE_DEMO_MODE === 'true';

const DEMO_CREDS = {
  diretor: { email: 'roberto.mendes@kairos.local', pass: 'kairos123', papel: 'Diretor de Operações' },
  gestor: { email: 'mariana.costa@kairos.local', pass: 'kairos123', papel: 'Gerente de RH' },
  colaborador: { email: 'lucas.silva@kairos.local', pass: 'kairos123', papel: 'Motorista 12x36' },
  admin: { email: 'auditor@kairos.local', pass: 'kairos123', papel: 'Admin Master' },
};

export const LoginPage: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { setSession, provisionOfflineCredential } = useAuthStore();
  const resetSuccess = Boolean((location.state as { resetSuccess?: boolean } | null)?.resetSuccess);

  const [email, setEmail] = useState('');
  const [senha, setSenha] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [rateLimitSeconds, setRateLimitSeconds] = useState<number>(0);

  useEffect(() => {
    if (rateLimitSeconds <= 0) return;
    const timer = setInterval(() => {
      setRateLimitSeconds((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [rateLimitSeconds]);

  const preencherDemo = (perfil: keyof typeof DEMO_CREDS) => {
    if (!DEMO_MODE) return;
    const chosen = DEMO_CREDS[perfil];
    setEmail(chosen.email);
    setSenha(chosen.pass);
    setErrorMsg(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email.trim() || !senha || rateLimitSeconds > 0) return;

    setLoading(true);
    setErrorMsg(null);

    try {
      const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        body: JSON.stringify({ email: email.trim(), senha }),
      });

      const data = await res.json().catch(() => ({}));

      if (res.status === 429) {
        const retryHeader = res.headers.get('Retry-After');
        const secs = retryHeader ? parseInt(retryHeader, 10) : 60;
        setRateLimitSeconds(Number.isFinite(secs) && secs > 0 ? secs : 60);
        return;
      }

      if (!res.ok) {
        setErrorMsg(data.detail || 'Credenciais inválidas: e-mail ou senha incorretos.');
        setLoading(false);
        return;
      }

      setSession(data.access_token, data.usuario);

      if (data.usuario?.colaborador_id) {
        provisionOfflineCredential(senha).catch(() => {});
      }

      if (data.usuario?.role === 'colaborador') {
        navigate('/', { replace: true });
      } else {
        navigate('/ptrp', { replace: true });
      }
    } catch {
      setErrorMsg('Falha de comunicação com o servidor. Tente novamente.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      id="view-login"
      className="min-h-screen w-full flex flex-col items-center justify-center p-4 sm:p-6 relative bg-[var(--p-bg)] text-[var(--p-ink)] transition-colors duration-200"
    >
      {/* Botão de Alternância de Tema no Canto Superior */}
      <div className="fixed top-5 right-5 z-20">
        <ThemeToggle />
      </div>

      {/* Cartão de Autenticação Minimalista & Integrado */}
      <div className="w-full max-w-md">
        {/* Cabeçalho da Marca */}
        <div className="text-center mb-8 space-y-2">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-[var(--r-md)] border border-[var(--p-line)] bg-[var(--p-surface)] text-sm font-semibold text-[var(--p-accent)] shadow-[var(--shadow-float)]">
            K
          </div>
          <h1 className="t-display-m font-semibold tracking-[-0.02em] text-[var(--p-ink)]">
            Kairós
          </h1>
          <p className="t-micro text-[var(--p-muted)]">
            Registrador Eletrônico de Ponto & Jornada
          </p>
        </div>

        {/* Card Principal */}
        <Card className="p-7 sm:p-8 space-y-6">
          {/* Alerta de Bloqueio por Tentativas (Rate Limit) */}
          {rateLimitSeconds > 0 && (
            <div
              id="login-alerta"
              className="p-3.5 rounded-[var(--r-sm)] border border-[var(--warn)]/40 bg-[var(--warn)]/10 text-[var(--warn)] text-xs font-medium flex items-center space-x-2.5"
            >
              <RotateCcw className="w-4 h-4 text-[var(--warn)] shrink-0 animate-spin" />
              <span>
                Muitas tentativas. Aguarde <strong className="font-mono font-bold">{rateLimitSeconds}s</strong>.
              </span>
            </div>
          )}

          {/* Alerta de Redefinição Concluída */}
          {resetSuccess && !errorMsg && rateLimitSeconds === 0 && (
            <div
              id="login-reset-sucesso"
              className="p-3.5 rounded-[var(--r-sm)] border border-[var(--ok)]/40 bg-[var(--ok)]/10 text-[var(--ok)] text-xs font-medium flex items-center space-x-2.5"
            >
              <CheckCircle2 className="w-4 h-4 text-[var(--ok)] shrink-0" />
              <span>Senha redefinida com sucesso. Entre com sua nova senha.</span>
            </div>
          )}

          {/* Alerta de Erro de Credenciais */}
          {errorMsg && rateLimitSeconds === 0 && (
            <div
              id="login-alerta"
              className="p-3.5 rounded-[var(--r-sm)] border border-[var(--danger)]/30 bg-[var(--danger)]/10 text-[var(--danger)] text-xs font-medium flex items-center space-x-2.5"
            >
              <AlertTriangle className="w-4 h-4 text-[var(--danger)] shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}

          {/* Formulário */}
          <form id="form-login" onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label htmlFor="login-email" className="t-label text-[var(--p-ink)]">
                E-mail corporativo
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-[var(--p-muted)]" />
                <Input
                  type="email"
                  id="login-email"
                  required
                  autoFocus
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="usuario@kairos.local"
                  className="pl-10 font-mono text-[var(--p-ink)]"
                />
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label htmlFor="login-senha" className="t-label text-[var(--p-ink)] mb-0">
                  Senha
                </label>
                <Link
                  to="/esqueci-senha"
                  id="login-link-esqueci-senha"
                  className="text-[11px] font-mono text-[var(--p-accent)] hover:underline"
                >
                  Esqueci minha senha
                </Link>
              </div>
              <div className="relative">
                <Lock className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-[var(--p-muted)]" />
                <Input
                  type={showPassword ? 'text' : 'password'}
                  id="login-senha"
                  required
                  value={senha}
                  onChange={(e) => setSenha(e.target.value)}
                  placeholder="••••••••"
                  className="pl-10 pr-10 font-mono text-[var(--p-ink)] focus:border-[var(--p-accent)]"
                />
                <button
                  type="button"
                  id="btn-ver-senha"
                  onClick={() => setShowPassword((v) => !v)}
                  aria-label="Exibir ou ocultar senha"
                  className="absolute right-3.5 top-1/2 -translate-y-1/2 text-[var(--p-muted)] hover:text-[var(--p-accent)] transition cursor-pointer"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <Button
              type="submit"
              id="login-btn-submit"
              disabled={loading || rateLimitSeconds > 0}
              size="lg"
              className="w-full"
            >
              {loading ? 'Entrando...' : 'Entrar na Plataforma'}
              <ArrowRight className="w-3.5 h-3.5 ml-1" />
            </Button>
          </form>

          {/* Perfis Rápidos de Demonstração (apenas em modo demonstração) */}
          {DEMO_MODE && (
            <div className="pt-4 border-t border-[var(--p-line)] space-y-2.5">
              <div className="flex items-center justify-between text-[11px] text-[var(--p-muted)] font-mono">
                <span>Ambiente de demonstração</span>
                <span className="text-[10px] text-[var(--p-muted)]">Tenant Kairós</span>
              </div>

              <div className="grid grid-cols-2 gap-2 text-xs">
                {Object.entries(DEMO_CREDS).map(([perfil, cred]) => (
                  <button
                    key={perfil}
                    type="button"
                    onClick={() => preencherDemo(perfil as keyof typeof DEMO_CREDS)}
                    className="p-2 rounded-[var(--r-sm)] border border-[var(--p-line)] bg-[var(--p-surface)] text-[var(--p-ink)] text-left transition hover:border-[var(--p-line-strong)] cursor-pointer"
                  >
                    <div className="font-semibold text-[var(--p-ink)] text-xs">{cred.email.split('@')[0].replace('.', ' ')}</div>
                    <div className="text-[10px] font-mono text-[var(--p-muted)]">{cred.papel}</div>
                  </button>
                ))}
              </div>
            </div>
          )}
        </Card>

        {/* Rodapé do Login */}
        <div className="text-center mt-6 text-[11px] font-mono uppercase tracking-[0.12em] text-[var(--p-muted)]">
          Kairós Operações & Soluções Logísticas S/A
        </div>
      </div>
    </div>
  );
};
