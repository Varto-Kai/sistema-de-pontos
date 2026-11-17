import React, { useState } from 'react';
import { Camera, FileText, Image as ImageIcon, ShieldCheck, ZoomIn, Eye } from 'lucide-react';

interface MediaPreviewThumbnailProps {
  temAnexo?: boolean;
  tipoAnexo?: 'FOTO_FACIAL' | 'COMPROVANTE' | 'NENHUM';
  miniaturaUrl?: string | null;
  sigiloMedico?: boolean;
  colaboradorNome: string;
  titulo: string;
  onOpenLightbox?: (url: string, tipo: 'FOTO_FACIAL' | 'COMPROVANTE', titulo: string) => void;
}

export const MediaPreviewThumbnail: React.FC<MediaPreviewThumbnailProps> = ({
  temAnexo,
  tipoAnexo,
  miniaturaUrl,
  sigiloMedico,
  colaboradorNome,
  titulo,
  onOpenLightbox,
}) => {
  const [isHovered, setIsHovered] = useState(false);

  if (sigiloMedico) {
    return (
      <div
        className="inline-flex items-center gap-1.5 px-2 py-1 rounded-lg bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20 text-[10px] font-mono"
        title="Documento sob sigilo médico conforme Art. 11 da LGPD"
      >
        <ShieldCheck className="w-3.5 h-3.5 shrink-0" />
        <span>Sigilo LGPD</span>
      </div>
    );
  }

  if (!temAnexo || !miniaturaUrl || tipoAnexo === 'NENHUM') {
    return <span className="text-slate-300 dark:text-slate-600 font-mono text-xs">—</span>;
  }

  const isFacial = tipoAnexo === 'FOTO_FACIAL';

  return (
    <div className="relative inline-block">
      {/* Botão Thumbnail 40x40px */}
      <button
        type="button"
        onClick={() => onOpenLightbox?.(miniaturaUrl, isFacial ? 'FOTO_FACIAL' : 'COMPROVANTE', `${titulo} - ${colaboradorNome}`)}
        onMouseEnter={() => setIsHovered(true)}
        onMouseLeave={() => setIsHovered(false)}
        className="w-10 h-10 rounded-xl overflow-hidden border border-slate-200 dark:border-slate-700 bg-slate-100 dark:bg-[#131E33] hover:border-sky-500 dark:hover:border-sky-400 flex items-center justify-center relative group shadow-2xs transition-all cursor-pointer"
        title="Clique para ampliar / Hover para preview rápido"
      >
        {isFacial ? (
          <div className="flex flex-col items-center justify-center text-sky-600 dark:text-sky-400">
            <Camera className="w-4 h-4" />
            <span className="text-[8px] font-mono font-bold leading-none mt-0.5">BIO</span>
          </div>
        ) : (
          <div className="flex flex-col items-center justify-center text-emerald-600 dark:text-emerald-400">
            <FileText className="w-4 h-4" />
            <span className="text-[8px] font-mono font-bold leading-none mt-0.5">DOC</span>
          </div>
        )}
        <div className="absolute inset-0 bg-sky-600/20 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">
          <ZoomIn className="w-3.5 h-3.5 text-white drop-shadow-xs" />
        </div>
      </button>

      {/* Popover Flutuante no Hover */}
      {isHovered && (
        <div className="absolute z-50 bottom-full left-1/2 -translate-x-1/2 mb-2 p-2 rounded-2xl bg-white dark:bg-[#0D1524] border border-slate-200 dark:border-[#1E2D44] shadow-xl w-48 pointer-events-none animate-in fade-in zoom-in-95 duration-150">
          <div className="flex items-center gap-1.5 pb-1.5 border-b border-slate-100 dark:border-slate-800 text-[10px] font-mono font-bold text-slate-700 dark:text-slate-300">
            {isFacial ? (
              <>
                <Camera className="w-3 h-3 text-sky-500" />
                <span>Foto Facial (REP-P)</span>
              </>
            ) : (
              <>
                <FileText className="w-3 h-3 text-emerald-500" />
                <span>Comprovante Operacional</span>
              </>
            )}
          </div>
          <div className="py-2 flex flex-col items-center justify-center text-center">
            <div className="w-16 h-16 rounded-xl bg-slate-100 dark:bg-[#131E33] flex items-center justify-center mb-1 text-slate-400">
              <Eye className="w-6 h-6 text-sky-500" />
            </div>
            <span className="text-[11px] font-sans font-semibold text-slate-800 dark:text-slate-200 truncate max-w-full">
              {colaboradorNome}
            </span>
            <span className="text-[9px] font-mono text-slate-400 mt-0.5">Clique para abrir Lightbox</span>
          </div>
        </div>
      )}
    </div>
  );
};
