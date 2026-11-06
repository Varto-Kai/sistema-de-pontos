import React from 'react';
import { User, ShieldCheck, Award, Briefcase } from 'lucide-react';

export interface ColaboradorProfileCardProps {
  nome: string;
  email: string;
  colaboradorId?: number | null;
  cargo?: string;
  escalaTipo?: string;
  lgpdAceito?: boolean;
  className?: string;
}

export const ColaboradorProfileCard: React.FC<ColaboradorProfileCardProps> = ({
  nome,
  email,
  colaboradorId,
  cargo = 'Colaborador Efetivo',
  escalaTipo = '5x2 (44h Semanais)',
  lgpdAceito = true,
  className = '',
}) => {
  const initials = nome
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((n) => n[0])
    .join('')
    .toUpperCase();

  return (
    <div
      className={`rounded-2xl bg-white dark:bg-slate-900/90 border border-slate-200/80 dark:border-slate-800 p-5 shadow-sm backdrop-blur-sm ${className}`}
    >
      <div className="flex items-center gap-3.5 mb-4">
        {/* Avatar com Gradiente Institucional */}
        <div className="relative">
          <div className="w-13 h-13 rounded-2xl bg-gradient-to-tr from-[#141CC9] via-[#5646CE] to-[#FF4800] p-0.5 shadow-md">
            <div className="w-full h-full rounded-[14px] bg-slate-900 flex items-center justify-center text-white font-display font-bold text-base">
              {initials || <User className="w-5 h-5" />}
            </div>
          </div>
          <div
            className="absolute -bottom-1 -right-1 w-4 h-4 rounded-full bg-[#46C655] border-2 border-white dark:border-slate-900"
            title="Colaborador Ativo"
          />
        </div>

        {/* Informações Funcionais */}
        <div className="min-w-0 flex-1">
          <h2 className="font-display font-bold text-base text-slate-900 dark:text-white truncate">
            {nome}
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400 font-mono truncate">{email}</p>
          <div className="flex items-center gap-2 mt-1">
            <span className="text-[10px] font-mono px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
              Matrícula #{colaboradorId ? String(colaboradorId).padStart(4, '0') : '0001'}
            </span>
            <span className="text-[10px] font-mono text-[#46C655] font-semibold">Ativo</span>
          </div>
        </div>
      </div>

      {/* Detalhes de Cargo e Escala */}
      <div className="space-y-1.5 pt-3 border-t border-slate-100 dark:border-slate-800/80 text-xs font-mono">
        <div className="flex items-center justify-between text-slate-600 dark:text-slate-400">
          <span className="flex items-center gap-1.5 text-slate-400">
            <Briefcase className="w-3.5 h-3.5" />
            <span>Cargo:</span>
          </span>
          <span className="font-semibold text-slate-800 dark:text-slate-200">{cargo}</span>
        </div>

        <div className="flex items-center justify-between text-slate-600 dark:text-slate-400">
          <span className="flex items-center gap-1.5 text-slate-400">
            <Award className="w-3.5 h-3.5" />
            <span>Escala:</span>
          </span>
          <span className="font-semibold text-slate-800 dark:text-slate-200">{escalaTipo}</span>
        </div>
      </div>

      {/* Selo de Conformidade LGPD */}
      {lgpdAceito && (
        <div className="mt-3.5 p-2 rounded-xl bg-[#46C655]/10 border border-[#46C655]/20 flex items-center gap-2 text-[10px] text-[#288333] dark:text-[#79DCA6] font-mono">
          <ShieldCheck className="w-3.5 h-3.5 shrink-0" />
          <span>LGPD Art. 7º • Registro exclusivamente probatório fiscal</span>
        </div>
      )}
    </div>
  );
};
