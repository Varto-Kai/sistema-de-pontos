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
  type LucideIcon,
} from 'lucide-react';
import { canAccess } from '@/core/auth/rbac';
import type { UserRole } from '@/core/auth/auth-store';

export interface NavItemConfig {
  path: string;
  label: (role?: UserRole | null) => string;
  shortLabel?: string;
  icon: LucideIcon;
}

export const APP_NAV_CONFIG: NavItemConfig[] = [
  {
    path: '/dashboard',
    label: () => 'Dashboard',
    shortLabel: 'Dashboard',
    icon: LayoutDashboard,
  },
  {
    path: '/',
    label: () => 'Bater Ponto',
    shortLabel: 'Ponto',
    icon: Clock,
  },
  {
    path: '/espelho',
    label: (role) => (role === 'colaborador' ? 'Meu Espelho' : 'Espelho de Ponto'),
    shortLabel: 'Espelho',
    icon: FileText,
  },
  {
    path: '/escalas',
    label: () => 'Escalas & Plantões',
    shortLabel: 'Escalas',
    icon: Calendar,
  },
  {
    path: '/colaboradores',
    label: () => 'Colaboradores',
    shortLabel: 'Colaboradores',
    icon: UserCheck,
  },
  {
    path: '/pendencias',
    label: () => 'Pendências',
    shortLabel: 'Pendências',
    icon: Inbox,
  },
  {
    path: '/assinaturas',
    label: () => 'Assinatura de Folha',
    shortLabel: 'Assinaturas',
    icon: FileSignature,
  },
  {
    path: '/ferias',
    label: () => 'Gestão de Férias',
    shortLabel: 'Férias',
    icon: Palmtree,
  },
  {
    path: '/gestao/documentos',
    label: () => 'Prontuário GED',
    shortLabel: 'Prontuário GED',
    icon: FolderLock,
  },
  {
    path: '/meus-documentos',
    label: () => 'Meus Documentos',
    shortLabel: 'Documentos',
    icon: FileCheck2,
  },
  {
    path: '/admissoes',
    label: () => 'Admissão Digital',
    shortLabel: 'Admissão',
    icon: UserPlus,
  },
  {
    path: '/ptrp',
    label: () => 'Painel Gestor (PTRP)',
    shortLabel: 'PTRP',
    icon: LayoutDashboard,
  },
  {
    path: '/admin',
    label: () => 'Auditoria & Fiscal',
    shortLabel: 'Fiscal',
    icon: ShieldCheck,
  },
  {
    path: '/admin/convites',
    label: () => 'Convites & Acessos',
    shortLabel: 'Convites',
    icon: Users,
  },
];

export interface ResolvedNavItem {
  path: string;
  label: string;
  shortLabel?: string;
  icon: LucideIcon;
  badge?: string;
  badgeColor?: string;
}

/**
 * Retorna os itens de navegação acessíveis para a role informada, com badges contextualizadas.
 */
export function getResolvedNavItems(
  role?: UserRole | null,
  offlineCount: number = 0,
  variant: 'full' | 'compact' = 'full'
): ResolvedNavItem[] {
  return APP_NAV_CONFIG
    .filter((item) => canAccess(role, item.path))
    .map((item) => ({
      path: item.path,
      label: item.label(role),
      shortLabel: item.shortLabel,
      icon: item.icon,
      badge:
        item.path === '/' && offlineCount > 0
          ? variant === 'compact'
            ? `${offlineCount}`
            : `${offlineCount} offline`
          : undefined,
      badgeColor: 'bg-amber-500 text-white',
    }));
}
