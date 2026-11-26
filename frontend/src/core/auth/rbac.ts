import type { UserRole } from './auth-store';

/**
 * Matriz de acesso por perfil (Spec 007 — RF-002).
 * - Colaborador (CLT): apenas Bater Ponto e a própria Folha de Ponto.
 * - Gestor: + Tratamento (PTRP).
 * - Admin (RH/DP): acesso integral, incluindo Auditoria Fiscal (AFD).
 */
export const ROUTE_ROLES: Record<string, UserRole[]> = {
  '/': ['colaborador', 'gestor', 'admin'],
  '/dashboard': ['colaborador', 'gestor', 'admin'],
  '/espelho': ['colaborador', 'gestor', 'admin'],
  '/escalas': ['gestor', 'admin'],
  '/colaboradores': ['gestor', 'admin'],
  '/pendencias': ['gestor', 'admin'],
  '/assinaturas': ['gestor', 'admin'],
  '/ferias': ['gestor', 'admin'],
  '/gestao/documentos': ['gestor', 'admin'],
  '/meus-documentos': ['colaborador', 'gestor', 'admin'],
  '/admissoes': ['admin'],
  '/ptrp': ['gestor', 'admin'],
  '/admin': ['admin'],
  '/admin/convites': ['admin'],
  '/admin/totens': ['gestor', 'admin'],
};

export function canAccess(role: UserRole | undefined | null, path: string): boolean {
  if (!role) return false;
  const allowed = ROUTE_ROLES[path];
  return allowed ? allowed.includes(role) : false;
}

export function homeFor(role: UserRole | undefined | null): string {
  return role === 'colaborador' ? '/' : '/dashboard';
}

export const ROLE_LABEL: Record<UserRole, string> = {
  colaborador: 'Colaborador CLT',
  gestor: 'Gestor',
  admin: 'Admin RH',
};

