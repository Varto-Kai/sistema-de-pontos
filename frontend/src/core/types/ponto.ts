export type TipoMarcacao = 'ENTRADA' | 'INTERVALO_SAIDA' | 'INTERVALO_RETORNO' | 'SAIDA';

export interface ComprovantePonto {
  nsr: number;
  data_hora: string;
  cpf_colaborador: string;
  nome_colaborador: string;
  tipo_marcacao: TipoMarcacao;
  hash_registro: string;
  hash_anterior: string;
  ntp_sincronizado: boolean;
  assinatura_digital_pki: string;
}

export interface SaldoJornadaDia {
  data: string;
  minutos_trabalhados: number;
  minutos_esperados: number;
  saldo_minutos: number;
  status: 'REGULAR' | 'PENDENTE' | 'BANCO_HORAS' | 'ATRASO';
}