import React, { useState } from 'react';
import { Outlet } from 'react-router-dom';
import { Header } from './Header';
import { Sidebar } from './Sidebar';
import { LgpdConsentModal } from '@/features/auth/components/LgpdConsentModal';
import { ExecutiveCommandBar } from '@/components/demo/ExecutiveCommandBar';

export const AppLayout: React.FC = () => {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    <div className="min-h-screen bg-[#F5F7FA] dark:bg-[#0A101D] bg-mesh-kairos transition-colors duration-200">
      {/* Sidebar BankDash */}
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      {/* Conteúdo Principal com compensação da Sidebar no desktop */}
      <div className="lg:pl-64 flex flex-col min-h-screen">
        <Header onToggleSidebar={() => setSidebarOpen(true)} />

        <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-8 py-6 sm:py-8">
          <Outlet />
        </main>

        <footer className="border-t border-slate-200/80 dark:border-slate-800/80 bg-white/50 dark:bg-slate-950/50 backdrop-blur-xs py-4 text-xs text-slate-500">
          <div className="max-w-7xl mx-auto px-4 sm:px-8 flex flex-col sm:flex-row items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <span className="font-semibold text-slate-700 dark:text-slate-300">Kairós</span>
              <span>•</span>
              <span>Gestão de Jornada & Ponto Eletrônico</span>
            </div>
            <div className="flex items-center gap-3 text-[11px] text-slate-400">
              <span>© {new Date().getFullYear()} Kairós</span>
            </div>
          </div>
        </footer>
      </div>

      <LgpdConsentModal />
      <ExecutiveCommandBar />
    </div>
  );
};
