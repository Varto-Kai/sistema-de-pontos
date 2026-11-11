import React, { useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import {
  Search,
  Bell,
  Menu,
  LogOut,
  Wifi,
  RefreshCw,
} from 'lucide-react';
import { ThemeToggle } from '@/components/ui/ThemeToggle';
import { useAuthStore } from '@/core/auth/auth-store';
import { useOfflineQueueStore } from '@/core/store/offline-queue-store';
import { ROLE_LABEL } from '@/core/auth/rbac';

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

const PAGE_TITLES: Record<string, { title: string; subtitle: string }> = {
  '/': {
    title: 'Registro de Ponto',
    subtitle: 'Coleta livre e irrestrita com certificação digital',
  },
  '/espelho': {
    title: 'Espelho de Ponto',
    subtitle: 'Demonstrativo oficial de jornada, apuração e saldo',
  },
  '/ptrp': {
    title: 'Painel Gestor (PTRP)',
    subtitle: 'Monitoramento da equipe, tratamento de exceções e ajustes',
  },
  '/admin': {
    title: 'Auditoria Fiscal',
    subtitle: 'Conformidade Portaria 671, AFD, AEJ e integridade SHA-256',
  },
  '/admin/convites': {
    title: 'Convites & Acessos',
    subtitle: 'Provisionamento de administradores e governança IAM',
  },
  '/admin/migracao': {
    title: 'Migração Solides',
    subtitle: 'Importação e validação de base legada de ponto',
  },
};

export const Header: React.FC<HeaderProps> = ({ onToggleSidebar }) => {
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuthStore();
  const { queue, isSyncing, syncQueue } = useOfflineQueueStore();
  const [searchQuery, setSearchQuery] = useState('');

  const currentPath = location.pathname;
  const pageMeta = PAGE_TITLES[currentPath] || {
    title: 'Visão Geral',
    subtitle: 'Gestão Inteligente de Jornada',
  };

  const displayName = user?.colaborador_nome || user?.email || 'Usuário';
  const queueLength = queue.length;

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
    <header className="sticky top-0 z-30 w-full bg-white/90 dark:bg-slate-950/90 backdrop-blur-md border-b border-slate-200/80 dark:border-slate-800/80 px-4 sm:px-8 py-3.5">
      <div className="flex items-center justify-between gap-4">
        {/* Lado Esquerdo: Mobile Hamburger + Título da Página (Estilo BankDash) */}
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={onToggleSidebar}
            className="p-2 rounded-xl text-slate-500 hover:text-slate-800 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800/70 lg:hidden"
            aria-label="Abrir menu"
          >
            <Menu className="w-6 h-6" />
          </button>

          <div>
            <h1 className="font-display font-extrabold text-base sm:text-xl lg:text-2xl tracking-tight text-slate-900 dark:text-white truncate max-w-[180px] sm:max-w-none">
              {pageMeta.title}
            </h1>
            <p className="hidden sm:block text-xs text-slate-500 dark:text-slate-400 font-medium">
              {pageMeta.subtitle}
            </p>
          </div>
        </div>

        {/* Lado Direito: Barra de Busca + Ações Rápidas + Perfil */}
        <div className="flex items-center gap-2 sm:gap-3">
          {/* Barra de Busca Estilo BankDash (pill arredondado) */}
          <div className="relative hidden md:block w-48 lg:w-64">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input
              type="text"
              placeholder="Buscar no Kairós..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-9 pr-4 py-2 rounded-full text-xs bg-[#F5F7FA] dark:bg-slate-900 text-slate-800 dark:text-slate-200 placeholder-slate-400 border border-transparent focus:border-[#FF4800]/50 focus:bg-white dark:focus:bg-slate-900 focus:outline-hidden transition-all duration-200"
            />
          </div>

          {/* Botão de Sincronização / Status Offline */}
          {queueLength > 0 ? (
            <button
              type="button"
              onClick={() => syncQueue().catch(() => {})}
              disabled={isSyncing}
              title={`${queueLength} registro(s) offline pendentes. Clique para sincronizar.`}
              className="flex items-center gap-1.5 px-3 py-2 rounded-full text-xs font-semibold bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20 hover:bg-amber-500/20 transition cursor-pointer"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${isSyncing ? 'animate-spin' : ''}`} />
              <span className="hidden sm:inline font-mono">{queueLength} pendente(s)</span>
            </button>
          ) : (
            <div
              title="Dispositivo conectado e sincronizado"
              className="hidden sm:flex items-center justify-center w-10 h-10 rounded-full bg-[#F5F7FA] dark:bg-slate-900 text-emerald-500 border border-slate-200/50 dark:border-slate-800/60"
            >
              <Wifi className="w-4 h-4" />
            </div>
          )}

          {/* Botão Circular de Notificações / Alertas */}
          <button
            type="button"
            title="Notificações e Avisos"
            className="relative w-10 h-10 rounded-full bg-[#F5F7FA] dark:bg-slate-900 flex items-center justify-center text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white border border-slate-200/50 dark:border-slate-800/60 transition cursor-pointer"
          >
            <Bell className="w-4 h-4" />
            <span className="absolute top-2.5 right-2.5 w-2 h-2 rounded-full bg-[#FF4800]" />
          </button>

          {/* Toggle de Tema Claro/Escuro */}
          <div className="w-10 h-10 rounded-full bg-[#F5F7FA] dark:bg-slate-900 flex items-center justify-center border border-slate-200/50 dark:border-slate-800/60">
            <ThemeToggle />
          </div>

          {/* Card do Usuário / Avatar */}
          {user && (
            <div className="flex items-center gap-2 pl-1 pr-2 py-1 rounded-full bg-[#F5F7FA] dark:bg-slate-900 border border-slate-200/60 dark:border-slate-800/80">
              <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-[#141CC9] to-[#5646CE] text-white flex items-center justify-center text-xs font-bold font-display shadow-xs">
                {initialsOf(displayName)}
              </div>
              <div className="hidden xl:block text-left pr-2 leading-tight">
                <div className="text-xs font-bold text-slate-900 dark:text-slate-100 max-w-[130px] truncate">
                  {displayName}
                </div>
                <div className="text-[10px] font-mono uppercase text-slate-500 tracking-wider">
                  {ROLE_LABEL[user.role]}
                </div>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                title="Sair da plataforma"
                aria-label="Sair da plataforma"
                className="p-1.5 rounded-full text-slate-400 hover:text-[#E95095] hover:bg-slate-200/60 dark:hover:bg-slate-800 transition cursor-pointer"
              >
                <LogOut className="w-3.5 h-3.5" />
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};
