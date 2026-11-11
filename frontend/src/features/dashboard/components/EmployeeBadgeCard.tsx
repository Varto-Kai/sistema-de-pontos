import React from 'react';
import { ShieldCheck, Fingerprint, QrCode } from 'lucide-react';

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
  cargo = 'Liderança de Operações',
  matricula = '0042',
  pis = '123.45678.90-1',
  regime = 'CLT • Liderança',
  dataAdmissao = '01/2024',
}) => {
  return (
    <div className="card-taste relative overflow-hidden rounded-2xl bg-white dark:bg-[#111622] p-6 shadow-xs border border-slate-200/90 dark:border-slate-800 flex flex-col justify-between h-[235px] group">
      {/* Top Header: Certificação Fiscal & Selo Digital */}
      <div className="relative z-10 flex items-start justify-between">
        <div>
          <div className="flex items-center gap-1.5 text-slate-500 dark:text-slate-400 text-[10px] font-mono uppercase tracking-widest">
            <ShieldCheck className="w-3.5 h-3.5 text-[#1F2DE6] dark:text-blue-400 shrink-0" />
            <span>REP-P ICP-Brasil • Portaria 671</span>
          </div>
          <div className="text-xl font-bold font-display tracking-tight text-slate-900 dark:text-white mt-1">
            {regime}
          </div>
        </div>

        {/* Selo Criptográfico de Governança */}
        <div
          className="relative w-9 h-9 rounded-xl bg-slate-100 dark:bg-slate-800/80 border border-slate-200/80 dark:border-slate-700/60 flex items-center justify-center p-1.5 shadow-2xs group-hover:border-[#1F2DE6]/50 transition-colors"
          title="Autenticação Digital Verificada"
        >
          <Fingerprint className="w-5 h-5 text-slate-600 dark:text-slate-300 group-hover:text-[#1F2DE6] dark:group-hover:text-blue-400 transition-colors" />
        </div>
      </div>

      {/* Meio: Titular da Identidade */}
      <div className="relative z-10 my-auto">
        <div className="text-[10px] text-slate-400 font-mono uppercase tracking-wider">
          Titular Autenticado
        </div>
        <div className="text-lg font-bold font-display text-slate-900 dark:text-white truncate max-w-[260px] tracking-tight">
          {nome}
        </div>
        <div className="text-xs text-slate-500 dark:text-slate-400 font-medium">
          {cargo} • Desde {dataAdmissao}
        </div>
      </div>

      {/* Rodapé: PIS, Matrícula & Assinatura Digital */}
      <div className="relative z-10 pt-3 border-t border-slate-100 dark:border-slate-800/80 flex items-center justify-between">
        <div className="flex items-center gap-5">
          <div>
            <div className="text-[9px] text-slate-400 font-mono uppercase">
              PIS / PASEP
            </div>
            <div className="font-mono text-xs font-semibold text-slate-800 dark:text-slate-200 tracking-wider">
              {pis}
            </div>
          </div>
          <div>
            <div className="text-[9px] text-slate-400 font-mono uppercase">
              Matrícula
            </div>
            <div className="font-mono text-xs font-semibold text-slate-800 dark:text-slate-200 tracking-wider">
              #{matricula}
            </div>
          </div>
        </div>

        {/* Hash Resumido do Ledger */}
        <div className="flex items-center gap-1.5 bg-slate-50 dark:bg-slate-800/60 px-2 py-1 rounded-lg border border-slate-200/80 dark:border-slate-700/60 text-[10px] font-mono text-slate-600 dark:text-slate-300">
          <QrCode className="w-3 h-3 text-slate-400" />
          <span className="text-[9px] font-semibold text-[#1F2DE6] dark:text-blue-400">LEDGER-OK</span>
        </div>
      </div>
    </div>
  );
};
