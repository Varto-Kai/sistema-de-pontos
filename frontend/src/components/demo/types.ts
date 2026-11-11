export type PersonaRole = 'diretor' | 'rh' | 'lider';

export interface TourStep {
  target: string;
  route: string;
  title: string;
  description: string;
  badge: string;
  placement?: 'top' | 'bottom' | 'left' | 'right';
}

export interface HealthManifest {
  status: string;
  tests_passed: number;
  tests_failed: number;
  tests_skipped: number;
  total_tests: number;
  duration_seconds: number;
  last_run: string;
  compliance: string;
  architecture: string;
  security_audit?: string;
}

export interface DemoResetResult {
  status: string;
  message: string;
  empresa: string;
  colaboradores_total: number;
  marcacoes_geradas: number;
  ajustes_pendentes: number;
  ajustes_aprovados: number;
  periodo: string;
  tempo_execucao_ms: number;
}
