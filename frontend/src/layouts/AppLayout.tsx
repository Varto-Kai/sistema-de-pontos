import React, { useState } from 'react';
import { Outlet } from 'react-router-dom';
import { Header } from './Header';
import { Sidebar } from './Sidebar';
import { LgpdConsentModal } from '@/features/auth/components/LgpdConsentModal';
import { ExecutiveCommandBar } from '@/components/demo/ExecutiveCommandBar';

export const AppLayout: React.FC = () => {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    <div className="min-h-screen bg-[#F5F7FA] dark:bg-[#0A101D] bg-mesh-kairos transition-colors duration-200 flex flex-col">
      {/* Gaveta Mobile Off-Canvas */}
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      {/* Top Dynamic Action Bar (Navegação Superior Integrada) */}
      <Header onToggleSidebar={() => setSidebarOpen(true)} />

      {/* Conteúdo Principal com Largura Máxima Confortável */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-8">
        <Outlet />
      </main>

      <footer className="border-t border-slate-200/80 dark:border-[#1E2D44] bg-white/50 dark:bg-[#0D1524]/50 backdrop-blur-xs py-4 text-xs text-slate-500">
        <div className="max-w-7xl mx-auto px-4 sm:px-8 flex flex-col sm:flex-row items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className="font-display italic font-semibold text-slate-800 dark:text-slate-200">Kairós</span>
            <span>•</span>
            <span className="font-sans">Swiss Horology & Chrono-Ledger • Portaria MTP nº 671/2021</span>
          </div>
          <div className="flex items-center gap-3 text-[11px] font-mono text-slate-400">
            <span>© {new Date().getFullYear()} Kairós</span>
          </div>
        </div>
      </footer>

      <LgpdConsentModal />
      <ExecutiveCommandBar />
    </div>
  );
};
