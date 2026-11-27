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
    danger: 'bg-[var(--danger)]/10 text-[var(--danger)] border-[var(--danger)]/35 hover:bg-[var(--danger)]/20',
    warning: 'bg-[var(--warn)]/10 text-[var(--warn)] border-[var(--warn)]/35 hover:bg-[var(--warn)]/20',
    info: 'bg-[var(--info)]/10 text-[var(--info)] border-[var(--info)]/35 hover:bg-[var(--info)]/20',
    neutral: 'bg-[var(--p-surface)] text-[var(--p-muted)] border-[var(--p-line)] hover:text-[var(--p-ink)]',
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
        className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 text-xs t-mono font-medium rounded-[var(--r-btn)] border transition-colors cursor-help focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)] ${variantStyles[variant]}`}
        aria-label={`Informação legal sobre ${info.artigo}`}
      >
        {badgeLabel && <span>{badgeLabel}</span>}
        <HelpCircle className="w-3.5 h-3.5 opacity-80 shrink-0" />
      </button>

      {isOpen && (
        <div
          role="tooltip"
          className="absolute z-50 bottom-full left-1/2 -translate-x-1/2 mb-2 w-72 sm:w-80 p-3.5 bg-[var(--p-card)] border border-[var(--p-line-strong)] rounded-[var(--r-lg)] shadow-[var(--shadow-float)] text-left pointer-events-none"
        >
          <div className="flex items-center gap-2 pb-2 mb-2 border-b border-[var(--p-line)]">
            <span className="p-1.5 rounded-[var(--r-sm)] bg-[var(--p-surface)] border border-[var(--p-line)] text-[var(--p-accent)]">
              <Scale className="w-4 h-4" />
            </span>
            <div className="flex-1 min-w-0">
              <span className="inline-block t-label text-[var(--p-accent)]">
                {info.artigo}
              </span>
            </div>
          </div>

          <h5 className="text-xs font-semibold text-[var(--p-ink)] mb-1 leading-snug">
            {info.titulo}
          </h5>

          <p className="text-[11px] text-[var(--p-muted)] leading-relaxed">
            {info.texto}
          </p>

          <div className="absolute top-full left-1/2 -translate-x-1/2 -mt-px w-2 h-2 bg-[var(--p-card)] border-r border-b border-[var(--p-line-strong)] rotate-45" />
        </div>
      )}
    </div>
  );
};
