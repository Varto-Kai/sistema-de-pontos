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
  saldoFormatado = '+14:20h',
  isPositivo = true,
  horasTrabalhadasMes = '174h 30m',
  horasPrevistasMes = '160h 00m',
  cicloCompensacao = 'Semestral (CCT 2026)',
  fechamentoFolha = '25/Nov',
}) => {
  // Percentual de jornada atingido (ex: 174.5 / 160 = 109%)
  const progressoPercent = Math.min(100, Math.round((174.5 / 160) * 100));

  return (
    <div className="card-taste relative overflow-hidden rounded-2xl bg-white dark:bg-[#0E1422] p-6 shadow-sm border border-slate-200/90 dark:border-slate-800 flex flex-col justify-between h-[235px] group hover:border-[#1F2DE6]/40 transition-all duration-200">
      {/* Top Header: Saldo e Status */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-1.5 text-slate-500 dark:text-slate-400 text-[10px] font-mono uppercase tracking-widest">
            <Clock className="w-3.5 h-3.5 text-[#1F2DE6] dark:text-blue-400" />
            <span>Banco de Horas • Balanço</span>
          </div>
          <div className="flex items-baseline gap-2.5 mt-1.5">
            <span
              className={`font-mono text-3xl font-bold tracking-tight ${
                isPositivo
                  ? 'text-emerald-600 dark:text-emerald-400'
                  : 'text-rose-600 dark:text-rose-400'
              }`}
            >
              {saldoFormatado}
            </span>
            <span
              className={`inline-flex items-center text-[11px] font-semibold font-mono px-2 py-0.5 rounded-full border ${
                isPositivo
                  ? 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800'
                  : 'bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 border-rose-200 dark:border-rose-800'
              }`}
            >
              {isPositivo ? (
                <>
                  <TrendingUp className="w-3 h-3 mr-1 inline" /> Crédito CLT
                </>
              ) : (
                <>
                  <TrendingDown className="w-3 h-3 mr-1 inline" /> Débito
                </>
              )}
            </span>
          </div>
        </div>

        {/* Indicador de Saúde de Jornada */}
        <div className="flex flex-col items-end">
          <span className="text-[10px] font-mono text-slate-400 uppercase">Ciclo Ativo</span>
          <span className="text-xs font-semibold text-slate-700 dark:text-slate-300">
            {cicloCompensacao.split(' ')[0]}
          </span>
        </div>
      </div>

      {/* Meio: Comparativo Realizado vs Previsto + Barra de Progresso */}
      <div className="my-auto py-1">
        <div className="grid grid-cols-2 gap-4 pb-2">
          <div>
            <div className="text-[9px] text-slate-400 font-mono uppercase">
              Apurado no Mês
            </div>
            <div className="font-mono text-sm font-bold text-slate-900 dark:text-white">
              {horasTrabalhadasMes}
            </div>
          </div>
          <div>
            <div className="text-[9px] text-slate-400 font-mono uppercase">
              Meta Prevista
            </div>
            <div className="font-mono text-sm font-semibold text-slate-600 dark:text-slate-400">
              {horasPrevistasMes}
            </div>
          </div>
        </div>

        {/* Barra de Progresso Fina de Engenharia */}
        <div className="w-full bg-slate-100 dark:bg-slate-800/80 rounded-full h-1.5 overflow-hidden">
          <div
            className="h-full rounded-full bg-gradient-to-r from-[#1F2DE6] to-emerald-500 transition-all duration-500"
            style={{ width: `${progressoPercent}%` }}
          />
        </div>
      </div>

      {/* Rodapé: Ciclo & Link para o Espelho */}
      <div className="pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs">
        <div className="flex items-center gap-1.5 text-slate-500 dark:text-slate-400 text-[11px]">
          <Calendar className="w-3.5 h-3.5 text-slate-400" />
          <span>Fechamento: <strong className="text-slate-800 dark:text-slate-200 font-mono">{fechamentoFolha}</strong></span>
        </div>

        <Link
          to="/espelho"
          className="inline-flex items-center gap-1 font-semibold text-xs text-[#1F2DE6] dark:text-blue-400 hover:text-[#1622BF] dark:hover:text-blue-300 group-hover:translate-x-0.5 transition-all"
        >
          <span>Abrir Espelho</span>
          <ArrowUpRight className="w-3.5 h-3.5" />
        </Link>
      </div>
    </div>
  );
};
