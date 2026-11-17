import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { X, ZoomIn, ZoomOut, Download, ShieldCheck, Camera, FileText, Printer } from 'lucide-react';
import { apiClient } from '@/core/api/client';

interface MediaLightboxModalProps {
  isOpen: boolean;
  onClose: () => void;
  mediaUrl: string | null;
  tipo: 'FOTO_FACIAL' | 'COMPROVANTE';
  titulo: string;
}

export const MediaLightboxModal: React.FC<MediaLightboxModalProps> = ({
  isOpen,
  onClose,
  mediaUrl,
  tipo,
  titulo,
}) => {
  const [zoomLevel, setZoomLevel] = useState<number>(1);

  // Se for batida facial com comprovante visual, podemos buscar os detalhes oficiais
  const isFacial = tipo === 'FOTO_FACIAL';
  const { data: facialData, isLoading } = useQuery({
    queryKey: ['media-lightbox', mediaUrl],
    queryFn: () => (mediaUrl ? apiClient<any>(mediaUrl) : null),
    enabled: isOpen && !!mediaUrl && isFacial,
  });

  if (!isOpen || !mediaUrl) return null;

  const handleZoomIn = () => setZoomLevel((prev) => Math.min(prev + 0.25, 2.5));
  const handleZoomOut = () => setZoomLevel((prev) => Math.max(prev - 0.25, 0.75));
  const handlePrint = () => window.print();

  const fotoSrc = facialData?.foto_base64;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-xs animate-in fade-in duration-200">
      <div className="relative w-full max-w-2xl rounded-3xl bg-white dark:bg-[#0D1524] border border-slate-200 dark:border-[#1E2D44] shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">
        {/* Header do Lightbox */}
        <div className="px-6 py-4 border-b border-slate-200 dark:border-[#1E2D44] flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <span className="p-1.5 rounded-lg bg-sky-500/10 text-sky-600 dark:text-sky-400">
              {isFacial ? <Camera className="w-4 h-4" /> : <FileText className="w-4 h-4" />}
            </span>
            <div>
              <h3 className="font-display font-bold text-sm text-slate-900 dark:text-white truncate max-w-md">
                {titulo}
              </h3>
              <p className="text-[11px] font-mono text-slate-400">
                {isFacial ? 'Auditoria de Biometria Facial (REP-P)' : 'Documento Anexo / Recibo de Ponto'}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={handleZoomOut}
              className="p-1.5 rounded-xl text-slate-500 hover:bg-slate-100 dark:hover:bg-[#1E2D44] cursor-pointer"
              title="Diminuir Zoom"
            >
              <ZoomOut className="w-4 h-4" />
            </button>
            <span className="text-[10px] font-mono font-bold text-slate-400 w-10 text-center">
              {Math.round(zoomLevel * 100)}%
            </span>
            <button
              type="button"
              onClick={handleZoomIn}
              className="p-1.5 rounded-xl text-slate-500 hover:bg-slate-100 dark:hover:bg-[#1E2D44] cursor-pointer"
              title="Aumentar Zoom"
            >
              <ZoomIn className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={handlePrint}
              className="p-1.5 rounded-xl text-slate-500 hover:bg-slate-100 dark:hover:bg-[#1E2D44] cursor-pointer ml-1"
              title="Imprimir Comprovante"
            >
              <Printer className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={onClose}
              className="p-1.5 rounded-xl text-slate-400 hover:text-rose-500 hover:bg-slate-100 dark:hover:bg-[#1E2D44] cursor-pointer ml-2"
              title="Fechar (Esc)"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Área Central de Visualização */}
        <div className="p-6 flex-1 overflow-auto flex items-center justify-center bg-slate-50/50 dark:bg-[#070B14]">
          {isLoading ? (
            <div className="py-12 text-center text-slate-400 font-mono text-xs">
              Carregando registro fotográfico...
            </div>
          ) : isFacial && fotoSrc ? (
            <div
              className="transition-transform duration-150 origin-center flex flex-col items-center"
              style={{ transform: `scale(${zoomLevel})` }}
            >
              <img
                src={fotoSrc}
                alt="Foto Facial da Marcação"
                className="max-h-[360px] rounded-2xl border border-slate-200 dark:border-slate-800 shadow-md object-contain"
              />
              {facialData?.reconhecimento_facial_score && (
                <div className="mt-3 px-3 py-1 rounded-full bg-sky-500/10 text-sky-600 dark:text-sky-300 border border-sky-500/20 text-[11px] font-mono font-bold">
                  Score Facial: {Math.round(facialData.reconhecimento_facial_score * 100)}% Match
                </div>
              )}
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center py-8 text-center max-w-sm">
              <div className="p-4 rounded-2xl bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 mb-3">
                <FileText className="w-10 h-10" />
              </div>
              <h4 className="font-bold text-sm text-slate-800 dark:text-slate-200">
                Documento Anexo Disponível
              </h4>
              <p className="text-xs text-slate-400 mt-1 mb-4 leading-relaxed">
                Este comprovante foi apresentado na esteira do PTRP para validação do apontamento de jornada.
              </p>
              <a
                href={mediaUrl}
                target="_blank"
                rel="noreferrer"
                download
                className="btn-pressable px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-500 text-white font-bold text-xs inline-flex items-center gap-1.5 shadow-xs cursor-pointer"
              >
                <Download className="w-4 h-4" />
                Baixar / Visualizar em Nova Aba
              </a>
            </div>
          )}
        </div>

        {/* Footer Informativo */}
        <div className="px-6 py-3 border-t border-slate-200 dark:border-[#1E2D44] flex items-center justify-between text-[11px] font-mono text-slate-400 bg-slate-50/70 dark:bg-[#131E33]/40">
          <div className="flex items-center gap-1.5">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-500" />
            <span>Registro Auditado sob Portaria MTP nº 671/2021</span>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="text-xs font-semibold text-slate-500 hover:text-slate-900 dark:hover:text-white cursor-pointer"
          >
            Fechar
          </button>
        </div>
      </div>
    </div>
  );
};
