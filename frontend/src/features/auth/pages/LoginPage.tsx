import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Mail, Lock, Eye, EyeOff, ArrowRight, AlertTriangle, RotateCcw } from 'lucide-react';
import { ThemeToggle } from '@/components/ui/ThemeToggle';
import { useAuthStore } from '@/core/auth/auth-store';

export const LoginPage: React.FC = () => {
  const navigate = useNavigate();
  const { setSession, provisionOfflineCredential } = useAuthStore();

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

  const preencherDemo = (perfil: 'diretor' | 'gestor' | 'colaborador' | 'admin') => {
    const creds = {
      diretor: { email: 'colaborador@tangerino.com.br', pass: 'colab123' },
      gestor: { email: 'gestor@tangerino.com.br', pass: 'gestor123' },
      colaborador: { email: 'lucas.silva@vanguardalog.com.br', pass: 'demo123' },
      admin: { email: 'admin@tangerino.com.br', pass: 'admin123' },
    };
    const chosen = creds[perfil];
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
      className="min-h-screen w-full flex flex-col items-center justify-center p-4 sm:p-6 relative bg-[#F8FAFC] dark:bg-slate-950 text-slate-900 dark:text-slate-100 transition-colors duration-200"
    >
      {/* Botão de Alternância de Tema no Canto Superior */}
      <div className="fixed top-5 right-5 z-20">
        <ThemeToggle />
      </div>

      {/* Cartão de Autenticação Minimalista & Integrado */}
      <div className="w-full max-w-md">
        {/* Cabeçalho da Marca */}
        <div className="text-center mb-8 space-y-2">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-2xl bg-slate-900 dark:bg-white text-white dark:text-slate-900 font-display font-extrabold text-xl shadow-sm mb-1">
            K
          </div>
          <h1 className="font-display font-bold text-2xl tracking-tight text-slate-900 dark:text-white">
            Kairós
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 font-sans">
            Gestão de Jornada & Telemetria Operacional
          </p>
        </div>

        {/* Card Principal */}
        <div className="card-taste rounded-2xl bg-white dark:bg-[#111622] p-7 sm:p-8 border border-slate-200/90 dark:border-slate-800 shadow-sm space-y-6">
          {/* Alerta de Bloqueio por Tentativas (Rate Limit) */}
          {rateLimitSeconds > 0 && (
            <div
              id="login-alerta"
              className="p-3.5 rounded-xl text-xs font-medium border bg-amber-50 dark:bg-amber-950/30 text-amber-800 dark:text-amber-300 border-amber-200 dark:border-amber-900/60 flex items-center space-x-2.5"
            >
              <RotateCcw className="w-4 h-4 text-amber-600 dark:text-amber-400 shrink-0 animate-spin" />
              <span>
                Muitas tentativas. Aguarde <strong className="font-mono font-bold">{rateLimitSeconds}s</strong>.
              </span>
            </div>
          )}

          {/* Alerta de Erro de Credenciais */}
          {errorMsg && rateLimitSeconds === 0 && (
            <div
              id="login-alerta"
              className="p-3.5 rounded-xl text-xs font-medium border bg-rose-50 dark:bg-rose-950/30 text-rose-800 dark:text-rose-300 border-rose-200 dark:border-rose-900/60 flex items-center space-x-2.5"
            >
              <AlertTriangle className="w-4 h-4 text-rose-600 dark:text-rose-400 shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}

          {/* Formulário */}
          <form id="form-login" onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label
                htmlFor="login-email"
                className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1.5"
              >
                E-mail corporativo
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
                <input
                  type="email"
                  id="login-email"
                  required
                  autoFocus
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="usuario@vanguardalog.com.br"
                  className="w-full rounded-xl bg-slate-50 dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 pl-10 pr-4 py-2.5 text-xs text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-slate-600 focus:outline-hidden focus:border-slate-900 dark:focus:border-slate-300 focus:ring-1 focus:ring-slate-900 dark:focus:ring-slate-300 transition"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="login-senha"
                className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1.5"
              >
                Senha
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
                <input
                  type={showPassword ? 'text' : 'password'}
                  id="login-senha"
                  required
                  value={senha}
                  onChange={(e) => setSenha(e.target.value)}
                  placeholder="••••••••"
                  className="w-full rounded-xl bg-slate-50 dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 pl-10 pr-10 py-2.5 text-xs text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-slate-600 focus:outline-hidden focus:border-slate-900 dark:focus:border-slate-300 focus:ring-1 focus:ring-slate-900 dark:focus:ring-slate-300 transition font-mono"
                />
                <button
                  type="button"
                  id="btn-ver-senha"
                  onClick={() => setShowPassword((v) => !v)}
                  aria-label="Exibir ou ocultar senha"
                  className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 focus:outline-hidden transition cursor-pointer"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              id="login-btn-submit"
              disabled={loading || rateLimitSeconds > 0}
              className="w-full py-2.5 bg-slate-900 hover:bg-slate-800 dark:bg-white dark:hover:bg-slate-100 dark:text-slate-900 text-white font-semibold text-xs rounded-xl shadow-xs transition flex items-center justify-center space-x-2 cursor-pointer disabled:opacity-50 mt-1"
            >
              <span>{loading ? 'Entrando...' : 'Entrar na Plataforma'}</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </form>

          {/* Perfis Rápidos de Demonstração */}
          <div className="pt-4 border-t border-slate-100 dark:border-slate-800/80 space-y-2.5">
            <div className="flex items-center justify-between text-[11px] text-slate-400 font-mono">
              <span>Perfis para Demonstração</span>
              <span className="text-[10px] text-slate-400">Vanguarda Logística</span>
            </div>

            <div className="grid grid-cols-2 gap-2 text-xs">
              <button
                type="button"
                onClick={() => preencherDemo('diretor')}
                className="p-2 rounded-xl border border-slate-200 dark:border-slate-800 hover:border-slate-400 dark:hover:border-slate-700 bg-slate-50/50 dark:bg-slate-900/50 text-left transition cursor-pointer"
              >
                <div className="font-semibold text-slate-800 dark:text-slate-200 text-xs">
                  Roberto Mendes
                </div>
                <div className="text-[10px] text-slate-400 font-mono">
                  Diretor de Operações
                </div>
              </button>

              <button
                type="button"
                onClick={() => preencherDemo('gestor')}
                className="p-2 rounded-xl border border-slate-200 dark:border-slate-800 hover:border-slate-400 dark:hover:border-slate-700 bg-slate-50/50 dark:bg-slate-900/50 text-left transition cursor-pointer"
              >
                <div className="font-semibold text-slate-800 dark:text-slate-200 text-xs">
                  Mariana Costa
                </div>
                <div className="text-[10px] text-slate-400 font-mono">
                  Gerente de RH
                </div>
              </button>

              <button
                type="button"
                onClick={() => preencherDemo('colaborador')}
                className="p-2 rounded-xl border border-slate-200 dark:border-slate-800 hover:border-slate-400 dark:hover:border-slate-700 bg-slate-50/50 dark:bg-slate-900/50 text-left transition cursor-pointer"
              >
                <div className="font-semibold text-slate-800 dark:text-slate-200 text-xs">
                  Lucas Silva
                </div>
                <div className="text-[10px] text-slate-400 font-mono">
                  Motorista 12x36
                </div>
              </button>

              <button
                type="button"
                onClick={() => preencherDemo('admin')}
                className="p-2 rounded-xl border border-slate-200 dark:border-slate-800 hover:border-slate-400 dark:hover:border-slate-700 bg-slate-50/50 dark:bg-slate-900/50 text-left transition cursor-pointer"
              >
                <div className="font-semibold text-slate-800 dark:text-slate-200 text-xs">
                  Auditor Fiscal
                </div>
                <div className="text-[10px] text-slate-400 font-mono">
                  Admin Master
                </div>
              </button>
            </div>
          </div>
        </div>

        {/* Rodapé do Login */}
        <div className="text-center mt-6 text-xs text-slate-400">
          Vanguarda Operações & Soluções Logísticas S/A
        </div>
      </div>
    </div>
  );
};
