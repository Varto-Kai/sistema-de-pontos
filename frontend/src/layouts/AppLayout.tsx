import React from 'react';
import { Outlet } from 'react-router-dom';
import { Header } from './Header';
import { ShieldCheck, Cpu } from 'lucide-react';
import { useAuthStore } from '@/core/auth/auth-store';
import { LgpdConsentModal } from '@/features/auth/components/LgpdConsentModal';

export const AppLayout: React.FC = () => {
  const role = useAuthStore((s) => s.user?.role);
  const showTechnicalFooter = role !== 'colaborador';

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 dark:bg-slate-950 bg-mesh-kairos transition-colors duration-200">
      <Header />
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <Outlet />
      </main>
      <footer className="border-t border-slate-200/80 dark:border-slate-800 bg-white/40 dark:bg-slate-950/40 backdrop-blur-sm py-4 text-xs text-slate-500">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-[#46C655]" />
            <span>Conforme Portaria MTP nº 671/2021 &amp; LGPD</span>
            {showTechnicalFooter && (
              <>
                <span className="text-slate-400">•</span>
                <span className="font-mono text-[11px]">NSR Criptográfico SHA-256</span>
              </>
            )}
          </div>
          {showTechnicalFooter && (
            <div className="flex items-center gap-2">
              <Cpu className="w-3.5 h-3.5 text-[#141CC9] dark:text-blue-400" />
              <span>Kairós Engine v1.0.0 (Vite + React 19 + FastAPI)</span>
            </div>
          )}
        </div>
      </footer>
      <LgpdConsentModal />
    </div>
  );
};
