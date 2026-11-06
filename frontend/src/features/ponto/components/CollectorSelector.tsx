import React from 'react';
import { Smartphone, Globe, Monitor, Radio } from 'lucide-react';
import { CollectorType } from '../types';

interface CollectorOption {
  type: CollectorType;
  label: string;
  sublabel: string;
  icon: React.ComponentType<{ className?: string }>;
}

const COLLECTORS: CollectorOption[] = [
  {
    type: '01',
    label: '01 • App',
    sublabel: 'Mobile Tangerino',
    icon: Smartphone,
  },
  {
    type: '02',
    label: '02 • Web',
    sublabel: 'Navegador Web',
    icon: Globe,
  },
  {
    type: '03',
    label: '03 • Desk',
    sublabel: 'Desktop Corporativo',
    icon: Monitor,
  },
];

export interface CollectorSelectorProps {
  selected: CollectorType;
  onChange: (collector: CollectorType) => void;
  className?: string;
  disabled?: boolean;
}

export const CollectorSelector: React.FC<CollectorSelectorProps> = ({
  selected,
  onChange,
  className = '',
  disabled = false,
}) => {
  return (
    <div
      className={`rounded-2xl bg-white dark:bg-slate-900/90 border border-slate-200/80 dark:border-slate-800 p-5 shadow-sm backdrop-blur-sm ${className}`}
    >
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-[#141CC9]/10 dark:bg-[#141CC9]/20 flex items-center justify-center text-[#141CC9]">
            <Radio className="w-4 h-4 text-[#141CC9] dark:text-indigo-400" />
          </div>
          <div>
            <h3 className="font-display font-bold text-sm text-slate-900 dark:text-white">
              Coletores Homologados
            </h3>
            <p className="text-[11px] text-slate-500 font-mono">
              Portaria MTP 671/2021 • Art. 74
            </p>
          </div>
        </div>

        <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
          Tipo {selected}
        </span>
      </div>

      <div className="grid grid-cols-3 gap-2.5">
        {COLLECTORS.map((c) => {
          const Icon = c.icon;
          const isActive = selected === c.type;
          return (
            <button
              key={c.type}
              type="button"
              disabled={disabled}
              onClick={() => onChange(c.type)}
              className={`flex flex-col items-center justify-center p-3 rounded-xl border text-center transition-all cursor-pointer ${
                isActive
                  ? 'border-[#FF4800] bg-[#FF4800]/10 text-[#FF4800] dark:bg-[#FF4800]/15 dark:border-[#FF4800] ring-1 ring-[#FF4800]/30 shadow-sm'
                  : 'border-slate-200/90 dark:border-slate-800 bg-white dark:bg-slate-800/40 text-slate-600 dark:text-slate-400 hover:border-[#FF4800]/40 hover:text-slate-900 dark:hover:text-slate-200'
              } ${disabled ? 'opacity-50 cursor-not-allowed' : ''}`}
            >
              <Icon
                className={`w-5 h-5 mb-1.5 ${
                  isActive ? 'text-[#FF4800]' : 'text-slate-400 dark:text-slate-500'
                }`}
              />
              <span className="text-xs font-semibold font-display tracking-tight block">
                {c.label}
              </span>
              <span className="text-[10px] text-slate-400 font-mono tracking-tight block mt-0.5">
                {c.sublabel}
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
};
