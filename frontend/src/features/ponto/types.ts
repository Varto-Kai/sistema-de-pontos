/**
 * Tipos e Contratos para o Terminal de Ponto (Portaria MTP nº 671/2021).
 */

export type CollectorType = '01' | '02' | '03';

export const COLLECTOR_NAMES: Record<CollectorType, string> = {
  '01': '01 • App (Mobile)',
  '02': '02 • Web (Navegador)',
  '03': '03 • Desk (Desktop Totem)',
};

export type GpsSimulationMode = 'sede' | 'externo' | 'real';

export interface GpsLocationData {
  lat: number | null;
  lng: number | null;
  accuracy: number;
  distanceToSede: number | null;
  isInsidePerimeter: boolean;
  mode: GpsSimulationMode;
  loading?: boolean;
  error?: string | null;
}

export interface StageStatus {
  indice: number;
  nome: string;
  horario_previsto: string;
  realizada: boolean;
  horario_registrado: string | null;
  nsr: number | null;
}

export interface ProximaEtapaInfo {
  indice: number;
  nome: string;
  horario_previsto: string;
  horario_atual: string;
  desvio_minutos: number;
}

export interface StatusDiaResponse {
  colaborador_id: number;
  colaborador_nome: string;
  escala_tipo: string;
  data: string;
  batidas_realizadas: number;
  etapas: StageStatus[];
  proxima_etapa?: ProximaEtapaInfo | null;
}

export interface RegistroPontoRequest {
  colaborador_id: number | null;
  senha: string;
  tipo_coletor: CollectorType;
  tipo_marcador?: CollectorType;
  indicador_conexao: '0' | '1';
  latitude?: number | null;
  longitude?: number | null;
  precisao_gps?: number | null;
  foto_simulada_base64?: string | null;
  foto_base64?: string | null;
  idempotency_key?: string;
  marcador_monotonico?: string;
  data_hora_marcacao?: string;
  justificativa?: string | null;
  device_id?: string;
}

export interface RegistroPontoResponse {
  sucesso: boolean;
  mensagem?: string;
  recibo?: {
    nsr: number;
    data_hora_gravacao: string;
    hash_registro_sha256: string;
    tipo_registro: string;
    colaborador_id: number;
    tipo_coletor: string;
    alerta_auditoria?: string | null;
  };
  alerta_auditoria?: string | null;
  fora_cerca?: boolean;
}
