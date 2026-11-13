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
  UserPlus,
  LogOut,
  ChevronsUpDown,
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
  SidebarRail,
} from '@/components/ui/sidebar';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { useAuthStore } from '@/core/auth/auth-store';
import { useOfflineQueueStore } from '@/core/store/offline-queue-store';
import { homeFor, ROLE_LABEL, canAccess } from '@/core/auth/rbac';
import { ThemeToggle } from '@/components/ui/ThemeToggle';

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

  const role = user?.role;
  const displayName = user?.colaborador_nome || user?.email || 'Usuário';
  const initials = initialsOf(displayName);
  const queueLength = queue.length;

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

  const navItems = [
    {
      title: 'Dashboard',
      url: '/dashboard',
      icon: LayoutDashboard,
      roles: ['colaborador', 'gestor', 'admin'],
    },
    {
      title: 'Bater Ponto',
      url: '/',
      icon: Clock,
      roles: ['colaborador', 'gestor', 'admin'],
      badge: queueLength > 0 ? `${queueLength} off` : undefined,
    },
    {
      title: role === 'colaborador' ? 'Meu Espelho' : 'Espelho de Ponto',
      url: '/espelho',
      icon: FileText,
      roles: ['colaborador', 'gestor', 'admin'],
    },
    {
      title: 'Escalas & Plantões',
      url: '/escalas',
      icon: Calendar,
      roles: ['colaborador', 'gestor', 'admin'],
    },
    {
      title: 'Colaboradores',
      url: '/colaboradores',
      icon: UserCheck,
      roles: ['gestor', 'admin'],
    },
    {
      title: 'Central de Pendências',
      url: '/pendencias',
      icon: Inbox,
      roles: ['gestor', 'admin'],
    },
    {
      title: 'Assinatura de Folha',
      url: '/assinaturas',
      icon: FileSignature,
      roles: ['gestor', 'admin'],
    },
    {
      title: 'Gestão de Férias',
      url: '/ferias',
      icon: Palmtree,
      roles: ['gestor', 'admin'],
    },
    {
      title: 'Prontuário GED',
      url: '/gestao/documentos',
      icon: FolderLock,
      roles: ['gestor', 'admin'],
    },
    {
      title: 'Meus Documentos',
      url: '/meus-documentos',
      icon: FileCheck2,
      roles: ['colaborador', 'gestor', 'admin'],
    },
    {
      title: 'Admissão Digital',
      url: '/admissoes',
      icon: UserPlus,
      roles: ['admin'],
    },
    {
      title: 'Painel Gestor (PTRP)',
      url: '/ptrp',
      icon: Users,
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
      icon: Users,
      roles: ['admin'],
    },
  ].filter((item) => canAccess(role, item.url));

  return (
    <Sidebar collapsible="icon" {...props}>
      <SidebarHeader>
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton size="lg" asChild>
              <Link to={homeFor(role)}>
                <div className="flex aspect-square size-8 items-center justify-center rounded-lg bg-primary text-primary-foreground font-bold">
                  K
                </div>
                <div className="grid flex-1 text-left text-sm leading-tight">
                  <span className="truncate font-semibold tracking-tight">Kairós</span>
                  <span className="truncate text-xs text-muted-foreground">
                    REP-P & Telemetria
                  </span>
                </div>
              </Link>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>

      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupLabel>Plataforma</SidebarGroupLabel>
          <SidebarGroupContent>
            <SidebarMenu>
              {navItems.map((item) => {
                const isActive = location.pathname === item.url;
                return (
                  <SidebarMenuItem key={item.url}>
                    <SidebarMenuButton
                      asChild
                      isActive={isActive}
                      tooltip={item.title}
                    >
                      <Link to={item.url}>
                        <item.icon />
                        <span>{item.title}</span>
                      </Link>
                    </SidebarMenuButton>
                    {item.badge && (
                      <SidebarMenuBadge className="bg-amber-500 text-white font-mono text-[10px]">
                        {item.badge}
                      </SidebarMenuBadge>
                    )}
                  </SidebarMenuItem>
                );
              })}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>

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
                <DropdownMenuItem onClick={handleLogout} className="cursor-pointer text-destructive focus:text-destructive">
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
