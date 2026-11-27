import React from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  X,
  ShieldCheck,
  Camera,
  Printer,
  Calendar,
  Clock,
  MapPin,
  Fingerprint,
  Sparkles,
  KeyRound,
  FileText,
} from 'lucide-react';
import { apiClient } from '@/core/api/client';
import { Button } from '@/components/ui/button';
import { SealMark } from '@/components/cockpit/SealMark';
import { StatusChip } from '@/components/cockpit/StatusChip';
import { HashCopy } from '@/components/cockpit/HashCopy';

interface ComprovanteVisualResponse {
  id: number;
  nsr: number;
  colaborador_id: number;
  colaborador_nome: string;
  cpf_mascarado: string;
  data_hora_marcacao: string;
  data_hora_gravacao: string;
  tipo_coletor: string;
  coletor_nome: string;
  indicador_conexao: string;
  modo: string;
  reconhecimento_facial_score: number | null;
  alerta_auditoria: string | null;
  foto_base64: string | null;
  hash_sha256: string;
  hash_anterior: string | null;
  latitude: number | null;
  longitude: number | null;
  distancia_sede_metros: number | null;
  conformidade: string;
}

interface MarcacaoAuditoriaModalProps {
  marcacaoId: number | null;
  onClose: () => void;
}

export const MarcacaoAuditoriaModal: React.FC<MarcacaoAuditoriaModalProps> = ({
  marcacaoId,
  onClose,
}) => {
  const { data, isLoading, error } = useQuery<ComprovanteVisualResponse>({
    queryKey: ['marcacao-comprovante-visual', marcacaoId],
    queryFn: () => apiClient(`/api/marcacoes/${marcacaoId}/comprovante-visual`),
    enabled: !!marcacaoId,
  });

  if (!marcacaoId) return null;

  const handlePrint = () => {
    window.print();
  };

  const isTotem = data?.tipo_coletor === '05';
  const isBiometric = isTotem && (data?.reconhecimento_facial_score ?? 0) >= 0.85;
  const isPinFallback = isTotem && !isBiometric;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-[var(--p-ink)]/70 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-labelledby="auditoria-modal-title"
    >
      <div className="relative w-full max-w-2xl bg-[var(--p-card)] border border-[var(--p-line)] rounded-[var(--r-xl)] shadow-[var(--shadow-float)] text-[var(--p-ink)] overflow-hidden flex flex-col max-h-[90vh]">
        {/* Header do Modal */}
        <div className="flex items-center justify-between px-6 py-5 border-b border-[var(--p-line)] bg-[var(--p-surface)]">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-[var(--r-md)] bg-[var(--p-card)] text-[var(--p-accent)] border border-[var(--p-line)]">
              <Camera className="w-5 h-5" />
            </div>
            <div>
              <h2 id="auditoria-modal-title" className="t-h3 text-[var(--p-ink)]">
                Auditoria Visual &amp; Comprovante Digital
              </h2>
              <p className="t-micro text-[var(--p-muted)]">
                Portaria MTP nº 671/2021 • REP-P Registro Tipo 7
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Fechar modal"
            className="p-2 rounded-[var(--r-sm)] text-[var(--p-muted)] hover:text-[var(--p-ink)] hover:bg-[var(--p-card)] transition-colors cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Conteúdo com Scroll */}
        <div className="p-6 overflow-y-auto space-y-6 flex-1">
          {isLoading ? (
            <div className="py-16 text-center text-[var(--p-muted)] text-sm">
              <div className="w-8 h-8 mx-auto mb-3 border-2 border-[var(--p-accent)] border-t-transparent rounded-full animate-spin" />
              Carregando registro e telemetria de presença...
            </div>
          ) : error ? (
            <div className="py-12 text-center text-[var(--danger)] text-sm p-4 bg-[var(--danger)]/10 rounded-[var(--r-lg)] border border-[var(--danger)]/35">
              {(error as any).message || 'Não foi possível carregar os dados desta marcação.'}
            </div>
          ) : data ? (
            <div className="space-y-6">
              {/* Selo Visual de Coletor */}
              <div className="flex flex-wrap items-center justify-between gap-3 p-4 bg-[var(--p-surface)] rounded-[var(--r-lg)] border border-[var(--p-line)]">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-[var(--r-md)] bg-[var(--p-card)] border border-[var(--p-line)] text-[var(--p-accent)]">
                    {isBiometric ? (
                      <Sparkles className="w-5 h-5 text-[var(--ok)]" />
                    ) : isPinFallback ? (
                      <KeyRound className="w-5 h-5 text-[var(--info)]" />
                    ) : (
                      <Fingerprint className="w-5 h-5 text-[var(--p-accent)]" />
                    )}
                  </div>

                  <div>
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-medium text-sm text-[var(--p-ink)]">
                        {isBiometric
                          ? 'Totem Biométrico Touchless'
                          : isPinFallback
                          ? 'Totem (PIN Fallback)'
                          : data.coletor_nome}
                      </span>
                      {isBiometric && data.reconhecimento_facial_score && (
                        <StatusChip
                          variant="ok"
                          label={`Match ${Math.round(data.reconhecimento_facial_score * 100)}%`}
                        />
                      )}
                    </div>
                    <span className="t-micro text-[var(--p-muted)]">{data.modo}</span>
                  </div>
                </div>

                <div className="text-right">
                  <span className="t-micro text-[var(--p-muted)] block">NSR Oficial</span>
                  <span className="t-mono text-base font-semibold text-[var(--p-accent)]">
                    #{String(data.nsr).padStart(9, '0')}
                  </span>
                </div>
              </div>

              {/* Grid: Foto da Presença + Dados do Colaborador */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Foto Capturada */}
                <div className="flex flex-col items-center justify-center p-4 bg-[var(--p-surface)] border border-[var(--p-line)] rounded-[var(--r-lg)]">
                  {data.foto_base64 ? (
                    <div className="relative overflow-hidden rounded-[var(--r-lg)] border border-[var(--p-line-strong)] max-h-60">
                      <img
                        src={data.foto_base64}
                        alt="Captura da Presença"
                        className="w-full h-auto object-cover"
                      />
                      <div className="absolute bottom-2 left-2 right-2 px-2.5 py-1 bg-[var(--p-ink)]/85 text-[var(--p-bg)] rounded-[var(--r-sm)] text-[10px] flex items-center justify-between t-mono">
                        <span className="flex items-center gap-1">
                          <ShieldCheck className="w-3 h-3 text-[var(--ok)]" /> Presença Validada
                        </span>
                        <span>{data.data_hora_marcacao.slice(11, 19)}</span>
                      </div>
                    </div>
                  ) : (
                    <div className="py-12 text-center text-[var(--p-muted)] text-xs">
                      <Camera className="w-8 h-8 mx-auto mb-2 opacity-40" />
                      Foto não exigida para este coletor
                    </div>
                  )}
                </div>

                {/* Dados da Batida e Telemetria */}
                <div className="space-y-3 text-xs">
                  <div className="p-3 bg-[var(--p-surface)] border border-[var(--p-line)] rounded-[var(--r-md)] space-y-1">
                    <span className="t-label text-[var(--p-muted)]">Colaborador</span>
                    <p className="text-sm font-semibold text-[var(--p-ink)]">
                      {data.colaborador_nome}
                    </p>
                    <p className="t-micro text-[var(--p-muted)]">CPF: {data.cpf_mascarado}</p>
                  </div>

                  <div className="grid grid-cols-2 gap-2">
                    <div className="p-3 bg-[var(--p-surface)] border border-[var(--p-line)] rounded-[var(--r-md)]">
                      <span className="t-micro text-[var(--p-muted)] flex items-center gap-1 mb-1">
                        <Calendar className="w-3 h-3 text-[var(--p-accent)]" /> Data/Hora Ponto
                      </span>
                      <p className="t-mono text-xs font-medium text-[var(--p-ink)]">
                        {data.data_hora_marcacao.replace('T', ' ').slice(0, 19)}
                      </p>
                    </div>

                    <div className="p-3 bg-[var(--p-surface)] border border-[var(--p-line)] rounded-[var(--r-md)]">
                      <span className="t-micro text-[var(--p-muted)] flex items-center gap-1 mb-1">
                        <Clock className="w-3 h-3 text-[var(--ok)]" /> Gravação
                      </span>
                      <p className="t-mono text-xs font-medium text-[var(--p-ink)]">
                        {data.data_hora_gravacao.replace('T', ' ').slice(0, 19)}
                      </p>
                    </div>
                  </div>

                  {data.latitude && data.longitude && (
                    <div className="p-3 bg-[var(--p-surface)] border border-[var(--p-line)] rounded-[var(--r-md)] flex items-center gap-2">
                      <MapPin className="w-4 h-4 text-[var(--p-accent)] shrink-0" />
                      <div className="t-mono text-[11px] text-[var(--p-ink)] truncate">
                        Lat: {data.latitude.toFixed(4)}, Long: {data.longitude.toFixed(4)}
                        {data.distancia_sede_metros !== null && (
                          <span className="ml-1 text-[var(--p-muted)]">
                            ({data.distancia_sede_metros}m da sede)
                          </span>
                        )}
                      </div>
                    </div>
                  )}

                  {data.alerta_auditoria && (
                    <div className="p-2.5 bg-[var(--warn)]/10 border border-[var(--warn)]/35 text-[var(--warn)] rounded-[var(--r-md)] text-[11px]">
                      <strong className="font-semibold">Auditoria:</strong> {data.alerta_auditoria}
                    </div>
                  )}
                </div>
              </div>

              {/* Dados Criptográficos do Registro Tipo 7 */}
              <div className="p-4 bg-[var(--p-surface)] border border-[var(--p-line)] rounded-[var(--r-lg)] space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="t-label text-[var(--p-muted)]">
                    Assinatura Digital &amp; Encadeamento SHA-256 (Portaria 671)
                  </span>
                  <SealMark integro={Boolean(data.hash_sha256)} label="Cadeia íntegra" />
                </div>
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <HashCopy hash={data.hash_sha256} label="Hash Registro" />
                  {data.hash_anterior && (
                    <HashCopy hash={data.hash_anterior} label="Hash Anterior" />
                  )}
                </div>
              </div>
            </div>
          ) : null}
        </div>

        {/* Rodapé com Ações */}
        <div className="flex items-center justify-between px-6 py-4 border-t border-[var(--p-line)] bg-[var(--p-surface)]">
          <div className="t-micro text-[var(--p-muted)] flex items-center gap-1.5">
            <FileText className="w-3.5 h-3.5 text-[var(--p-accent)]" />
            <span>Comprovante de Registro de Ponto do Trabalhador</span>
          </div>

          <div className="flex items-center gap-2">
            <Button type="button" variant="outline" size="sm" onClick={handlePrint}>
              <Printer className="w-4 h-4 mr-1.5" />
              Imprimir Comprovante
            </Button>
            <Button type="button" size="sm" onClick={onClose}>
              Fechar
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
};
