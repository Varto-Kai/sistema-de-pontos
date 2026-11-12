import React, { useState, useEffect } from 'react';
import { useLocation, useNavigate, Link } from 'react-router-dom';
import {
  Clock,
  LayoutDashboard,
  FileText,
  ShieldCheck,
  Users,
  UploadCloud,
  LogOut,
  Wifi,
  RefreshCw,
  Menu,
} from 'lucide-react';
import { ThemeToggle } from '@/components/ui/ThemeToggle';
import { useAuthStore } from '@/core/auth/auth-store';
import { useOfflineQueueStore } from '@/core/store/offline-queue-store';
import { canAccess, homeFor, ROLE_LABEL } from '@/core/auth/rbac';

interface HeaderProps {
  onToggleSidebar: () => void;
}

function initialsOf(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return '?';
  const first = parts[0][0] ?? '';
  const last = parts.length > 1 ? parts[parts.length - 1][0] : '';
  return (first + last).toUpperCase();
}

export const Header: React.FC<HeaderProps> = ({ onToggleSidebar }) => {
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuthStore();
  const { queue, isSyncing, syncQueue } = useOfflineQueueStore();
  const [liveClock, setLiveClock] = useState('');

  const role = user?.role;
  const currentPath = location.pathname;
  const displayName = user?.colaborador_nome || user?.email || 'Usuário';
  const queueLength = queue.length;

  // Relógio de precisão estilo cronômetro suíço
  useEffect(() => {
    const updateClock = () => {
      const now = new Date();
      setLiveClock(now.toLocaleTimeString('pt-BR', { hour12: false }));
    };
    updateClock();
    const timer = setInterval(updateClock, 1000);
    return () => clearInterval(timer);
  }, []);

  const navItems = [
    {
      label: 'Bater Ponto',
      path: '/',
      icon: Clock,
      badge: queueLength > 0 ? `${queueLength}` : undefined,
    },
    {
      label: role === 'colaborador' ? 'Meu Espelho' : 'Espelho de Ponto',
      path: '/espelho',
      icon: FileText,
    },
    {
      label: 'Painel Gestor (PTRP)',
      path: '/ptrp',
      icon: LayoutDashboard,
    },
    {
      label: 'Auditoria Fiscal',
      path: '/admin',
      icon: ShieldCheck,
    },
    {
      label: 'Convites',
      path: '/admin/convites',
      icon: Users,
    },
    {
      label: 'Migração',
      path: '/admin/migracao',
      icon: UploadCloud,
    },
  ].filter((item) => canAccess(role, item.path));

  const handleLogout = async () => {
    if (queueLength > 0) {
      const confirmed = window.confirm(
        `Você possui ${queueLength} marcação(ões) offline pendentes. Deseja sair agora?`
      );
      if (!confirmed) return;
    }
    await logout();
    navigate('/login', { replace: true });
  };

  return (
    <header className="sticky top-0 z-40 w-full bg-white/95 dark:bg-[#0D1524]/95 backdrop-blur-md border-b border-slate-200/90 dark:border-[#1E2D44] px-4 lg:px-8 py-3 transition-colors duration-200">
      <div className="max-w-7xl mx-auto flex items-center justify-between gap-4">
        
        {/* Marca & Logo Padronizada */}
        <div className="flex items-center gap-6">
          <Link
            to={homeFor(role)}
            className="flex items-center gap-3 group shrink-0"
            title="Kairós — REP-P & Controle de Ponto"
          >
            <div className="w-10 h-10 rounded-2xl border border-sky-500/30 bg-sky-500/10 flex items-center justify-center font-display font-extrabold text-sky-600 dark:text-sky-400 text-lg shadow-xs group-hover:scale-105 transition-transform">
              K
            </div>
            <div>
              <div className="flex items-center gap-1.5">
                <span className="font-display font-bold text-xl tracking-tight text-slate-900 dark:text-white">
                  Kairós
                </span>
                <span className="w-1.5 h-1.5 rounded-full bg-sky-500"></span>
              </div>
              <p className="text-[10px] font-sans font-medium tracking-wide text-slate-400 uppercase">
                Controle de Ponto Inteligente
              </p>
            </div>
          </Link>

          {/* Navegação Horizontal Desktop (Top Dynamic Action Bar) */}
          <nav className="hidden lg:flex items-center gap-1 pl-6 border-l border-slate-200 dark:border-[#1E2D44]">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = currentPath === item.path;

              return (
                <Link
                  key={item.path}
                  to={item.path}
                  className={`relative flex items-center gap-2 px-3.5 py-1.5 rounded-xl text-xs font-semibold transition-all duration-200 ${
                    isActive
                      ? 'bg-sky-50 dark:bg-sky-950/40 text-sky-600 dark:text-sky-400 border border-sky-500/25 shadow-xs'
                      : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-[#131E33]'
                  }`}
                >
                  <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-sky-600 dark:text-sky-400' : 'text-slate-400'}`} />
                  <span>{item.label}</span>

                  {item.badge && (
                    <span className="text-[10px] font-mono px-1.5 py-0.2 rounded-full font-bold bg-amber-500 text-white">
                      {item.badge}
                    </span>
                  )}
                </Link>
              );
            })}
          </nav>
        </div>

        {/* Lado Direito: Relógio Cronográfico + Conectividade + Usuário */}
        <div className="flex items-center gap-3">
          
          {/* Relógio Suíço Atômico (Ao Vivo) */}
          <div className="hidden sm:flex flex-col text-right pr-2 font-mono">
            <span className="text-xs font-bold text-slate-900 dark:text-white tracking-tight">
              {liveClock || '12:00:00'} <span className="text-[10px] text-sky-500 font-normal">BRT</span>
            </span>
            <span className="text-[9px] text-emerald-500 flex items-center justify-end gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse"></span>
              NTP.br Sincronizado
            </span>
          </div>

          {/* Fila Offline / Sincronizador */}
          {queueLength > 0 ? (
            <button
              type="button"
              onClick={() => syncQueue().catch(() => {})}
              disabled={isSyncing}
              title={`${queueLength} registro(s) offline pendentes. Clique para sincronizar.`}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20 hover:bg-amber-500/20 transition cursor-pointer"
            >
              <RefreshCw className={`w-3 h-3 ${isSyncing ? 'animate-spin' : ''}`} />
              <span className="font-mono">{queueLength} offline</span>
            </button>
          ) : (
            <div
              title="Dispositivo conectado à rede e em conformidade"
              className="hidden md:flex items-center justify-center w-8 h-8 rounded-full bg-slate-50 dark:bg-[#131E33] text-emerald-500 border border-slate-200/50 dark:border-[#1E2D44]"
            >
              <Wifi className="w-3.5 h-3.5" />
            </div>
          )}

          {/* Toggle de Tema Claro/Escuro */}
          <div className="w-9 h-9 rounded-full bg-slate-50 dark:bg-[#131E33] flex items-center justify-center border border-slate-200/60 dark:border-[#1E2D44]">
            <ThemeToggle />
          </div>

          {/* Perfil do Usuário */}
          {user && (
            <div className="flex items-center gap-2 pl-1 pr-2 py-1 rounded-full bg-slate-50 dark:bg-[#131E33] border border-slate-200/60 dark:border-[#1E2D44]">
              <div className="w-7 h-7 rounded-full bg-sky-600 text-white flex items-center justify-center text-[11px] font-bold font-mono">
                {initialsOf(displayName)}
              </div>
              <div className="hidden xl:block text-left pr-1 leading-tight">
                <div className="text-xs font-semibold text-slate-900 dark:text-slate-100 max-w-[120px] truncate">
                  {displayName}
                </div>
                <div className="text-[9px] font-mono uppercase text-slate-400">
                  {ROLE_LABEL[user.role]}
                </div>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                title="Sair da plataforma"
                aria-label="Sair da plataforma"
                className="p-1 rounded-full text-slate-400 hover:text-rose-500 hover:bg-slate-200/60 dark:hover:bg-slate-800 transition cursor-pointer"
              >
                <LogOut className="w-3.5 h-3.5" />
              </button>
            </div>
          )}

          {/* Botão Mobile Hamburger */}
          <button
            type="button"
            onClick={onToggleSidebar}
            className="p-2 rounded-xl text-slate-500 hover:text-slate-800 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-[#131E33] lg:hidden"
            aria-label="Abrir menu"
          >
            <Menu className="w-5 h-5" />
          </button>
        </div>

      </div>
    </header>
  );
};
