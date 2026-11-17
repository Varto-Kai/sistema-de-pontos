import * as React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  Clock,
  LayoutDashboard,
  FileText,
  ShieldCheck,
  Users,
  UserCheck,
  Inbox,
  Calendar,
  FileSignature,
  Palmtree,
  FolderLock,
  FileCheck2,
  FileSpreadsheet,
  UserPlus,
  LogOut,
  ChevronsUpDown,
  ChevronDown,
  User,
  ShieldAlert,
  SlidersHorizontal,
  KeyRound,
  Tablet,
  type LucideIcon,
} from 'lucide-react';
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuBadge,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarMenuSub,
  SidebarMenuSubButton,
  SidebarMenuSubItem,
  SidebarRail,
  useSidebar,
} from '@/components/ui/sidebar';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { useAuthStore, type UserRole } from '@/core/auth/auth-store';
import { useOfflineQueueStore } from '@/core/store/offline-queue-store';
import { homeFor, ROLE_LABEL, canAccess } from '@/core/auth/rbac';
import { ThemeToggle } from '@/components/ui/ThemeToggle';
import { cn } from '@/lib/utils';

export interface NavItemConfig {
  title: string | ((role: UserRole | undefined) => string);
  url: string;
  icon: LucideIcon;
  roles: UserRole[];
  badge?: (queueLength: number) => string | undefined;
}

export interface NavGroupConfig {
  id: string;
  title: string;
  icon?: LucideIcon;
  collapsible: boolean;
  defaultOpen?: boolean;
  items: NavItemConfig[];
}

/**
 * Configuração canônica de navegação hierárquica do Kairós.
 * Suporta controle granular de acesso por perfil (RBAC: colaborador, gestor, admin)
 * e agrupamento semântico por contexto de uso.
 */
export const NAVIGATION_CONFIG: NavGroupConfig[] = [
  {
    id: 'visao_geral',
    title: 'Visão Geral',
    collapsible: false,
    items: [
      {
        title: 'Dashboard',
        url: '/dashboard',
        icon: LayoutDashboard,
        roles: ['colaborador', 'gestor', 'admin'],
      },
      {
        title: 'Central de Pendências',
        url: '/pendencias',
        icon: Inbox,
        roles: ['gestor', 'admin'],
      },
    ],
  },
  {
    id: 'meu_espaco',
    title: 'Meu Espaço',
    icon: User,
    collapsible: true,
    defaultOpen: true,
    items: [
      {
        title: 'Bater Ponto',
        url: '/',
        icon: Clock,
        roles: ['colaborador', 'gestor', 'admin'],
        badge: (queueLength) => (queueLength > 0 ? `${queueLength} off` : undefined),
      },
      {
        title: (role) => (role === 'colaborador' ? 'Meu Espelho' : 'Espelho de Ponto'),
        url: '/espelho',
        icon: FileText,
        roles: ['colaborador', 'gestor', 'admin'],
      },
      {
        title: 'Assinatura de Folha',
        url: '/assinaturas',
        icon: FileSignature,
        roles: ['gestor', 'admin'],
      },
      {
        title: 'Meus Documentos',
        url: '/meus-documentos',
        icon: FileCheck2,
        roles: ['colaborador', 'gestor', 'admin'],
      },
    ],
  },
  {
    id: 'gestao_pessoas',
    title: 'Gestão & Pessoas',
    icon: Users,
    collapsible: true,
    defaultOpen: false,
    items: [
      {
        title: 'Colaboradores',
        url: '/colaboradores',
        icon: UserCheck,
        roles: ['gestor', 'admin'],
      },
      {
        title: 'Escalas & Plantões',
        url: '/escalas',
        icon: Calendar,
        roles: ['gestor', 'admin'],
      },
      {
        title: 'Gestão de Férias',
        url: '/ferias',
        icon: Palmtree,
        roles: ['gestor', 'admin'],
      },
      {
        title: 'Admissão Digital',
        url: '/admissoes',
        icon: UserPlus,
        roles: ['admin'],
      },
      {
        title: 'Prontuário GED',
        url: '/gestao/documentos',
        icon: FolderLock,
        roles: ['gestor', 'admin'],
      },
      {
        title: 'Relatórios Gerenciais',
        url: '/relatorios',
        icon: FileSpreadsheet,
        roles: ['gestor', 'admin'],
      },
    ],
  },
  {
    id: 'administracao_controle',
    title: 'Administração & Controle',
    icon: ShieldAlert,
    collapsible: true,
    defaultOpen: false,
    items: [
      {
        title: 'Painel Gestor (PTRP)',
        url: '/ptrp',
        icon: SlidersHorizontal,
        roles: ['gestor', 'admin'],
      },
      {
        title: 'Auditoria & Fiscal',
        url: '/admin',
        icon: ShieldCheck,
        roles: ['admin'],
      },
      {
        title: 'Convites & Acessos',
        url: '/admin/convites',
        icon: KeyRound,
        roles: ['admin'],
      },
      {
        title: 'Frota de Totens',
        url: '/admin/totens',
        icon: Tablet,
        roles: ['gestor', 'admin'],
      },
    ],
  },
];

function initialsOf(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return '?';
  const first = parts[0][0] ?? '';
  const last = parts.length > 1 ? parts[parts.length - 1][0] : '';
  return (first + last).toUpperCase();
}

export function AppSidebar({ ...props }: React.ComponentProps<typeof Sidebar>) {
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuthStore();
  const { queue } = useOfflineQueueStore();
  const { state: sidebarState, isMobile } = useSidebar();

  const role = user?.role;
  const displayName = user?.colaborador_nome || user?.email || 'Usuário';
  const initials = initialsOf(displayName);
  const queueLength = queue.length;
  const isCollapsed = sidebarState === 'collapsed' && !isMobile;

  // Estado dos grupos expansíveis (multi-collapsible independente)
  const [openGroups, setOpenGroups] = React.useState<Record<string, boolean>>(() => {
    const initial: Record<string, boolean> = {
      meu_espaco: true,
      gestao_pessoas: false,
      administracao_controle: false,
    };
    return initial;
  });

  const toggleGroup = React.useCallback((groupId: string) => {
    setOpenGroups((prev) => ({
      ...prev,
      [groupId]: !prev[groupId],
    }));
  }, []);

  // Filtragem condicional e estrita por papel (RBAC):
  // Se o usuário não tem permissão em nenhum item de um grupo, o grupo é completamente ocultado.
  const filteredGroups = React.useMemo(() => {
    if (!role) return [];
    return NAVIGATION_CONFIG.map((group) => {
      const allowedItems = group.items.filter(
        (item) => item.roles.includes(role) && canAccess(role, item.url)
      );
      return {
        ...group,
        items: allowedItems,
      };
    }).filter((group) => group.items.length > 0);
  }, [role]);

  // Auto-expansão inteligente da categoria que contém a rota ativa
  React.useEffect(() => {
    for (const group of filteredGroups) {
      if (group.collapsible) {
        const containsActive = group.items.some((item) => item.url === location.pathname);
        if (containsActive) {
          setOpenGroups((prev) => (prev[group.id] ? prev : { ...prev, [group.id]: true }));
        }
      }
    }
  }, [location.pathname, filteredGroups]);

  const handleLogout = async () => {
    if (queueLength > 0) {
      const confirmed = window.confirm(
        `Você possui ${queueLength} marcação(ões) offline pendentes. Deseja sair agora?`
      );
      if (!confirmed) return;
    }
    await logout();
    navigate('/login', { replace: true });
  };

  return (
    <Sidebar collapsible="icon" {...props}>
      {/* Cabeçalho da Marca Kairós */}
      <SidebarHeader>
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton size="lg" asChild>
              <Link to={homeFor(role)}>
                <div className="flex aspect-square size-8 items-center justify-center rounded-lg bg-primary text-primary-foreground font-bold shadow-xs">
                  K
                </div>
                <div className="grid flex-1 text-left text-sm leading-tight">
                  <span className="truncate font-semibold tracking-tight text-foreground">
                    Kairós
                  </span>
                  <span className="truncate text-xs text-muted-foreground font-mono">
                    REP-P & Telemetria
                  </span>
                </div>
              </Link>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>

      {/* Conteúdo de Navegação Categorizado */}
      <SidebarContent className="px-1 py-2 gap-3">
        {filteredGroups.map((group) => {
          // GRUPO FIXO (Visão Geral - não colapsável)
          if (!group.collapsible) {
            return (
              <SidebarGroup key={group.id} className="p-0">
                <SidebarGroupLabel className="px-3 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground/70">
                  {group.title}
                </SidebarGroupLabel>
                <SidebarGroupContent>
                  <SidebarMenu className="gap-0.5">
                    {group.items.map((item) => {
                      const title =
                        typeof item.title === 'function' ? item.title(role) : item.title;
                      const isActive = location.pathname === item.url;
                      const badge = item.badge?.(queueLength);
                      const Icon = item.icon;

                      return (
                        <SidebarMenuItem key={item.url}>
                          <SidebarMenuButton
                            asChild
                            isActive={isActive}
                            tooltip={title}
                            className={cn(
                              'relative flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium transition-all duration-150',
                              isActive
                                ? 'bg-primary/10 text-primary font-semibold dark:bg-primary/15 dark:text-sky-400'
                                : 'text-sidebar-foreground/80 hover:bg-sidebar-accent/70 hover:text-sidebar-accent-foreground'
                            )}
                          >
                            <Link to={item.url}>
                              {isActive && (
                                <span className="absolute left-0 top-1/2 -translate-y-1/2 w-[3px] h-4 rounded-r-full bg-primary" />
                              )}
                              <Icon
                                className={cn(
                                  'size-4 shrink-0',
                                  isActive
                                    ? 'text-primary dark:text-sky-400'
                                    : 'text-muted-foreground'
                                )}
                              />
                              <span className="truncate">{title}</span>
                            </Link>
                          </SidebarMenuButton>
                          {badge && (
                            <SidebarMenuBadge className="bg-amber-500 text-white font-mono text-[10px]">
                              {badge}
                            </SidebarMenuBadge>
                          )}
                        </SidebarMenuItem>
                      );
                    })}
                  </SidebarMenu>
                </SidebarGroupContent>
              </SidebarGroup>
            );
          }

          // MODO MINI-SIDEBAR (Colapsado Desktop): Exibe ícone mestre da categoria com Flyout Dropdown
          if (isCollapsed) {
            const GroupIcon = group.icon || LayoutDashboard;
            const hasActiveSubitem = group.items.some((item) => item.url === location.pathname);

            return (
              <SidebarGroup key={group.id} className="p-0 flex items-center justify-center">
                <DropdownMenu>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <DropdownMenuTrigger asChild>
                        <SidebarMenuButton
                          size="default"
                          isActive={hasActiveSubitem}
                          className={cn(
                            'flex size-8 items-center justify-center rounded-lg p-0 transition-colors',
                            hasActiveSubitem
                              ? 'bg-primary/10 text-primary font-semibold dark:bg-primary/15 dark:text-sky-400'
                              : 'text-sidebar-foreground/70 hover:bg-sidebar-accent hover:text-sidebar-accent-foreground'
                          )}
                        >
                          <GroupIcon className="size-4 shrink-0" />
                          <span className="sr-only">{group.title}</span>
                        </SidebarMenuButton>
                      </DropdownMenuTrigger>
                    </TooltipTrigger>
                    <TooltipContent side="right" align="center">
                      {group.title}
                    </TooltipContent>
                  </Tooltip>

                  <DropdownMenuContent
                    side="right"
                    align="start"
                    sideOffset={12}
                    className="w-56 p-1.5 rounded-xl border border-sidebar-border bg-popover/95 backdrop-blur-md shadow-lg"
                  >
                    <DropdownMenuLabel className="px-2 py-1.5 text-xs font-semibold text-muted-foreground uppercase tracking-wider">
                      {group.title}
                    </DropdownMenuLabel>
                    <DropdownMenuSeparator className="my-1" />
                    {group.items.map((item) => {
                      const title =
                        typeof item.title === 'function' ? item.title(role) : item.title;
                      const isActive = location.pathname === item.url;
                      const Icon = item.icon;
                      const badge = item.badge?.(queueLength);

                      return (
                        <DropdownMenuItem key={item.url} asChild className="p-0">
                          <Link
                            to={item.url}
                            className={cn(
                              'flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg text-xs font-medium w-full transition-colors cursor-pointer',
                              isActive
                                ? 'bg-primary/10 text-primary font-semibold dark:bg-primary/15 dark:text-sky-400'
                                : 'text-sidebar-foreground/80 hover:bg-sidebar-accent hover:text-sidebar-accent-foreground'
                            )}
                          >
                            <Icon
                              className={cn(
                                'size-4 shrink-0',
                                isActive
                                  ? 'text-primary dark:text-sky-400'
                                  : 'text-muted-foreground'
                              )}
                            />
                            <span className="truncate flex-1">{title}</span>
                            {badge && (
                              <span className="px-1.5 py-0.5 rounded text-[10px] font-mono font-medium bg-amber-500/15 text-amber-600 dark:text-amber-400 border border-amber-500/30">
                                {badge}
                              </span>
                            )}
                          </Link>
                        </DropdownMenuItem>
                      );
                    })}
                  </DropdownMenuContent>
                </DropdownMenu>
              </SidebarGroup>
            );
          }

          // GRUPOS EXPANSÍVEIS (Accordions completos no modo expandido/mobile)
          const isOpen = !!openGroups[group.id];
          const GroupIcon = group.icon;

          return (
            <SidebarGroup key={group.id} className="p-0">
              <button
                type="button"
                onClick={() => toggleGroup(group.id)}
                className="flex w-full items-center justify-between px-3 py-1.5 rounded-lg text-[11px] font-semibold uppercase tracking-wider text-muted-foreground/80 hover:text-foreground hover:bg-sidebar-accent/50 transition-colors cursor-pointer group/cat outline-none focus-visible:ring-2 focus-visible:ring-sidebar-ring"
                aria-expanded={isOpen}
                aria-controls={`group-content-${group.id}`}
              >
                <div className="flex items-center gap-2">
                  {GroupIcon && (
                    <GroupIcon className="size-3.5 text-muted-foreground/70 group-hover/cat:text-foreground transition-colors" />
                  )}
                  <span>{group.title}</span>
                </div>
                <ChevronDown
                  className={cn(
                    'size-3.5 text-muted-foreground/60 transition-transform duration-200',
                    isOpen ? 'rotate-180' : 'rotate-0'
                  )}
                />
              </button>

              <div
                id={`group-content-${group.id}`}
                className={cn(
                  'grid transition-all duration-200 ease-in-out',
                  isOpen
                    ? 'grid-rows-[1fr] opacity-100 mt-0.5'
                    : 'grid-rows-[0fr] opacity-0 pointer-events-none'
                )}
              >
                <div className="overflow-hidden">
                  <SidebarMenuSub className="my-0.5 ml-3 border-l border-sidebar-border/60 pl-2 space-y-0.5">
                    {group.items.map((item) => {
                      const title =
                        typeof item.title === 'function' ? item.title(role) : item.title;
                      const isActive = location.pathname === item.url;
                      const badge = item.badge?.(queueLength);
                      const Icon = item.icon;

                      return (
                        <SidebarMenuSubItem key={item.url}>
                          <SidebarMenuSubButton
                            asChild
                            isActive={isActive}
                            className={cn(
                              'relative flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg text-xs font-medium transition-all duration-150',
                              isActive
                                ? 'bg-primary/10 text-primary font-semibold dark:bg-primary/15 dark:text-sky-400'
                                : 'text-sidebar-foreground/75 hover:bg-sidebar-accent/70 hover:text-sidebar-accent-foreground'
                            )}
                          >
                            <Link to={item.url} className="flex items-center w-full">
                              {isActive && (
                                <span className="absolute left-0 top-1/2 -translate-y-1/2 w-[3px] h-4 rounded-r-full bg-primary" />
                              )}
                              <Icon
                                className={cn(
                                  'size-4 shrink-0',
                                  isActive
                                    ? 'text-primary dark:text-sky-400'
                                    : 'text-muted-foreground'
                                )}
                              />
                              <span className="truncate flex-1">{title}</span>
                              {badge && (
                                <span className="ml-auto px-1.5 py-0.5 rounded text-[10px] font-mono font-medium bg-amber-500/15 text-amber-600 dark:text-amber-400 border border-amber-500/30">
                                  {badge}
                                </span>
                              )}
                            </Link>
                          </SidebarMenuSubButton>
                        </SidebarMenuSubItem>
                      );
                    })}
                  </SidebarMenuSub>
                </div>
              </div>
            </SidebarGroup>
          );
        })}
      </SidebarContent>

      {/* Rodapé com Usuário & Sessão */}
      <SidebarFooter>
        <SidebarMenu>
          <SidebarMenuItem>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <SidebarMenuButton
                  size="lg"
                  className="data-[state=open]:bg-sidebar-accent data-[state=open]:text-sidebar-accent-foreground"
                >
                  <Avatar className="h-8 w-8 rounded-lg">
                    <AvatarFallback className="rounded-lg bg-primary/10 text-primary font-semibold text-xs">
                      {initials}
                    </AvatarFallback>
                  </Avatar>
                  <div className="grid flex-1 text-left text-sm leading-tight">
                    <span className="truncate font-medium">{displayName}</span>
                    <span className="truncate text-xs text-muted-foreground">
                      {role ? ROLE_LABEL[role] : 'Usuário'}
                    </span>
                  </div>
                  <ChevronsUpDown className="ml-auto size-4" />
                </SidebarMenuButton>
              </DropdownMenuTrigger>
              <DropdownMenuContent
                className="w-(--radix-dropdown-menu-trigger-width) min-w-56 rounded-lg"
                side="bottom"
                align="end"
                sideOffset={4}
              >
                <DropdownMenuLabel className="p-0 font-normal">
                  <div className="flex items-center gap-2 px-1 py-1.5 text-left text-sm">
                    <Avatar className="h-8 w-8 rounded-lg">
                      <AvatarFallback className="rounded-lg bg-primary/10 text-primary font-semibold text-xs">
                        {initials}
                      </AvatarFallback>
                    </Avatar>
                    <div className="grid flex-1 text-left text-sm leading-tight">
                      <span className="truncate font-medium">{displayName}</span>
                      <span className="truncate text-xs text-muted-foreground">
                        {user?.email || ''}
                      </span>
                    </div>
                  </div>
                </DropdownMenuLabel>
                <DropdownMenuSeparator />
                <div className="px-2 py-1.5 flex items-center justify-between">
                  <span className="text-xs text-muted-foreground">Tema Visual</span>
                  <ThemeToggle />
                </div>
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  onClick={handleLogout}
                  className="cursor-pointer text-destructive focus:text-destructive"
                >
                  <LogOut className="mr-2 h-4 w-4" />
                  <span>Encerrar Sessão</span>
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarFooter>
      <SidebarRail />
    </Sidebar>
  );
}
