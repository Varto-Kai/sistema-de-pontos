import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  Clock,
  LayoutDashboard,
  FileText,
  ShieldCheck,
  Users,
  UploadCloud,
  X,
} from 'lucide-react';
import { useAuthStore } from '@/core/auth/auth-store';
import { canAccess, homeFor } from '@/core/auth/rbac';
import { useOfflineQueueStore } from '@/core/store/offline-queue-store';

interface SidebarProps {
  isOpen: boolean;
  onClose: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ isOpen, onClose }) => {
  const location = useLocation();
  const { user } = useAuthStore();
  const role = user?.role;
  const offlineCount = useOfflineQueueStore((s) => s.queue.length);

  const navItems = [
    {
      label: 'Bater Ponto',
      path: '/',
      icon: Clock,
      badge: offlineCount > 0 ? `${offlineCount} offline` : undefined,
      badgeColor: 'bg-amber-500 text-white',
    },
    {
      label: role === 'colaborador' ? 'Minha Folha de Ponto' : 'Espelho de Ponto',
      path: '/espelho',
      icon: FileText,
    },
    {
      label: 'Painel Gestor (PTRP)',
      path: '/ptrp',
      icon: LayoutDashboard,
    },
    {
      label: 'Auditoria & Fiscal',
      path: '/admin',
      icon: ShieldCheck,
    },
    {
      label: 'Convites & Acessos',
      path: '/admin/convites',
      icon: Users,
    },
    {
      label: 'Migração Solides',
      path: '/admin/migracao',
      icon: UploadCloud,
    },
  ].filter((item) => canAccess(role, item.path));

  return (
    <>
      {/* Backdrop para mobile */}
      {isOpen && (
        <div
          className="fixed inset-0 z-40 bg-slate-900/50 backdrop-blur-xs lg:hidden transition-opacity"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      {/* Sidebar container estilo BankDash */}
      <aside
        className={`fixed top-0 bottom-0 left-0 z-50 w-64 bg-white dark:bg-slate-950 border-r border-slate-200/80 dark:border-slate-800/80 flex flex-col transition-transform duration-300 ease-in-out lg:translate-x-0 ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        {/* Brand Header */}
        <div className="h-20 flex items-center justify-between px-6 border-b border-slate-100 dark:border-slate-850">
          <Link
            to={homeFor(role)}
            onClick={onClose}
            className="flex items-center gap-3.5 group"
          >
            <div className="w-10 h-10 rounded-2xl bg-gradient-to-br from-[#FF4800] via-[#FF671C] to-[#141CC9] p-0.5 shadow-md shadow-orange-500/20 group-hover:scale-105 transition-all">
              <div className="w-full h-full bg-slate-900 rounded-[14px] flex items-center justify-center text-white font-display font-black text-xl">
                K
              </div>
            </div>
            <div>
              <div className="flex items-center gap-1.5">
                <span className="font-display font-extrabold text-2xl tracking-tight text-slate-900 dark:text-white">
                  Kairós
                </span>
                <span className="w-2 h-2 rounded-full bg-[#FF4800] shadow-xs shadow-orange-500/50" />
              </div>
              <p className="text-[10px] font-mono tracking-wider text-slate-400 uppercase">
                GBSN Ecosystem
              </p>
            </div>
          </Link>

          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 lg:hidden cursor-pointer"
            aria-label="Fechar menu"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Navigation Items estilo BankDash (linha de seleção na borda esquerda) */}
        <div className="flex-1 py-6 px-3 space-y-1.5 overflow-y-auto">
          <div className="px-3 pb-2 text-[11px] font-mono uppercase tracking-wider text-slate-400 font-semibold flex items-center justify-between">
            <span>Navegação Principal</span>
            <span className="w-1.5 h-1.5 rounded-full bg-[#141CC9] opacity-70" />
          </div>

          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = location.pathname === item.path;

            return (
              <Link
                key={item.path}
                to={item.path}
                onClick={onClose}
                className={`relative flex items-center gap-3.5 px-4 py-3 rounded-xl text-sm font-semibold transition-all duration-200 group ${
                  isActive
                    ? 'bg-orange-50/80 dark:bg-orange-950/25 text-[#FF4800] dark:text-[#FF671C] shadow-xs'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-50 dark:hover:bg-slate-900/60'
                }`}
              >
                {/* Indicador de linha ativa vertical com gradiente GBSN */}
                {isActive && (
                  <span className="absolute left-0 top-2 bottom-2 w-1.5 bg-gradient-to-b from-[#FF4800] to-[#141CC9] rounded-r-full shadow-xs shadow-orange-500/40" />
                )}

                <Icon
                  className={`w-5 h-5 transition-transform duration-200 group-hover:scale-110 ${
                    isActive
                      ? 'text-[#FF4800] dark:text-[#FF671C]'
                      : 'text-slate-400 dark:text-slate-500 group-hover:text-slate-700 dark:group-hover:text-slate-300'
                  }`}
                />

                <span className="flex-1 truncate">{item.label}</span>

                {item.badge && (
                  <span
                    className={`text-[10px] font-mono px-2 py-0.5 rounded-full font-bold uppercase tracking-wider ${item.badgeColor}`}
                  >
                    {item.badge}
                  </span>
                )}
              </Link>
            );
          })}
        </div>
      </aside>
    </>
  );
};
