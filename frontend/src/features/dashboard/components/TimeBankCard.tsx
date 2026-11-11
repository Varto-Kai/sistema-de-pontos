import React from 'react';
import { Clock, TrendingUp, TrendingDown, Calendar, ArrowUpRight } from 'lucide-react';
import { Link } from 'react-router-dom';

interface TimeBankCardProps {
  saldoFormatado?: string;
  isPositivo?: boolean;
  horasTrabalhadasMes?: string;
  horasPrevistasMes?: string;
  cicloCompensacao?: string;
  fechamentoFolha?: string;
}

export const TimeBankCard: React.FC<TimeBankCardProps> = ({
  saldoFormatado = '+08:30h',
  isPositivo = true,
  horasTrabalhadasMes = '168h 30m',
  horasPrevistasMes = '160h 00m',
  cicloCompensacao = 'Semestral (CCT 2026)',
  fechamentoFolha = '25/Nov',
}) => {
  return (
    <div className="relative overflow-hidden rounded-2xl bg-white dark:bg-slate-900 p-6 shadow-sm border border-slate-200/90 dark:border-slate-800 flex flex-col justify-between h-[235px] group hover:border-[#FF4800]/40 transition-colors duration-300">
      {/* Top Header: Saldo e Status */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-1.5 text-slate-500 text-[11px] font-mono uppercase tracking-wider">
            <Clock className="w-3.5 h-3.5 text-[#141CC9] dark:text-blue-400" />
            Saldo Banco de Horas
          </div>
          <div className="flex items-baseline gap-2 mt-1">
            <span
              className={`font-mono text-3xl font-extrabold tracking-tight ${
                isPositivo
                  ? 'text-[#46C655]'
                  : 'text-[#E95095]'
              }`}
            >
              {saldoFormatado}
            </span>
            <span
              className={`inline-flex items-center text-xs font-semibold px-2 py-0.5 rounded-full ${
                isPositivo
                  ? 'bg-emerald-50 dark:bg-emerald-950/50 text-[#46C655]'
                  : 'bg-rose-50 dark:bg-rose-950/50 text-[#E95095]'
              }`}
            >
              {isPositivo ? (
                <>
                  <TrendingUp className="w-3 h-3 mr-1 inline" /> Crédito
                </>
              ) : (
                <>
                  <TrendingDown className="w-3 h-3 mr-1 inline" /> Débito
                </>
              )}
            </span>
          </div>
        </div>

        {/* Chip Estilo Neutro */}
        <div className="w-10 h-8 rounded-md bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 flex items-center justify-center p-1">
          <div className="w-full h-full border border-slate-300 dark:border-slate-600 rounded-xs grid grid-cols-2 gap-0.5 opacity-60">
            <div className="border-r border-b border-slate-300 dark:border-slate-600" />
            <div className="border-b border-slate-300 dark:border-slate-600" />
            <div className="border-r border-slate-300 dark:border-slate-600" />
            <div />
          </div>
        </div>
      </div>

      {/* Meio: Comparativo Realizado vs Previsto */}
      <div className="my-auto grid grid-cols-2 gap-4 py-1">
        <div>
          <div className="text-[10px] text-slate-500 font-mono uppercase">
            Apurado no Mês
          </div>
          <div className="font-mono text-sm font-bold text-slate-900 dark:text-white">
            {horasTrabalhadasMes}
          </div>
        </div>
        <div>
          <div className="text-[10px] text-slate-500 font-mono uppercase">
            Meta Esperada
          </div>
          <div className="font-mono text-sm font-bold text-slate-600 dark:text-slate-400">
            {horasPrevistasMes}
          </div>
        </div>
      </div>

      {/* Rodapé: Ciclo & Link para o Espelho */}
      <div className="pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs">
        <div className="flex items-center gap-1.5 text-slate-500 text-[11px]" title={`Ciclo: ${cicloCompensacao}`}>
          <Calendar className="w-3.5 h-3.5 text-slate-400" />
          <span>Fechamento: <strong className="text-slate-700 dark:text-slate-300">{fechamentoFolha}</strong></span>
        </div>

        <Link
          to="/espelho"
          className="inline-flex items-center gap-1 font-semibold text-xs text-[#FF4800] hover:text-[#FF671C] transition-colors"
        >
          Ver Espelho
          <ArrowUpRight className="w-3.5 h-3.5" />
        </Link>
      </div>
    </div>
  );
};
