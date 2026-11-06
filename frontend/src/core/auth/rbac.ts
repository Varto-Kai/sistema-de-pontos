import type { UserRole } from './auth-store';

/**
 * Matriz de acesso por perfil (Spec 007 — RF-002, Requisito R5).
 * - Colaborador (CLT): apenas Dashboard e Bater Ponto (/ponto).
 * - Gestor: + Tratamento (PTRP) e Espelho de Ponto (/espelho).
 * - Admin (RH/DP): acesso integral, incluindo Auditoria Fiscal (AFD).
 */
export const ROUTE_ROLES: Record<string, UserRole[]> = {
  '/': ['colaborador', 'gestor', 'admin'],
  '/dashboard': ['colaborador'],
  '/ponto': ['colaborador', 'gestor', 'admin'],
  '/ptrp': ['gestor', 'admin'],
  '/espelho': ['gestor', 'admin'],
  '/admin': ['admin'],
};

export function canAccess(role: UserRole | undefined | null, path: string): boolean {
  if (!role) return false;
  const allowed = ROUTE_ROLES[path];
  return allowed ? allowed.includes(role) : false;
}

export function homeFor(role: UserRole | undefined | null): string {
  if (role === 'colaborador') return '/dashboard';
  if (role === 'gestor' || role === 'admin') return '/ptrp';
  return '/login';
}

export const ROLE_LABEL: Record<UserRole, string> = {
  colaborador: 'Colaborador CLT',
  gestor: 'Gestor',
  admin: 'Admin RH',
};

