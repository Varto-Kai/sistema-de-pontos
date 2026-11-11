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
    <div className="card-taste relative overflow-hidden rounded-2xl bg-[#0F172A] dark:bg-[#090D16] p-6 text-white shadow-md shadow-slate-950/20 flex flex-col justify-between h-[235px] border border-slate-700/60 dark:border-slate-800 group">
      {/* Micro-textura de segurança criptográfica (linhas de reticulado de alta precisão) */}
      <div
        className="absolute inset-0 opacity-[0.07] pointer-events-none"
        style={{
          backgroundImage: 'radial-gradient(circle at 1px 1px, #ffffff 1px, transparent 0)',
          backgroundSize: '16px 16px',
        }}
      />
      {/* Halo de profundidade luminescente Cobalt & Orange */}
      <div className="absolute -right-16 -top-16 w-52 h-52 rounded-full bg-[#1F2DE6]/30 blur-3xl pointer-events-none group-hover:scale-110 transition-transform duration-700" />
      <div className="absolute left-1/3 -bottom-20 w-44 h-44 rounded-full bg-[#FF4800]/15 blur-3xl pointer-events-none" />

      {/* Top Header: Certificação Fiscal & QR/Token de Verificação */}
      <div className="relative z-10 flex items-start justify-between">
        <div>
          <div className="flex items-center gap-1.5 text-slate-300 text-[10px] font-mono uppercase tracking-widest">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
            <span>REP-P ICP-Brasil • Portaria 671</span>
          </div>
          <div className="text-xl font-bold font-display tracking-tight text-white mt-1">
            {regime}
          </div>
        </div>

        {/* Selo Criptográfico de Governança (em vez de chip bancário falso) */}
        <div
          className="relative w-9 h-9 rounded-xl bg-slate-800/90 border border-slate-600/70 flex items-center justify-center p-1.5 shadow-inner group-hover:border-blue-400/60 transition-colors"
          title="Autenticação Digital Verificada"
        >
          <Fingerprint className="w-5 h-5 text-blue-400 group-hover:text-emerald-300 transition-colors" />
        </div>
      </div>

      {/* Meio: Titular da Identidade & Hash de Encadeamento */}
      <div className="relative z-10 my-auto">
        <div className="text-[10px] text-slate-400 font-mono uppercase tracking-wider">
          Titular Autenticado
        </div>
        <div className="text-lg font-bold font-display text-white truncate max-w-[260px] tracking-tight">
          {nome}
        </div>
        <div className="text-xs text-slate-300 font-medium">
          {cargo} • Desde {dataAdmissao}
        </div>
      </div>

      {/* Rodapé: PIS, Matrícula & Assinatura Digital */}
      <div className="relative z-10 pt-3 border-t border-slate-700/60 flex items-center justify-between">
        <div className="flex items-center gap-5">
          <div>
            <div className="text-[9px] text-slate-400 font-mono uppercase">
              PIS / PASEP
            </div>
            <div className="font-mono text-xs font-semibold text-slate-200 tracking-wider">
              {pis}
            </div>
          </div>
          <div>
            <div className="text-[9px] text-slate-400 font-mono uppercase">
              Matrícula
            </div>
            <div className="font-mono text-xs font-semibold text-slate-200 tracking-wider">
              #{matricula}
            </div>
          </div>
        </div>

        {/* Hash Resumido do Ledger */}
        <div className="flex items-center gap-1.5 bg-slate-800/80 px-2 py-1 rounded-lg border border-slate-700/60 text-[10px] font-mono text-slate-300">
          <QrCode className="w-3 h-3 text-slate-400" />
          <span className="text-[9px] text-emerald-400">LEDGER-OK</span>
        </div>
      </div>
    </div>
  );
};
