import React from 'react';
import { Clock, TrendingUp, Hourglass, ShieldCheck, ShieldAlert } from 'lucide-react';

interface ManagerMetricCardsProps {
  ajustesPendentes: number;
  saldoPositivo: number;
  saldoDevedor: number;
  nsrTotal: number;
  cadeiaIntegra?: boolean;
  isLoading?: boolean;
  onFilterAjustes?: () => void;
}

export const ManagerMetricCards: React.FC<ManagerMetricCardsProps> = ({
  ajustesPendentes,
  saldoPositivo,
  saldoDevedor,
  nsrTotal,
  cadeiaIntegra = true,
  isLoading = false,
  onFilterAjustes,
}) => {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
      {/* CARD 1: Ajustes Pendentes (Tinted Card com gradiente de malha suave) */}
      <div
        onClick={onFilterAjustes}
        className="p-5 rounded-2xl border border-[#46C655]/30 flex flex-col justify-between transition-all hover:scale-[1.01] hover:shadow-md cursor-pointer"
        style={{
          background: 'linear-gradient(135deg, rgba(70, 198, 85, 0.18), rgba(121, 220, 166, 0.08))',
        }}
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-[#46C655] text-white flex items-center justify-center shadow-sm">
              <Clock className="w-4 h-4" />
            </div>
            <span className="text-xs font-bold text-slate-800 dark:text-slate-100 font-sans">
              Ajustes Pendentes
            </span>
          </div>
          <span className="text-[10px] font-semibold px-2.5 py-0.5 rounded-full bg-white/80 dark:bg-slate-800/80 text-slate-700 dark:text-slate-200">
            PTRP
          </span>
        </div>

        <div className="pt-4 flex items-baseline justify-between">
          <div>
            <span className="text-3xl font-extrabold font-display tnum text-slate-900 dark:text-white">
              {isLoading ? '...' : ajustesPendentes}
            </span>
            <span className="text-xs text-slate-600 dark:text-slate-400 ml-1">solicitações</span>
          </div>
          <span
            className={`text-[11px] font-semibold px-2.5 py-0.5 rounded-full font-mono ${
              ajustesPendentes > 0
                ? 'bg-[#FF4800]/15 text-[#FF4800] dark:bg-[#FF4800]/25 dark:text-orange-400'
                : 'bg-[#46C655]/20 text-[#1e6b28] dark:text-[#79DCA6]'
            }`}
          >
            {ajustesPendentes > 0 ? 'requer decisão' : 'fila em dia'}
          </span>
        </div>
      </div>

      {/* CARD 2: Saldo Positivo (Crédito) */}
      <div className="p-5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#1A1A22] shadow-sm flex flex-col justify-between transition-all hover:scale-[1.01]">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-[#46C655]/15 text-[#46C655] flex items-center justify-center">
              <TrendingUp className="w-4 h-4" />
            </div>
            <span className="text-xs font-bold text-slate-700 dark:text-slate-300 font-sans">
              Saldo Positivo
            </span>
          </div>
          <span className="text-[10px] font-semibold px-2.5 py-0.5 rounded-full bg-[#46C655]/10 text-[#46C655]">
            Crédito
          </span>
        </div>

        <div className="pt-4 flex items-baseline justify-between">
          <div>
            <span className="text-3xl font-extrabold font-display tnum text-slate-900 dark:text-white">
              {isLoading ? '...' : saldoPositivo}
            </span>
            <span className="text-xs text-slate-500 ml-1">colaboradores</span>
          </div>
          <span className="text-[11px] font-mono font-medium text-slate-400">Banco 5x2</span>
        </div>
      </div>

      {/* CARD 3: Saldo Devedor (Atenção / Débito) */}
      <div className="p-5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#1A1A22] shadow-sm flex flex-col justify-between transition-all hover:scale-[1.01]">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-[#FF4800]/12 text-[#FF4800] flex items-center justify-center">
              <Hourglass className="w-4 h-4" />
            </div>
            <span className="text-xs font-bold text-slate-700 dark:text-slate-300 font-sans">
              Saldo Devedor
            </span>
          </div>
          <span className="text-[10px] font-semibold px-2.5 py-0.5 rounded-full bg-[#FF4800]/10 text-[#FF4800]">
            Atenção
          </span>
        </div>

        <div className="pt-4 flex items-baseline justify-between">
          <div>
            <span className="text-3xl font-extrabold font-display tnum text-slate-900 dark:text-white">
              {isLoading ? '...' : saldoDevedor}
            </span>
            <span className="text-xs text-slate-500 ml-1">colaboradores</span>
          </div>
          <span className="text-[11px] font-mono font-medium text-slate-400">Compensar</span>
        </div>
      </div>

      {/* CARD 4: Cadeia SHA-256 (Integridade Fiscal) */}
      <div className="p-5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#1A1A22] shadow-sm flex flex-col justify-between transition-all hover:scale-[1.01]">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div
              className={`w-9 h-9 rounded-xl flex items-center justify-center ${
                cadeiaIntegra ? 'bg-[#5646CE]/12 text-[#5646CE]' : 'bg-rose-500/12 text-rose-500'
              }`}
            >
              {cadeiaIntegra ? <ShieldCheck className="w-4 h-4" /> : <ShieldAlert className="w-4 h-4" />}
            </div>
            <span className="text-xs font-bold text-slate-700 dark:text-slate-300 font-sans">
              Cadeia SHA-256
            </span>
          </div>
          <span
            className={`text-[10px] font-semibold px-2.5 py-0.5 rounded-full ${
              cadeiaIntegra
                ? 'bg-[#46C655]/10 text-[#46C655]'
                : 'bg-rose-500/15 text-rose-500'
            }`}
          >
            {cadeiaIntegra ? '100% Íntegra' : 'Inconsistência'}
          </span>
        </div>

        <div className="pt-4 flex items-baseline justify-between">
          <div>
            <span className="text-3xl font-extrabold font-display tnum text-slate-900 dark:text-white">
              {isLoading ? '...' : nsrTotal}
            </span>
            <span className="text-xs text-slate-500 ml-1">NSRs</span>
          </div>
          <span className="text-[11px] font-mono font-medium text-[#5646CE] dark:text-indigo-400">
            Verificados
          </span>
        </div>
      </div>
    </div>
  );
};
