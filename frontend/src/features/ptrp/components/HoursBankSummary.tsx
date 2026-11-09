import React from 'react';
import { HoursBankResumo } from '../types';
import { Scale } from 'lucide-react';

interface HoursBankSummaryProps {
  bancoHoras?: HoursBankResumo;
  onSelectMember?: (id: number) => void;
}

export const HoursBankSummary: React.FC<HoursBankSummaryProps> = ({
  bancoHoras,
  onSelectMember,
}) => {
  const positivos = bancoHoras?.positivo || [];
  const negativos = bancoHoras?.negativo || [];
  const normais = bancoHoras?.normal || [];

  return (
    <div className="p-6 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#1A1A22] shadow-sm space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800/80">
        <div className="flex items-center gap-2">
          <Scale className="w-5 h-5 text-[#FF4800]" />
          <div>
            <h2 className="font-display font-bold text-base text-slate-900 dark:text-white">
              Resumo de Banco de Horas
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              Saldos acumulados da equipe na competência
            </p>
          </div>
        </div>
        <span className="text-[11px] font-mono font-medium px-2.5 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400">
          Nov / 2026
        </span>
      </div>

      <div className="space-y-3">
        {/* Seção 1: Crédito em Banco */}
        <div className="p-3.5 rounded-xl border border-[#46C655]/20 bg-[#46C655]/5 space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-[#46C655]" />
              <span className="text-xs font-bold text-slate-800 dark:text-slate-200">
                Crédito em Banco
              </span>
            </div>
            <span className="text-[11px] font-mono font-bold px-2 py-0.5 rounded-md bg-[#46C655]/20 text-[#217a2d] dark:text-[#79DCA6]">
              {positivos.length}
            </span>
          </div>

          {positivos.length > 0 ? (
            <div className="divide-y divide-[#46C655]/10 text-xs">
              {positivos.map((p) => (
                <div
                  key={p.id}
                  onClick={() => onSelectMember && onSelectMember(p.id)}
                  className="py-1.5 flex items-center justify-between cursor-pointer hover:opacity-80 transition"
                >
                  <div>
                    <span className="font-medium text-slate-900 dark:text-slate-100">{p.nome}</span>
                    <span className="text-[10px] text-slate-500 block">{p.cargo}</span>
                  </div>
                  <span className="font-mono font-bold text-[#059669] dark:text-emerald-400">
                    {p.saldo_formatado}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-[11px] text-slate-400 italic">Sem ocorrências</div>
          )}
        </div>

        {/* Seção 2: Débito em Banco */}
        <div className="p-3.5 rounded-xl border border-[#FF4800]/20 bg-[#FF4800]/5 space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-[#FF4800]" />
              <span className="text-xs font-bold text-slate-800 dark:text-slate-200">
                Débito em Banco
              </span>
            </div>
            <span className="text-[11px] font-mono font-bold px-2 py-0.5 rounded-md bg-[#FF4800]/20 text-[#FF4800]">
              {negativos.length}
            </span>
          </div>

          {negativos.length > 0 ? (
            <div className="divide-y divide-[#FF4800]/10 text-xs">
              {negativos.map((n) => (
                <div
                  key={n.id}
                  onClick={() => onSelectMember && onSelectMember(n.id)}
                  className="py-1.5 flex items-center justify-between cursor-pointer hover:opacity-80 transition"
                >
                  <div>
                    <span className="font-medium text-slate-900 dark:text-slate-100">{n.nome}</span>
                    <span className="text-[10px] text-slate-500 block">{n.cargo}</span>
                  </div>
                  <span className="font-mono font-bold text-rose-600 dark:text-rose-400">
                    {n.saldo_formatado}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-[11px] text-slate-400 italic">Sem ocorrências</div>
          )}
        </div>

        {/* Seção 3: Saldo Regular (Zerado) */}
        <div className="p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/40 space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-[#5646CE]" />
              <span className="text-xs font-bold text-slate-700 dark:text-slate-300">
                Saldo Regular (00:00)
              </span>
            </div>
            <span className="text-[11px] font-mono font-medium px-2 py-0.5 rounded-md bg-slate-200 dark:bg-slate-800 text-slate-600 dark:text-slate-400">
              {normais.length}
            </span>
          </div>

          {normais.length > 0 ? (
            <div className="divide-y divide-slate-100 dark:divide-slate-800 text-xs">
              {normais.map((norm) => (
                <div
                  key={norm.id}
                  onClick={() => onSelectMember && onSelectMember(norm.id)}
                  className="py-1.5 flex items-center justify-between cursor-pointer hover:opacity-80 transition"
                >
                  <div>
                    <span className="font-medium text-slate-800 dark:text-slate-200">{norm.nome}</span>
                    <span className="text-[10px] text-slate-500 block">{norm.cargo}</span>
                  </div>
                  <span className="font-mono text-slate-500">{norm.saldo_formatado}</span>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-[11px] text-slate-400 italic">Sem colaboradores com saldo regular</div>
          )}
        </div>
      </div>
    </div>
  );
};
