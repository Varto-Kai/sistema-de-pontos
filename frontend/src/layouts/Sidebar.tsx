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
        <div className="h-20 flex items-center justify-between px-6 border-b border-slate-100 dark:border-slate-800/60">
          <Link
            to={homeFor(role)}
            onClick={onClose}
            className="flex items-center gap-3 group"
          >
            <div className="w-10 h-10 rounded-2xl bg-gradient-to-tr from-[#FF4800] via-[#FF671C] to-[#E95095] flex items-center justify-center text-white font-black text-xl shadow-lg shadow-orange-500/25 group-hover:scale-105 transition-transform">
              K
            </div>
            <div>
              <div className="flex items-center gap-1.5">
                <span className="font-display font-extrabold text-2xl tracking-tight text-slate-900 dark:text-white">
                  Kairós
                </span>
                <span className="w-1.5 h-1.5 rounded-full bg-[#FF4800]" />
              </div>
              <p className="text-[10px] text-slate-500 dark:text-slate-400 font-mono tracking-wider -mt-0.5 uppercase">
                Portaria 671 • REP-P
              </p>
            </div>
          </Link>

          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 lg:hidden"
            aria-label="Fechar menu"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Navigation Items estilo BankDash (linha de seleção na borda esquerda) */}
        <div className="flex-1 py-6 px-3 space-y-1.5 overflow-y-auto">
          <div className="px-3 pb-2 text-[11px] font-mono uppercase tracking-wider text-slate-500 font-semibold">
            Navegação Principal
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
                    ? 'bg-slate-100/90 dark:bg-slate-900 text-[#FF4800] dark:text-[#FF671C] shadow-xs'
                    : 'text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-50 dark:hover:bg-slate-900/50'
                }`}
              >
                {/* Indicador de linha ativa vertical estilo BankDash */}
                {isActive && (
                  <span className="absolute left-0 top-2 bottom-2 w-1.5 bg-gradient-to-b from-[#FF4800] to-[#FF671C] rounded-r-full" />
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

        {/* Card de Compliance Fiscal & Telemetria no rodapé da Sidebar */}
        <div className="p-4 m-3 rounded-2xl bg-gradient-to-br from-slate-50 to-blue-50/50 dark:from-slate-900/80 dark:to-slate-900/40 border border-slate-200/80 dark:border-slate-800/80 space-y-2.5">
          <div className="flex items-center gap-2 text-slate-800 dark:text-slate-200">
            <div className="w-7 h-7 rounded-lg bg-emerald-500/10 text-[#46C655] flex items-center justify-center">
              <ShieldCheck className="w-4 h-4" />
            </div>
            <div>
              <div className="text-xs font-bold font-display leading-tight">
                Ledger Imutável
              </div>
              <div className="text-[10px] font-mono text-slate-500">
                SHA-256 • Portaria 671
              </div>
            </div>
          </div>

          <p className="text-[11px] text-slate-500 dark:text-slate-400 leading-snug">
            Coleta livre e irrestrita com assinatura digital e encadeamento criptográfico.
          </p>

          <div className="flex items-center justify-between pt-1 border-t border-slate-200/60 dark:border-slate-800 text-[10px] text-slate-500 font-mono">
            <span className="flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
              REP-P Online
            </span>
            <span className="text-slate-500">v1.0.0</span>
          </div>
        </div>
      </aside>
    </>
  );
};
