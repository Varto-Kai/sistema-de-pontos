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
  ShieldAlert,
  SlidersHorizontal,
  KeyRound,
  Tablet,
  type LucideIcon,
} from 'lucide-react';
import type { UserRole } from '@/core/auth/auth-store';
import { canAccess } from '@/core/auth/rbac';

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
 * Configuração canônica de navegação do Kairós.
 * Fonte única para TopBar/MegaMenu, sheet mobile e command palette.
 * RBAC granular por perfil (colaborador, gestor, admin).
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
    icon: Users,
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
    icon: UserCheck,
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
    ],
  },
  {
    id: 'compliance',
    title: 'Compliance',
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

export const PAGE_TITLES: Record<string, string> = {
  '/dashboard': 'Dashboard de Telemetria',
  '/': 'Registro de Ponto',
  '/espelho': 'Espelho de Ponto',
  '/escalas': 'Gestão de Escalas & Plantões',
  '/colaboradores': 'Gestão de Colaboradores',
  '/pendencias': 'Central de Pendências',
  '/assinaturas': 'Assinatura Eletrônica de Folha',
  '/ferias': 'Gestão de Férias CLT',
  '/gestao/documentos': 'Prontuário Digital (GED)',
  '/meus-documentos': 'Meus Documentos',
  '/admissoes': 'Admissão Digital',
  '/ptrp': 'Painel Gestor (PTRP)',
  '/admin': 'Auditoria Fiscal (REP-P)',
  '/admin/convites': 'Gestão de Convites & Acessos',
  '/admin/totens': 'Frota de Totens',
};

/** Grupos visíveis para o papel, já sem grupos vazios. */
export function visibleGroups(role: UserRole | undefined): NavGroupConfig[] {
  if (!role) return [];
  return NAVIGATION_CONFIG.map((group) => ({
    ...group,
    items: group.items.filter((item) => item.roles.includes(role) && canAccess(role, item.url)),
  })).filter((group) => group.items.length > 0);
}

/** Todos os itens visíveis, achatados (command palette / busca). */
export function visibleItems(role: UserRole | undefined): NavItemConfig[] {
  return visibleGroups(role).flatMap((group) => group.items);
}

export function resolveTitle(
  title: NavItemConfig['title'],
  role: UserRole | undefined
): string {
  return typeof title === 'function' ? title(role) : title;
}
