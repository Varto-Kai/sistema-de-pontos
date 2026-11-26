import * as React from 'react';
import { Outlet } from 'react-router-dom';
import { TopBar } from './TopBar';
import { LgpdConsentModal } from '@/features/auth/components/LgpdConsentModal';

/**
 * Shell do cockpit: Top Dynamic Action Bar (fixa) + faixa de status + conteúdo.
 * O antigo sidebar foi substituído — a navegação vive na barra superior
 * (mega menu no desktop, sheet no mobile).
 */
export const AppLayout: React.FC = () => {
  return (
    <div className="flex min-h-screen flex-col bg-[var(--p-bg)]">
      <a
        href="#conteudo-principal"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-3 focus:z-50 focus:rounded-full focus:bg-[var(--p-action)] focus:px-4 focus:py-2 focus:text-sm focus:font-medium focus:text-[var(--p-action-ink)]"
      >
        Ir para o conteúdo
      </a>

      <TopBar />

      <main
        id="conteudo-principal"
        tabIndex={-1}
        className="mx-auto w-full flex-1 px-4 py-6 focus:outline-none md:px-6 md:py-8 lg:px-8"
      >
        <Outlet />
      </main>

      <LgpdConsentModal />
    </div>
  );
};
