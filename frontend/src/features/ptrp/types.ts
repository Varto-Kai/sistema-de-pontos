export type ActivePresenceStatus = 'TRABALHANDO' | 'EM_INTERVALO' | 'AUSENTE' | 'FOLGA';

export interface EscalaMembro {
  id: number;
  nome: string;
  cargo: string;
  departamento?: string;
  matricula?: string;
  escala: string;
  horario_previsto: string;
  status: string;
  status_presenca?: ActivePresenceStatus;
  ultima_batida?: string;
}

export interface HoursBankMember {
  id: number;
  nome: string;
  cargo: string;
  saldo_minutos: number;
  saldo_formatado: string;
}

export interface HoursBankResumo {
  positivo: HoursBankMember[];
  negativo: HoursBankMember[];
  normal: HoursBankMember[];
}

export interface GestorSummaryResponse {
  gestor: {
    nome: string;
    role: string;
  };
  pendencias: Array<{
    id?: number;
    colaborador_id: number;
    colaborador_nome: string;
    cargo?: string;
    data_ajuste?: string;
    hora_ajuste?: string;
    tipo_ajuste?: string;
    tipo_inconsistencia?: string;
    justificativa?: string;
    status?: string;
  }>;
  banco_horas: HoursBankResumo;
  escala_equipe: EscalaMembro[];
}

export interface AjusteItem {
  id: number;
  colaborador_id: number;
  colaborador_nome?: string;
  tipo_ajuste: string;
  data_ajuste: string;
  horario_ajuste?: string;
  justificativa?: string;
  motivo_legal?: string;
  motivo?: string;
  status: 'PENDENTE' | 'APROVADO' | 'REJEITADO';
  criado_em?: string;
}

export interface DailySheetDia {
  data: string;
  isento_controle: boolean;
  batidas: string[];
  total_trabalhado_minutos: number;
  total_previsto_minutos: number;
  horas_extras_50_minutos: number;
  horas_extras_100_minutos: number;
  adicional_noturno_minutos: number;
  atrasos_minutos: number;
  saldo_banco_minutos: number;
  eh_falta: boolean;
  tem_atestado: boolean;
  intervalo_suprimido_minutos?: number;
  indenizacao_intervalo_minutos?: number;
  inconsistencias: string[];
}

export interface DailySheetTotais {
  trabalhado_formatado: string;
  previsto_formatado: string;
  he_50_formatado: string;
  he_100_formatado: string;
  adicional_noturno_formatado: string;
  atrasos_faltas_formatado: string;
  saldo_banco_formatado: string;
  total_dias_trabalhados: number;
  total_faltas: number;
}

export interface DailySheetResponse {
  colaborador_id: number;
  competencia: string;
  dias: DailySheetDia[];
  totais: DailySheetTotais;
}

export interface Tipo7Marking {
  id: number;
  nsr: number;
  colaborador_id: number;
  colaborador_nome?: string;
  cpf: string;
  data_hora_marcacao: string;
  data_hora_gravacao: string;
  tipo_coletor: '01' | '02' | '03' | string;
  indicador_conexao: 'ONLINE' | 'OFFLINE' | '0' | '1' | string;
  hash_sha256: string;
  hash_anterior: string;
  latitude?: number;
  longitude?: number;
  distancia_sede_metros?: number;
  alerta_auditoria?: string | null;
}

export interface FiscalReceiptData {
  nsr: number | string;
  colaborador: string;
  cpf_mascarado: string;
  data_hora_marcacao: string;
  data_hora_gravacao: string;
  coletor: string;
  modo: string;
  hash_sha256: string;
  hash_anterior: string;
  razao_social?: string;
  cnpj?: string;
  local_prestacao?: string;
  rep_p_num?: string;
}
