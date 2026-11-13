import React, { useState } from 'react';
import { HelpCircle, Scale } from 'lucide-react';
import type { TextoLegal } from '../types';

interface LegalTooltipProps {
  info: TextoLegal;
  badgeLabel?: string;
  variant?: 'danger' | 'warning' | 'info' | 'neutral';
}

export const LegalTooltip: React.FC<LegalTooltipProps> = ({
  info,
  badgeLabel,
  variant = 'info',
}) => {
  const [isOpen, setIsOpen] = useState(false);

  const variantStyles = {
    danger: 'bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/20 hover:bg-rose-500/20',
    warning: 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/20 hover:bg-amber-500/20',
    info: 'bg-sky-500/10 text-sky-600 dark:text-sky-400 border-sky-500/20 hover:bg-sky-500/20',
    neutral: 'bg-slate-500/10 text-slate-600 dark:text-slate-400 border-slate-500/20 hover:bg-slate-500/20',
  };

  return (
    <div
      className="relative inline-block"
      onMouseEnter={() => setIsOpen(true)}
      onMouseLeave={() => setIsOpen(false)}
      onFocus={() => setIsOpen(true)}
      onBlur={() => setIsOpen(false)}
    >
      <button
        type="button"
        className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 text-xs font-mono font-medium rounded-full border transition-all cursor-help focus:outline-hidden focus:ring-2 focus:ring-sky-500/40 ${variantStyles[variant]}`}
        aria-label={`Informação legal sobre ${info.artigo}`}
      >
        {badgeLabel && <span>{badgeLabel}</span>}
        <HelpCircle className="w-3.5 h-3.5 opacity-80 shrink-0" />
      </button>

      {isOpen && (
        <div
          role="tooltip"
          className="absolute z-50 bottom-full left-1/2 -translate-x-1/2 mb-2 w-72 sm:w-80 p-3.5 bg-white dark:bg-[#0D1524] border border-sky-500/30 dark:border-sky-500/40 rounded-2xl shadow-2xl backdrop-blur-md text-left transition-all duration-150 animate-in fade-in zoom-in-95 pointer-events-none"
        >
          {/* Header com Ícone da Balança e Artigo */}
          <div className="flex items-center gap-2 pb-2 mb-2 border-b border-slate-100 dark:border-[#1E2D44]">
            <span className="p-1.5 rounded-lg bg-sky-500/10 text-sky-600 dark:text-sky-400">
              <Scale className="w-4 h-4" />
            </span>
            <div className="flex-1 min-w-0">
              <span className="inline-block text-[11px] font-mono font-bold text-sky-600 dark:text-sky-400 uppercase tracking-wider">
                {info.artigo}
              </span>
            </div>
          </div>

          {/* Título da Norma */}
          <h5 className="text-xs font-display font-bold text-slate-900 dark:text-white mb-1 leading-snug">
            {info.titulo}
          </h5>

          {/* Texto Oficial da Lei */}
          <p className="text-[11px] text-slate-600 dark:text-slate-300 leading-relaxed font-sans">
            {info.texto}
          </p>

          {/* Seta do Tooltip */}
          <div className="absolute top-full left-1/2 -translate-x-1/2 -mt-px w-2 h-2 bg-white dark:bg-[#0D1524] border-r border-b border-sky-500/30 dark:border-sky-500/40 rotate-45" />
        </div>
      )}
    </div>
  );
};
