/**
 * Contratos TypeScript para o Módulo de Escalas Operacionais & Troca de Plantões (TASK-085).
 */

export interface TurnoTrabalho {
  id: number;
  empresa_id: number;
  nome: string;
  horario_inicio: string;
  horario_fim: string;
  duracao_minutos: number;
  intervalo_minutos: number;
  quorum_minimo: number;
  cor_identificadora: string;
  ativo: number;
}

export interface ColaboradorEscalado {
  colaborador_id: number;
  nome: string;
  tipo_dia: string;
  origem_escala: string;
}

export interface HeatmapTurno {
  turno_id: number;
  turno_nome: string;
  horario_inicio: string;
  horario_fim: string;
  minimo_operacional: number;
  total_escalado: number;
  status_quorum: 'OK' | 'ATENCAO' | 'CRITICO';
  colaboradores: ColaboradorEscalado[];
}

export interface HeatmapDia {
  data: string;
  dia_semana: number;
  dia_mes: number;
  is_domingo: boolean;
  turnos: HeatmapTurno[];
}

export interface HeatmapResponse {
  mes_ano: string;
  total_dias: number;
  turnos_configurados: TurnoTrabalho[];
  dias: HeatmapDia[];
}

export interface TextoLegal {
  artigo: string;
  titulo: string;
  texto: string;
}

export interface SubstitutoCandidato {
  colaborador_id: number;
  nome: string;
  cargo: string;
  genero: string | null;
  regra_escala_dominical: string;
  elegivel: boolean;
  motivos_ineligibilidade: string[];
  explicacoes_legais: TextoLegal[];
  dia_sugerido_folga_compensatoria: string | null;
  plantões_no_mes: number;
}

export interface SubstitutosResponse {
  data: string;
  turno: TurnoTrabalho;
  total_avaliados: number;
  total_elegiveis: number;
  candidatos: SubstitutoCandidato[];
}

export interface SolicitacaoEscala {
  id: number;
  colaborador_id: number;
  colaborador_nome?: string;
  tipo_solicitacao: string;
  data_solicitada: string;
  turno_solicitado_id: number;
  turno_solicitado_nome?: string;
  motivo: string;
  status: 'PENDENTE' | 'APROVADO' | 'RECUSADO' | 'CANCELADO';
  substituto_id: number | null;
  substituto_nome?: string;
  data_folga_compensatoria: string | null;
  stream_version: number;
  criado_em: string;
  aprovado_em?: string | null;
  justificativa_decisao?: string | null;
}

export interface ColaboradorModalidadeItem {
  id: number;
  nome: string;
  matricula?: string;
  cargo?: string;
  departamento?: string;
  escala_tipo: string;
  horario_entrada?: string;
  horario_saida?: string;
  carga_horaria_diaria?: number;
  status_hoje: 'TRABALHANDO' | 'FOLGA' | 'FERIAS' | 'ATESTADO';
}

export interface ColaboradoresModalidadeResponse {
  modalidade: string;
  total: number;
  colaboradores: ColaboradorModalidadeItem[];
}
