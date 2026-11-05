import React from 'react';
import { ShieldCheck, Clock, FileText, CheckCircle2, User } from 'lucide-react';
import { Link, useLocation } from 'react-router-dom';
import { ThemeToggle } from '@/components/ui/ThemeToggle';
import { Badge } from '@/components/ui/Badge';

export const Header: React.FC = () => {
  const location = useLocation();

  const navItems = [
    { label: 'Registrador REP-P', path: '/', icon: Clock },
    { label: 'Painel Gestor (PTRP)', path: '/ptrp', icon: CheckCircle2 },
    { label: 'Espelho de Ponto', path: '/espelho', icon: FileText },
    { label: 'Auditoria Fiscal', path: '/admin', icon: ShieldCheck },
  ];

  return (
    <header className="sticky top-0 z-40 w-full backdrop-blur-md bg-white/80 dark:bg-slate-950/80 border-b border-slate-200/80 dark:border-slate-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        <div className="flex items-center gap-6">
          <Link to="/" className="flex items-center gap-2 group">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-[#FF4800] to-[#FF671C] flex items-center justify-center text-white font-black text-lg shadow-md shadow-orange-500/20 group-hover:scale-105 transition-transform">
              K
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-display font-extrabold text-xl tracking-tight text-slate-900 dark:text-white">
                  Kairós
                </span>
                <Badge variant="orange">MTP 671</Badge>
              </div>
              <p className="text-[10px] text-slate-500 font-mono tracking-wider -mt-1 uppercase">
                REP-P Ledger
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
          <div className="hidden sm:flex items-center gap-2 px-3 py-1 rounded-xl bg-slate-100 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700/60 text-xs text-slate-600 dark:text-slate-300">
            <User className="w-3.5 h-3.5 text-[#141CC9] dark:text-blue-400" />
            <span className="font-semibold">Colaborador Ativo:</span>
            <span className="font-mono text-[11px]">Liandra (CLT)</span>
          </div>

          <ThemeToggle />
        </div>
      </div>
    </header>
  );
};