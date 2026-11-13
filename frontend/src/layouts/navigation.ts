import {
  Clock,
  LayoutDashboard,
  FileText,
  ShieldCheck,
  Users,
  UploadCloud,
  Calendar,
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
  {
    path: '/admin/migracao',
    label: () => 'Migração Solides',
    shortLabel: 'Migração',
    icon: UploadCloud,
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
