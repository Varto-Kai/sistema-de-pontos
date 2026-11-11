import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Mail, Lock, Eye, EyeOff, ArrowRight, AlertTriangle, RotateCcw, ShieldCheck, Activity, Users, Truck } from 'lucide-react';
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
      className="min-h-screen w-full flex items-center justify-center p-4 sm:p-8 relative overflow-hidden bg-slate-950 text-slate-100 selection:bg-[#FF4800] selection:text-white transition-colors duration-200"
    >
      {/* Micro-grid técnico de alta precisão (Anti-AI Slop) */}
      <div 
        className="pointer-events-none fixed inset-0 opacity-[0.035] dark:opacity-[0.04]"
        style={{
          backgroundImage: 'radial-gradient(#ffffff 1px, transparent 1px)',
          backgroundSize: '24px 24px'
        }}
      />

      {/* Halos atmosféricos intencionais de engenharia (GBSN Orange & Deep Indigo) */}
      <div
        className="pointer-events-none fixed -top-40 -left-40 w-[32rem] h-[32rem] rounded-full opacity-20 blur-[100px]"
        style={{ background: 'radial-gradient(circle, #FF4800 0%, transparent 70%)' }}
      />
      <div
        className="pointer-events-none fixed -bottom-40 -right-40 w-[32rem] h-[32rem] rounded-full opacity-15 blur-[100px]"
        style={{ background: 'radial-gradient(circle, #141CC9 0%, transparent 70%)' }}
      />

      {/* Alternador de Tema */}
      <div className="fixed top-6 right-6 z-40 flex items-center gap-2">
        <ThemeToggle />
      </div>

      {/* Painel Executivo Split / Card Central de Alta Fidelidade */}
      <div className="w-full max-w-4xl grid grid-cols-1 lg:grid-cols-12 rounded-3xl bg-slate-900/90 dark:bg-[#0c1017]/95 border border-slate-800 shadow-2xl backdrop-blur-xl relative z-10 overflow-hidden">
        
        {/* Coluna Esquerda: Telemetria & Identidade Corporativa */}
        <div className="lg:col-span-5 p-8 sm:p-10 border-b lg:border-b-0 lg:border-r border-slate-800/80 flex flex-col justify-between bg-gradient-to-b from-slate-900/40 to-slate-950/60">
          <div className="space-y-6">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-[#FF4800] to-[#FF671C] flex items-center justify-center text-white shadow-lg shadow-[#FF4800]/20 font-display font-black text-xl">
                K
              </div>
              <div>
                <h1 className="text-2xl font-black tracking-tight font-display text-white">
                  Kairós
                </h1>
                <p className="text-[11px] font-mono text-slate-400 uppercase tracking-wider">
                  Enterprise Ledger
                </p>
              </div>
            </div>

            <div className="space-y-2">
              <h2 className="font-display font-bold text-lg text-slate-100 tracking-tight leading-snug">
                Plataforma de Gestão de Jornada & Telemetria em Tempo Real
              </h2>
              <p className="text-xs text-slate-400 leading-relaxed font-sans">
                Controle operacional rigoroso, coleta livre e cálculo automatizado de tolerâncias CLT para operações de alto volume.
              </p>
            </div>

            {/* Telemetria do Ambiente Corporativo Ativo */}
            <div className="space-y-2.5 pt-2">
              <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 text-xs font-mono space-y-1.5">
                <div className="flex items-center justify-between text-slate-400 text-[11px]">
                  <span>EMPRESA ATIVA</span>
                  <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                </div>
                <div className="font-bold text-slate-200 truncate">
                  Vanguarda Logística S/A
                </div>
                <div className="text-[10px] text-slate-500">
                  CNPJ: 19.842.026/0001-99
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2 text-xs font-mono">
                <div className="p-2.5 rounded-xl bg-slate-950/40 border border-slate-800/80">
                  <div className="text-[10px] text-slate-500 uppercase">Equipe</div>
                  <div className="font-bold text-slate-200 mt-0.5">15 Colabs</div>
                </div>
                <div className="p-2.5 rounded-xl bg-slate-950/40 border border-slate-800/80">
                  <div className="text-[10px] text-slate-500 uppercase">Escalas</div>
                  <div className="font-bold text-slate-200 mt-0.5">5x2 · 6x1 · 12x36</div>
                </div>
              </div>
            </div>
          </div>

          <div className="pt-6 border-t border-slate-800/60 text-[11px] font-mono text-slate-500 flex items-center justify-between">
            <span>Ambiente Operacional Seguro</span>
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
          </div>
        </div>

        {/* Coluna Direita: Formulário de Autenticação */}
        <div className="lg:col-span-7 p-8 sm:p-10 flex flex-col justify-between space-y-6">
          <div>
            <div className="mb-6">
              <h3 className="font-display font-bold text-xl text-white tracking-tight">
                Acesse seu Terminal
              </h3>
              <p className="text-xs text-slate-400 mt-1">
                Insira suas credenciais ou selecione um perfil de demonstração
              </p>
            </div>

            {/* Alerta de Rate Limit */}
            {rateLimitSeconds > 0 && (
              <div
                id="login-alerta"
                className="mb-4 p-3.5 rounded-xl text-xs font-mono border bg-amber-950/40 text-amber-300 border-amber-800 flex items-center space-x-2.5"
              >
                <RotateCcw className="w-4 h-4 text-amber-400 shrink-0 animate-spin" />
                <span>
                  Bloqueio temporário. Aguarde <strong className="font-bold">{rateLimitSeconds}s</strong>.
                </span>
              </div>
            )}

            {/* Alerta de Erro */}
            {errorMsg && rateLimitSeconds === 0 && (
              <div
                id="login-alerta"
                className="mb-4 p-3.5 rounded-xl text-xs font-medium border bg-rose-950/40 text-rose-300 border-rose-800 flex items-center space-x-2.5"
              >
                <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
                <span>{errorMsg}</span>
              </div>
            )}

            {/* Formulário */}
            <form id="form-login" onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label
                  htmlFor="login-email"
                  className="block text-xs font-medium text-slate-300 mb-1.5"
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
                    className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 pl-10 pr-4 py-2.5 text-xs text-white placeholder:text-slate-500 focus:outline-none focus:border-[#FF4800] focus:ring-1 focus:ring-[#FF4800] transition font-sans"
                  />
                </div>
              </div>

              <div>
                <label
                  htmlFor="login-senha"
                  className="block text-xs font-medium text-slate-300 mb-1.5"
                >
                  Senha de acesso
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
                    className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 pl-10 pr-10 py-2.5 text-xs text-white placeholder:text-slate-500 focus:outline-none focus:border-[#FF4800] focus:ring-1 focus:ring-[#FF4800] transition font-mono"
                  />
                  <button
                    type="button"
                    id="btn-ver-senha"
                    onClick={() => setShowPassword((v) => !v)}
                    aria-label="Exibir ou ocultar senha"
                    className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-[#FF4800] focus:outline-none transition cursor-pointer"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                id="login-btn-submit"
                disabled={loading || rateLimitSeconds > 0}
                className="w-full py-3 bg-[#FF4800] hover:bg-[#E03E00] disabled:opacity-60 text-white font-semibold text-xs rounded-xl shadow-lg shadow-[#FF4800]/25 transition flex items-center justify-center space-x-2 cursor-pointer mt-2"
              >
                <span>
                  {rateLimitSeconds > 0
                    ? 'Terminal Temporariamente Bloqueado'
                    : loading
                      ? 'Autenticando...'
                      : 'Entrar na Plataforma'}
                </span>
                <ArrowRight className="w-4 h-4" />
              </button>
            </form>
          </div>

          {/* Perfis Executivos de Demonstração (Seleção Rápida) */}
          <div className="space-y-3 pt-5 border-t border-slate-800">
            <div className="flex items-center justify-between text-[11px] font-mono text-slate-400">
              <span>Perfis Demonstrativos Prontos</span>
              <span className="text-[10px] text-slate-500 uppercase">Selecione para preencher</span>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              <button
                type="button"
                onClick={() => preencherDemo('diretor')}
                className="rounded-xl bg-slate-950/60 border border-slate-800 p-2.5 hover:border-[#FF4800] hover:bg-slate-800/40 text-left transition group cursor-pointer"
                title="Diretor de Operações Roberto Mendes"
              >
                <div className="flex items-center gap-1.5 mb-1">
                  <Activity className="w-3.5 h-3.5 text-[#FF4800]" />
                  <span className="text-[11px] font-bold text-slate-200 group-hover:text-[#FF4800] transition">
                    Diretor
                  </span>
                </div>
                <span className="text-[10px] font-mono text-slate-400 block truncate">
                  Roberto M.
                </span>
              </button>

              <button
                type="button"
                onClick={() => preencherDemo('gestor')}
                className="rounded-xl bg-slate-950/60 border border-slate-800 p-2.5 hover:border-indigo-400 hover:bg-slate-800/40 text-left transition group cursor-pointer"
                title="Gerente de RH Mariana Costa"
              >
                <div className="flex items-center gap-1.5 mb-1">
                  <Users className="w-3.5 h-3.5 text-indigo-400" />
                  <span className="text-[11px] font-bold text-slate-200 group-hover:text-indigo-400 transition">
                    Gestora
                  </span>
                </div>
                <span className="text-[10px] font-mono text-slate-400 block truncate">
                  Mariana C.
                </span>
              </button>

              <button
                type="button"
                onClick={() => preencherDemo('colaborador')}
                className="rounded-xl bg-slate-950/60 border border-slate-800 p-2.5 hover:border-emerald-400 hover:bg-slate-800/40 text-left transition group cursor-pointer"
                title="Motorista 12x36 Lucas Silva"
              >
                <div className="flex items-center gap-1.5 mb-1">
                  <Truck className="w-3.5 h-3.5 text-emerald-400" />
                  <span className="text-[11px] font-bold text-slate-200 group-hover:text-emerald-400 transition">
                    Motorista
                  </span>
                </div>
                <span className="text-[10px] font-mono text-slate-400 block truncate">
                  Lucas S.
                </span>
              </button>

              <button
                type="button"
                onClick={() => preencherDemo('admin')}
                className="rounded-xl bg-slate-950/60 border border-slate-800 p-2.5 hover:border-purple-400 hover:bg-slate-800/40 text-left transition group cursor-pointer"
                title="Auditoria & Compliance Fiscal"
              >
                <div className="flex items-center gap-1.5 mb-1">
                  <ShieldCheck className="w-3.5 h-3.5 text-purple-400" />
                  <span className="text-[11px] font-bold text-slate-200 group-hover:text-purple-400 transition">
                    Auditor
                  </span>
                </div>
                <span className="text-[10px] font-mono text-slate-400 block truncate">
                  Admin RH
                </span>
              </button>
            </div>
          </div>
        </div>

      </div>
    </div>
  );
};
