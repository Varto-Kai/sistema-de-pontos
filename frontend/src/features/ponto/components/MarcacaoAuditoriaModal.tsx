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
  FileText
} from 'lucide-react';
import { apiClient } from '@/core/api/client';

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
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-in fade-in duration-200">
      <div className="relative w-full max-w-2xl bg-[#0D1524] border border-[#1E2D44] rounded-3xl shadow-2xl text-slate-100 overflow-hidden font-['Manrope'] flex flex-col max-h-[90vh]">
        {/* Header do Modal */}
        <div className="flex items-center justify-between px-6 py-5 border-b border-[#1E2D44] bg-[#0A101D]">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-2xl bg-sky-500/10 text-sky-400 border border-sky-500/20">
              <Camera className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-white flex items-center gap-2">
                Auditoria Visual & Comprovante Digital
              </h2>
              <p className="text-xs text-slate-400 font-mono">
                Portaria MTP nº 671/2021 • REP-P Registro Tipo 7
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-xl text-slate-400 hover:text-white hover:bg-[#131E33] transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Conteúdo com Scroll */}
        <div className="p-6 overflow-y-auto space-y-6 flex-1">
          {isLoading ? (
            <div className="py-16 text-center text-slate-400 text-sm">
              <div className="w-8 h-8 mx-auto mb-3 border-2 border-sky-500 border-t-transparent rounded-full animate-spin" />
              Carregando registro e telemetria de presença...
            </div>
          ) : error ? (
            <div className="py-12 text-center text-rose-400 text-sm p-4 bg-rose-500/10 rounded-2xl border border-rose-500/20">
              {(error as any).message || 'Não foi possível carregar os dados desta marcação.'}
            </div>
          ) : data ? (
            <div className="space-y-6">
              {/* Selo Visual de Coletor */}
              <div className="flex flex-wrap items-center justify-between gap-3 p-4 bg-[#131E33] rounded-2xl border border-[#1E2D44]">
                <div className="flex items-center gap-3">
                  {isBiometric ? (
                    <div className="p-2 rounded-xl bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
                      <Sparkles className="w-5 h-5" />
                    </div>
                  ) : isPinFallback ? (
                    <div className="p-2 rounded-xl bg-sky-500/20 text-sky-300 border border-sky-500/30">
                      <KeyRound className="w-5 h-5" />
                    </div>
                  ) : (
                    <div className="p-2 rounded-xl bg-slate-500/20 text-slate-300 border border-slate-500/30">
                      <Fingerprint className="w-5 h-5" />
                    </div>
                  )}

                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-extrabold text-sm text-white">
                        {isBiometric
                          ? 'Totem Biométrico Touchless'
                          : isPinFallback
                          ? 'Totem (PIN Fallback)'
                          : data.coletor_nome}
                      </span>
                      {isBiometric && data.reconhecimento_facial_score && (
                        <span className="text-[11px] font-bold px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
                          Match: {Math.round(data.reconhecimento_facial_score * 100)}%
                        </span>
                      )}
                    </div>
                    <span className="text-xs text-slate-400">{data.modo}</span>
                  </div>
                </div>

                <div className="text-right font-['Fira_Code']">
                  <span className="text-[11px] text-slate-400 block">NSR Oficial</span>
                  <span className="text-base font-bold text-sky-400">
                    #{String(data.nsr).padStart(9, '0')}
                  </span>
                </div>
              </div>

              {/* Grid: Foto da Presença + Dados do Colaborador */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Foto Capturada */}
                <div className="flex flex-col items-center justify-center p-4 bg-[#0A101D] border border-[#1E2D44] rounded-2xl">
                  {data.foto_base64 ? (
                    <div className="relative group overflow-hidden rounded-2xl border-2 border-sky-500/20 shadow-xl max-h-60">
                      <img
                        src={data.foto_base64}
                        alt="Captura da Presença"
                        className="w-full h-auto object-cover rounded-2xl"
                      />
                      <div className="absolute bottom-2 left-2 right-2 px-2.5 py-1 bg-slate-950/80 backdrop-blur-xs rounded-lg text-[10px] text-slate-300 flex items-center justify-between">
                        <span className="flex items-center gap-1 font-mono">
                          <ShieldCheck className="w-3 h-3 text-emerald-400" /> Presença Validada
                        </span>
                        <span>{data.data_hora_marcacao.slice(11, 19)}</span>
                      </div>
                    </div>
                  ) : (
                    <div className="py-12 text-center text-slate-500 text-xs">
                      <Camera className="w-8 h-8 mx-auto mb-2 opacity-40" />
                      Foto não exigida para este coletor
                    </div>
                  )}
                </div>

                {/* Dados da Batida e Telemetria */}
                <div className="space-y-3 text-xs">
                  <div className="p-3 bg-[#131E33] border border-[#1E2D44] rounded-xl space-y-1">
                    <span className="text-[10px] uppercase font-bold tracking-wider text-slate-400">
                      Colaborador
                    </span>
                    <p className="text-sm font-bold text-white">{data.colaborador_nome}</p>
                    <p className="text-xs text-slate-400 font-mono">CPF: {data.cpf_mascarado}</p>
                  </div>

                  <div className="grid grid-cols-2 gap-2">
                    <div className="p-3 bg-[#131E33] border border-[#1E2D44] rounded-xl">
                      <span className="text-[10px] uppercase font-bold tracking-wider text-slate-400 flex items-center gap-1 mb-1">
                        <Calendar className="w-3 h-3 text-sky-400" /> Data/Hora Ponto
                      </span>
                      <p className="font-mono text-xs font-semibold text-white">
                        {data.data_hora_marcacao.replace('T', ' ').slice(0, 19)}
                      </p>
                    </div>

                    <div className="p-3 bg-[#131E33] border border-[#1E2D44] rounded-xl">
                      <span className="text-[10px] uppercase font-bold tracking-wider text-slate-400 flex items-center gap-1 mb-1">
                        <Clock className="w-3 h-3 text-emerald-400" /> Gravação
                      </span>
                      <p className="font-mono text-xs font-semibold text-white">
                        {data.data_hora_gravacao.replace('T', ' ').slice(0, 19)}
                      </p>
                    </div>
                  </div>

                  {data.latitude && data.longitude && (
                    <div className="p-3 bg-[#131E33] border border-[#1E2D44] rounded-xl flex items-center gap-2">
                      <MapPin className="w-4 h-4 text-sky-400 shrink-0" />
                      <div className="text-slate-300 font-mono text-[11px] truncate">
                        Lat: {data.latitude.toFixed(4)}, Long: {data.longitude.toFixed(4)}
                        {data.distancia_sede_metros !== null && (
                          <span className="ml-1 text-slate-400">({data.distancia_sede_metros}m da sede)</span>
                        )}
                      </div>
                    </div>
                  )}

                  {data.alerta_auditoria && (
                    <div className="p-2.5 bg-amber-500/10 border border-amber-500/20 text-amber-300 rounded-xl text-[11px]">
                      <strong>Auditoria:</strong> {data.alerta_auditoria}
                    </div>
                  )}
                </div>
              </div>

              {/* Dados Criptográficos do Registro Tipo 7 */}
              <div className="p-4 bg-[#0A101D] border border-[#1E2D44] rounded-2xl space-y-2 text-xs font-['Fira_Code']">
                <span className="text-[10px] uppercase tracking-wider text-slate-400 block font-sans font-bold">
                  Assinatura Digital & Encadeamento SHA-256 (Portaria 671)
                </span>
                <div className="space-y-1">
                  <div className="flex items-center justify-between text-slate-300">
                    <span className="text-slate-400 text-[11px]">Hash Registro (SHA-256):</span>
                    <span className="text-sky-300 text-[11px] truncate max-w-xs" title={data.hash_sha256}>
                      {data.hash_sha256}
                    </span>
                  </div>
                  {data.hash_anterior && (
                    <div className="flex items-center justify-between text-slate-400 text-[11px]">
                      <span>Hash Anterior:</span>
                      <span className="truncate max-w-xs" title={data.hash_anterior}>
                        {data.hash_anterior}
                      </span>
                    </div>
                  )}
                </div>
              </div>
            </div>
          ) : null}
        </div>

        {/* Rodapé com Ações */}
        <div className="flex items-center justify-between px-6 py-4 border-t border-[#1E2D44] bg-[#0A101D]">
          <div className="text-[11px] text-slate-400 flex items-center gap-1.5">
            <FileText className="w-3.5 h-3.5 text-sky-400" />
            <span>Comprovante de Registro de Ponto do Trabalhador</span>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={handlePrint}
              className="py-2.5 px-4 bg-[#131E33] hover:bg-[#1E2D44] text-white rounded-xl text-xs font-semibold flex items-center gap-2 transition-all border border-[#1E2D44]"
            >
              <Printer className="w-4 h-4" />
              <span>Imprimir Comprovante</span>
            </button>
            <button
              onClick={onClose}
              className="py-2.5 px-4 bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold rounded-xl text-xs transition-all shadow-md shadow-sky-500/20"
            >
              Fechar
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
