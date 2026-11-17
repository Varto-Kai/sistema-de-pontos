import * as React from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { AppSidebar } from './AppSidebar';
import {
  SidebarInset,
  SidebarProvider,
  SidebarTrigger,
} from '@/components/ui/sidebar';
import { Separator } from '@/components/ui/separator';
import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from '@/components/ui/breadcrumb';
import { ThemeToggle } from '@/components/ui/ThemeToggle';
import { useLiveClock } from '@/core/hooks/useLiveClock';
import { useOfflineQueueStore } from '@/core/store/offline-queue-store';
import { LgpdConsentModal } from '@/features/auth/components/LgpdConsentModal';
import { RefreshCw } from 'lucide-react';

const PAGE_TITLES: Record<string, string> = {
  '/dashboard': 'Dashboard de Telemetria',
  '/': 'Registro de Ponto',
  '/espelho': 'Espelho de Ponto',
  '/escalas': 'Gestão de Escalas & Plantões',
  '/colaboradores': 'Gestão de Colaboradores',
  '/pendencias': 'Central de Pendências',
  '/assinaturas': 'Assinatura Eletrônica de Folha',
  '/ferias': 'Gestão de Férias CLT',
  '/relatorios': 'Relatórios Gerenciais (DP)',
  '/gestao/documentos': 'Prontuário Digital (GED)',
  '/meus-documentos': 'Meus Documentos',
  '/admissoes': 'Admissão Digital',
  '/ptrp': 'Painel Gestor (PTRP)',
  '/admin': 'Auditoria Fiscal (REP-P)',
  '/admin/convites': 'Gestão de Convites & Acessos',
};

export const AppLayout: React.FC = () => {
  const location = useLocation();
  const { formattedTime: liveClock } = useLiveClock();
  const { queue, isSyncing, syncQueue } = useOfflineQueueStore();

  const currentTitle = PAGE_TITLES[location.pathname] || 'Visão Geral';

  return (
    <SidebarProvider>
      <AppSidebar />
      <SidebarInset>
        {/* Header Superior Oficial */}
        <header className="flex h-16 shrink-0 items-center justify-between gap-2 border-b bg-background/95 px-4 backdrop-blur-xs transition-[width,height] ease-linear">
          <div className="flex items-center gap-2">
            <SidebarTrigger className="-ml-1" />
            <Separator orientation="vertical" className="mr-2 h-4" />
            <Breadcrumb>
              <BreadcrumbList>
                <BreadcrumbItem className="hidden md:block">
                  <BreadcrumbLink href="#">Kairós</BreadcrumbLink>
                </BreadcrumbItem>
                <BreadcrumbSeparator className="hidden md:block" />
                <BreadcrumbItem>
                  <BreadcrumbPage className="font-medium text-foreground">
                    {currentTitle}
                  </BreadcrumbPage>
                </BreadcrumbItem>
              </BreadcrumbList>
            </Breadcrumb>
          </div>

          <div className="flex items-center gap-3">
            {/* Indicador de Fila Offline */}
            {queue.length > 0 && (
              <button
                onClick={() => syncQueue()}
                disabled={isSyncing}
                className="flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-mono font-medium bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/30 hover:bg-amber-500/20 cursor-pointer"
                title="Clique para sincronizar fila offline"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${isSyncing ? 'animate-spin' : ''}`} />
                <span>{queue.length} pendente(s)</span>
              </button>
            )}

            {/* Relógio Atômico / Telemetria */}
            <div className="hidden sm:flex items-center gap-1.5 px-3 py-1 rounded-md bg-muted text-muted-foreground font-mono text-xs border">
              <span className="w-1.5 h-1.5 rounded-full bg-primary animate-pulse" />
              <span>{liveClock}</span>
            </div>

            {/* Theme Toggle */}
            <ThemeToggle />
          </div>
        </header>

        {/* Área de Conteúdo */}
        <main className="flex-1 p-4 md:p-6 lg:p-8 overflow-y-auto">
          <Outlet />
        </main>
      </SidebarInset>

      <LgpdConsentModal />
    </SidebarProvider>
  );
};
