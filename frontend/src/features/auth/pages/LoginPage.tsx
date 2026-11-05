import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Clock, Mail, Lock, Eye, EyeOff, ArrowRight, AlertTriangle, RotateCcw } from 'lucide-react';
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

  const preencherDemo = (perfil: 'gestor' | 'colaborador' | 'admin') => {
    const creds = {
      gestor: { email: 'gestor@tangerino.com.br', pass: 'gestor123' },
      colaborador: { email: 'colaborador@tangerino.com.br', pass: 'colab123' },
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

      // Provisiona credencial offline assinada de forma transparente (TASK-044)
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
      className="min-h-screen w-full flex items-center justify-center p-4 sm:p-6 relative overflow-hidden bg-slate-50 dark:bg-slate-950 bg-mesh-kairos transition-colors duration-200"
    >
      {/* Halos atmosféricos de fundo (GBSN Orange & Deep Indigo) */}
      <div
        className="pointer-events-none fixed -top-32 -left-32 w-96 h-96 rounded-full opacity-20 blur-3xl"
        style={{ background: 'radial-gradient(circle, #FF4800 0%, transparent 70%)' }}
      />
      <div
        className="pointer-events-none fixed -bottom-32 -right-32 w-96 h-96 rounded-full opacity-20 blur-3xl"
        style={{ background: 'radial-gradient(circle, #5646CE 0%, transparent 70%)' }}
      />

      {/* Alternador de Tema Claro / Escuro */}
      <div className="fixed top-5 right-5 z-40 flex items-center gap-2">
        <ThemeToggle />
      </div>

      <div className="w-full max-w-md rounded-2xl bg-white/95 dark:bg-slate-900/95 border border-slate-200/80 dark:border-slate-800 shadow-xl backdrop-blur-md relative z-10 p-7 sm:p-9 space-y-6">
        {/* Cabeçalho com Marca GBSN + Kairós */}
        <div className="flex items-start justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-11 h-11 rounded-2xl bg-gradient-to-tr from-[#FF4800] to-[#FF671C] flex items-center justify-center text-white shadow-md shadow-[#FF4800]/25">
              <Clock className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-extrabold tracking-tight font-display text-slate-900 dark:text-white">
                  Kairós
                </h1>
                <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-[#FF4800]/10 text-[#FF4800] border border-[#FF4800]/20">
                  GBSN HR
                </span>
              </div>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                Gestão de Jornada & Conformidade REP-P
              </p>
            </div>
          </div>

          <div className="text-right font-mono">
            <span className="inline-flex items-center gap-1.5 text-[11px] font-medium px-2.5 py-1 rounded-full bg-[#46C655]/15 text-[#2a8a36] dark:text-[#79DCA6]">
              <span className="w-1.5 h-1.5 rounded-full bg-[#46C655]" />
              Portaria 671
            </span>
          </div>
        </div>

        {/* Alerta de Rate Limit (Cronômetro Regressivo) */}
        {rateLimitSeconds > 0 && (
          <div
            id="login-alerta"
            className="p-3.5 rounded-xl text-xs font-medium border bg-amber-50 dark:bg-amber-950/40 text-amber-900 dark:text-amber-300 border-amber-300 dark:border-amber-800 flex items-center space-x-2.5"
          >
            <RotateCcw className="w-4 h-4 text-amber-700 dark:text-amber-400 shrink-0 animate-spin" />
            <span>
              Limite de tentativas excedido. Aguarde{' '}
              <strong className="font-mono font-bold">{rateLimitSeconds}s</strong>.
            </span>
          </div>
        )}

        {/* Alerta de Erro de Credenciais */}
        {errorMsg && rateLimitSeconds === 0 && (
          <div
            id="login-alerta"
            className="p-3.5 rounded-xl text-xs font-medium border bg-rose-50 dark:bg-rose-950/40 text-rose-800 dark:text-rose-300 border-rose-200 dark:border-rose-800 flex items-center space-x-2.5"
          >
            <AlertTriangle className="w-4 h-4 text-rose-600 dark:text-rose-400 shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}

        {/* Formulário de Autenticação */}
        <form id="form-login" onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label
              htmlFor="login-email"
              className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5"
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
                placeholder="nome@empresa.com.br"
                className="w-full rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 pl-10 pr-4 py-2.5 text-xs text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:border-[#FF4800] focus:ring-2 focus:ring-[#FF4800]/15 transition"
              />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label
                htmlFor="login-senha"
                className="block text-xs font-semibold text-slate-700 dark:text-slate-300"
              >
                Senha de acesso
              </label>
              <span className="text-[11px] font-mono text-slate-400">SHA-256 Auth</span>
            </div>
            <div className="relative">
              <Lock className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
              <input
                type={showPassword ? 'text' : 'password'}
                id="login-senha"
                required
                value={senha}
                onChange={(e) => setSenha(e.target.value)}
                placeholder="••••••••"
                className="w-full rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 pl-10 pr-10 py-2.5 text-xs text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:border-[#FF4800] focus:ring-2 focus:ring-[#FF4800]/15 transition"
              />
              <button
                type="button"
                id="btn-ver-senha"
                onClick={() => setShowPassword((v) => !v)}
                aria-label="Exibir ou ocultar senha"
                className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-[#FF4800] focus:outline-none transition cursor-pointer"
                title="Exibir ou ocultar senha"
              >
                {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          <button
            type="submit"
            id="login-btn-submit"
            disabled={loading || rateLimitSeconds > 0}
            className="w-full py-3 bg-[#FF4800] hover:bg-[#E03E00] disabled:opacity-60 text-white font-semibold text-xs rounded-xl shadow-md shadow-[#FF4800]/20 transition flex items-center justify-center space-x-2 cursor-pointer"
          >
            <span>
              {rateLimitSeconds > 0
                ? 'Terminal Bloqueado'
                : loading
                  ? 'Autenticando...'
                  : 'Entrar na Plataforma'}
            </span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </form>

        {/* Credenciais de Homologação Técnica (1-Click RBAC) */}
        <div className="space-y-3 pt-4 border-t border-slate-200 dark:border-slate-800">
          <div className="flex items-center justify-between text-[11px] text-slate-500 dark:text-slate-400">
            <span className="font-medium">Acesso Rápido de Demonstração</span>
            <span className="px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 font-mono text-[10px]">
              1-Click
            </span>
          </div>
          <div className="grid grid-cols-3 gap-2.5">
            <button
              type="button"
              onClick={() => preencherDemo('gestor')}
              className="rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700/70 p-2.5 hover:border-[#FF4800] text-left transition group cursor-pointer"
              title="Gestora Mariana (gestor@tangerino.com.br)"
            >
              <div className="flex items-center gap-1.5 mb-0.5">
                <span className="w-2 h-2 rounded-full bg-[#FF4800]" />
                <span className="text-xs font-bold text-slate-800 dark:text-slate-200 group-hover:text-[#FF4800] transition">
                  Gestora
                </span>
              </div>
              <span className="text-[11px] text-slate-500 dark:text-slate-400 block truncate">
                Mariana
              </span>
            </button>

            <button
              type="button"
              onClick={() => preencherDemo('colaborador')}
              className="rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700/70 p-2.5 hover:border-[#46C655] text-left transition group cursor-pointer"
              title="Colaborador Victor (colaborador@tangerino.com.br)"
            >
              <div className="flex items-center gap-1.5 mb-0.5">
                <span className="w-2 h-2 rounded-full bg-[#46C655]" />
                <span className="text-xs font-bold text-slate-800 dark:text-slate-200 group-hover:text-[#46C655] transition">
                  Colaborador
                </span>
              </div>
              <span className="text-[11px] text-slate-500 dark:text-slate-400 block truncate">
                Victor (CLT)
              </span>
            </button>

            <button
              type="button"
              onClick={() => preencherDemo('admin')}
              className="rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700/70 p-2.5 hover:border-[#5646CE] text-left transition group cursor-pointer"
              title="Administrador (admin@tangerino.com.br)"
            >
              <div className="flex items-center gap-1.5 mb-0.5">
                <span className="w-2 h-2 rounded-full bg-[#5646CE]" />
                <span className="text-xs font-bold text-slate-800 dark:text-slate-200 group-hover:text-[#5646CE] transition">
                  Auditor
                </span>
              </div>
              <span className="text-[11px] text-slate-500 dark:text-slate-400 block truncate">
                Admin RH
              </span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

