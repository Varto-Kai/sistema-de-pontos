import React from 'react';
import { ShieldCheck } from 'lucide-react';

interface EmployeeBadgeCardProps {
  nome: string;
  cargo?: string;
  matricula?: string | number;
  pis?: string;
  regime?: string;
  dataAdmissao?: string;
}

export const EmployeeBadgeCard: React.FC<EmployeeBadgeCardProps> = ({
  nome,
  cargo = 'Colaborador',
  matricula = '0001',
  pis = '123.45678.90-1',
  regime = 'CLT • 44h',
  dataAdmissao = '01/2024',
}) => {
  return (
    <div className="relative overflow-hidden rounded-2xl bg-gradient-to-tr from-[#141CC9] via-[#2A37E5] to-[#5646CE] p-6 text-white shadow-xl shadow-blue-900/20 flex flex-col justify-between h-[235px] border border-white/10 group">
      {/* Detalhes de iluminação e malha de fundo (Anti-Slop) */}
      <div className="absolute -right-12 -top-12 w-48 h-48 rounded-full bg-white/10 blur-2xl pointer-events-none group-hover:scale-125 transition-transform duration-700" />
      <div className="absolute right-0 bottom-0 w-36 h-36 rounded-full bg-[#E95095]/15 blur-2xl pointer-events-none" />

      {/* Top Header: Tipo de Documento & Chip Smartcard */}
      <div className="relative z-10 flex items-start justify-between">
        <div>
          <div className="flex items-center gap-1.5 text-blue-200 text-[11px] font-mono uppercase tracking-widest">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-300" />
            Crachá Digital REP-P
          </div>
          <div className="text-xl font-bold font-display tracking-tight text-white mt-0.5">
            {regime}
          </div>
        </div>

        {/* Chip Estilo BankDash */}
        <div className="relative w-10 h-8 rounded-md bg-gradient-to-br from-amber-200 via-amber-300 to-amber-500 shadow-inner flex items-center justify-center p-1 border border-amber-100/60">
          <div className="w-full h-full border border-amber-700/30 rounded-xs grid grid-cols-2 gap-0.5">
            <div className="border-r border-b border-amber-700/30" />
            <div className="border-b border-amber-700/30" />
            <div className="border-r border-amber-700/30" />
            <div />
          </div>
        </div>
      </div>

      {/* Meio: Nome do Titular & Cargo */}
      <div className="relative z-10 my-auto">
        <div className="text-[10px] text-blue-200 font-mono uppercase tracking-wider">
          Titular
        </div>
        <div className="text-lg font-bold font-display text-white truncate max-w-[260px]">
          {nome}
        </div>
        <div className="text-xs text-blue-100/80 font-medium">
          {cargo} • Desde {dataAdmissao}
        </div>
      </div>

      {/* Rodapé: PIS/Matrícula em DM Mono & Logo Kairós */}
      <div className="relative z-10 pt-3 border-t border-white/15 flex items-center justify-between">
        <div className="flex items-center gap-6">
          <div>
            <div className="text-[9px] text-blue-200 font-mono uppercase">
              PIS / PASEP
            </div>
            <div className="font-mono text-xs font-semibold text-white tracking-wider">
              {pis}
            </div>
          </div>
          <div>
            <div className="text-[9px] text-blue-200 font-mono uppercase">
              Matrícula
            </div>
            <div className="font-mono text-xs font-semibold text-white tracking-wider">
              #{matricula}
            </div>
          </div>
        </div>

        {/* Marca d'água Kairós */}
        <div className="flex items-center gap-1.5 opacity-80">
          <div className="w-5 h-5 rounded-md bg-white/20 flex items-center justify-center text-[10px] font-black font-display">
            K
          </div>
          <span className="font-display font-bold text-xs tracking-tight">Kairós</span>
        </div>
      </div>
    </div>
  );
};
