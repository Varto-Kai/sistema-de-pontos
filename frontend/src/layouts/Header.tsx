import React from 'react';
import { ShieldCheck, Clock, FileText, CheckCircle2, LogOut, LayoutDashboard, WifiOff } from 'lucide-react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { ThemeToggle } from '@/components/ui/ThemeToggle';
import { Badge } from '@/components/ui/Badge';
import { useAuthStore } from '@/core/auth/auth-store';
import { useOfflineQueueStore } from '@/core/offline/offline-queue-store';
import { canAccess, homeFor, ROLE_LABEL } from '@/core/auth/rbac';

const ALL_NAV_ITEMS = [
  { label: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
  { label: 'Painel Gestor (PTRP)', path: '/ptrp', icon: CheckCircle2 },
  { label: 'Espelho de Ponto', path: '/espelho', icon: FileText },
  { label: 'Auditoria Fiscal', path: '/admin', icon: ShieldCheck },
  { label: 'Bater Ponto', path: '/ponto', icon: Clock },
];

function initialsOf(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return '?';
  const first = parts[0][0] ?? '';
  const last = parts.length > 1 ? parts[parts.length - 1][0] : '';
  return (first + last).toUpperCase();
}

export const Header: React.FC = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuthStore();

  const role = user?.role;
  const navItems = ALL_NAV_ITEMS.filter((item) => canAccess(role, item.path));

  const displayName = user?.colaborador_nome || user?.email || 'Usuário';
  const queueLength = useOfflineQueueStore((s) => s.queue.length);

  const handleLogout = async () => {
    if (queueLength > 0) {
      const confirmed = window.confirm(
        `Você possui ${queueLength} marcação(ões) offline aguardando sincronização. Elas permanecerão guardadas com segurança neste dispositivo para o seu próximo login. Deseja sair agora?`
      );
      if (!confirmed) return;
    }
    await logout();
    navigate('/login', { replace: true });
  };

  return (
    <header className="sticky top-0 z-40 w-full backdrop-blur-md bg-white/80 dark:bg-slate-950/80 border-b border-slate-200/80 dark:border-slate-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        <div className="flex items-center gap-6">
          <Link to={homeFor(role)} className="flex items-center gap-2 group">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-[#FF4800] to-[#FF671C] flex items-center justify-center text-white font-black text-lg shadow-md shadow-orange-500/20 group-hover:scale-105 transition-transform">
              K
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-display font-extrabold text-xl tracking-tight text-slate-900 dark:text-white">
                  Kairós
                </span>
                {role !== 'colaborador' && <Badge variant="orange">MTP 671</Badge>}
              </div>
              <p className="text-[10px] text-slate-500 font-mono tracking-wider -mt-1 uppercase">
                Gestão Inteligente de Jornada
              </p>
            </div>
          </Link>

          <nav className="hidden md:flex items-center gap-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = location.pathname === item.path;
              return (
                <Link
                  key={item.path}
                  to={item.path}
                  className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-slate-100 dark:bg-slate-800 text-[#FF4800] dark:text-orange-400 font-semibold'
                      : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100 hover:bg-slate-50 dark:hover:bg-slate-900'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="flex items-center gap-3">
          {user && (
            <div className="hidden sm:flex items-center gap-2.5 pl-1 pr-3 py-1 rounded-xl bg-slate-100 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700/60">
              <div className="w-7 h-7 rounded-lg bg-[#141CC9] text-white flex items-center justify-center text-[11px] font-bold font-display">
                {initialsOf(displayName)}
              </div>
              <div className="leading-tight">
                <div className="text-xs font-semibold text-slate-800 dark:text-slate-100 max-w-[160px] truncate">
                  {displayName}
                </div>
                <div className="text-[10px] font-mono uppercase tracking-wider text-slate-500">
                  {ROLE_LABEL[user.role]}
                </div>
              </div>
            </div>
          )}

          {queueLength > 0 && (
            <button
              id="btn-header-sync-offline"
              type="button"
              onClick={() => useOfflineQueueStore.getState().syncQueue()}
              title={`Sincronizar ${queueLength} marcação(ões) offline pendentes`}
              className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl text-xs font-mono font-semibold bg-[#FF4800]/10 text-[#FF4800] border border-[#FF4800]/30 hover:bg-[#FF4800]/20 transition cursor-pointer animate-pulse"
            >
              <WifiOff className="w-3.5 h-3.5" />
              <span id="header-offline-count-text">{queueLength} offline</span>
            </button>
          )}

          <ThemeToggle />

          <button
            type="button"
            onClick={handleLogout}
            title="Sair da plataforma"
            aria-label="Sair da plataforma"
            className="flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700 hover:text-[#E95095] hover:border-[#E95095]/50 transition cursor-pointer"
          >
            <LogOut className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Sair</span>
          </button>
        </div>
      </div>

      {/* Navegação compacta para telas pequenas */}
      {navItems.length > 1 && (
        <nav className="md:hidden flex items-center gap-1 px-4 pb-2 overflow-x-auto">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = location.pathname === item.path;
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-medium whitespace-nowrap ${
                  isActive
                    ? 'bg-slate-100 dark:bg-slate-800 text-[#FF4800]'
                    : 'text-slate-600 dark:text-slate-400'
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                {item.label}
              </Link>
            );
          })}
        </nav>
      )}
    </header>
  );
};
