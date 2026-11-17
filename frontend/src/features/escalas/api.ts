import { apiClient } from '@/core/api/client';
import type {
  TurnoTrabalho,
  HeatmapResponse,
  SubstitutosResponse,
  SolicitacaoEscala,
  TextoLegal,
  ColaboradoresModalidadeResponse,
} from './types';

export const escalasApi = {
  async getTurnos(): Promise<TurnoTrabalho[]> {
    return apiClient<TurnoTrabalho[]>('/api/escalas/turnos');
  },

  async getTextosLegais(): Promise<Record<string, TextoLegal>> {
    return apiClient<Record<string, TextoLegal>>('/api/escalas/textos-legais');
  },

  async getHeatmap(mesAno: string, turnoId?: number): Promise<HeatmapResponse> {
    const params = new URLSearchParams({ mes_ano: mesAno });
    if (turnoId !== undefined) {
      params.append('turno_id', String(turnoId));
    }
    return apiClient<HeatmapResponse>(`/api/escalas/heatmap?${params.toString()}`);
  },

  async getSubstitutosElegiveis(
    colaboradorSolicitanteId: number,
    data: string,
    turnoId: number
  ): Promise<SubstitutosResponse> {
    const params = new URLSearchParams({
      colaborador_solicitante_id: String(colaboradorSolicitanteId),
      data,
      turno_id: String(turnoId),
    });
    return apiClient<SubstitutosResponse>(`/api/escalas/substitutos-elegiveis?${params.toString()}`);
  },

  async getSolicitacoes(colaboradorId?: number, status?: string): Promise<SolicitacaoEscala[]> {
    const params = new URLSearchParams();
    if (colaboradorId) params.append('colaborador_id', String(colaboradorId));
    if (status) params.append('status', status);
    const query = params.toString() ? `?${params.toString()}` : '';
    return apiClient<SolicitacaoEscala[]>(`/api/escalas/solicitacoes${query}`);
  },

  async submeterSolicitacao(payload: {
    colaborador_id: number;
    data_original: string;
    turno_id: number;
    tipo_solicitacao: string;
    motivo?: string;
    antecedencia_horas?: number;
  }): Promise<{ sucesso: boolean; solicitacao_id: number; status: string; mensagem: string }> {
    return apiClient('/api/escalas/solicitacoes', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  async homologarSolicitacao(
    solicitacaoId: number,
    payload: {
      status: 'APROVADA' | 'RECUSADA';
      substituto_id?: number;
      data_folga_compensatoria?: string;
      turno_folga_id?: number;
      justificativa_supervisor?: string;
      expected_version: number;
    }
  ): Promise<{ sucesso: boolean; solicitacao_id: number; status: string; mensagem: string }> {
    return apiClient(`/api/escalas/solicitacoes/${solicitacaoId}/homologar`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  async alocarEmergencia(payload: {
    colaborador_id: number;
    data: string;
    turno_id: number;
    motivo: string;
    data_folga_compensatoria?: string;
    turno_folga_id?: number;
  }): Promise<{ sucesso: boolean; colaborador_id: number; data: string; mensagem: string }> {
    return apiClient('/api/escalas/emergencia/alocar', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  async salvarTurno(payload: {
    id?: number;
    nome: string;
    horario_inicio: string;
    horario_fim: string;
    duracao_minutos?: number;
    intervalo_minutos?: number;
    quorum_minimo: number;
    cor_identificadora?: string;
    ativo?: number;
  }): Promise<{ mensagem: string; turno_id: number }> {
    return apiClient('/api/escalas/turnos', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  async planejarEscala(payload: {
    colaborador_id: number;
    turno_id: number;
    datas: string[];
    tipo_dia?: 'TRABALHO' | 'FOLGA_COMPENSATORIA' | 'DSR';
  }): Promise<{ mensagem: string; dias_escalados: number }> {
    return apiClient('/api/escalas/planejar', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  async getColaboradoresModalidade(modalidade?: string): Promise<ColaboradoresModalidadeResponse> {
    const params = new URLSearchParams();
    if (modalidade) params.append('modalidade', modalidade);
    const query = params.toString() ? `?${params.toString()}` : '';
    return apiClient<ColaboradoresModalidadeResponse>(`/api/escalas/colaboradores${query}`);
  },
};
