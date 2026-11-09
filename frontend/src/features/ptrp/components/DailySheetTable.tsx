import React from 'react';
import { DailySheetResponse, DailySheetDia } from '../types';
import { PlusCircle, FileText, CheckCircle2, AlertTriangle, XCircle } from 'lucide-react';

interface DailySheetTableProps {
  sheetData?: DailySheetResponse;
  colaboradores: Array<{ id: number; nome: string; matricula?: string; cargo?: string }>;
  selectedColaboradorId: number;
  competencia: string;
  onSelectColaborador: (id: number) => void;
  onSelectCompetencia: (comp: string) => void;
  onOpenNovoAjuste?: (dataDefault?: string) => void;
  isLoading?: boolean;
}

export const formatMinutes = (min: number): string => {
  const abs = Math.abs(min || 0);
  const h = Math.floor(abs / 60);
  const m = abs % 60;
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`;
};

export const formatBalance = (min: number): string => {
  if (!min || min === 0) return '00:00';
  const sign = min > 0 ? '+' : '-';
  const abs = Math.abs(min);
  const h = Math.floor(abs / 60);
  const m = abs % 60;
  return `${sign}${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`;
};

export const DailySheetTable: React.FC<DailySheetTableProps> = ({
  sheetData,
  colaboradores,
  selectedColaboradorId,
  competencia,
  onSelectColaborador,
  onSelectCompetencia,
  onOpenNovoAjuste,
  isLoading = false,
}) => {
  const totais = sheetData?.totais;
  const dias = sheetData?.dias || [];

  const renderOcorrencias = (dia: DailySheetDia) => {
    if (dia.tem_atestado) {
      return (
        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300">
          <CheckCircle2 className="w-3 h-3" />
          Atestado / Abono
        </span>
      );
    }
    if (dia.eh_falta) {
      return (
        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-rose-100 text-rose-800 dark:bg-rose-950/60 dark:text-rose-300">
          <XCircle className="w-3 h-3" />
          Falta Integral
        </span>
      );
    }
    if (dia.inconsistencias && dia.inconsistencias.length > 0) {
      return (
        <div className="flex flex-wrap gap-1">
          {dia.inconsistencias.map((inc, i) => (
            <span
              key={i}
              className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300"
            >
              <AlertTriangle className="w-3 h-3" />
              {inc.includes(':') ? inc.split(':')[0] : inc}
            </span>
          ))}
        </div>
      );
    }
    if (dia.total_trabalhado_minutos > 0) {
      return (
        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300">
          Regular
        </span>
      );
    }
    return <span className="text-slate-400 font-mono text-[11px]">—</span>;
  };

  return (
    <div className="space-y-6">
      {/* Barra de Filtros e Ações */}
      <div className="p-5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#1A1A22] shadow-sm flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-4">
          {/* Seletor de Colaborador */}
          <div className="space-y-1">
            <label className="text-[10px] font-mono font-bold uppercase tracking-wider text-slate-400">
              Colaborador em Apuração
            </label>
            <select
              value={selectedColaboradorId}
              onChange={(e) => onSelectColaborador(Number(e.target.value))}
              className="block w-64 px-3 py-2 text-xs rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 text-slate-900 dark:text-white font-medium focus:outline-none focus:border-[#FF4800]"
            >
              {colaboradores.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.nome} {c.matricula ? `(${c.matricula})` : ''}
                </option>
              ))}
            </select>
          </div>

          {/* Seletor de Competência */}
          <div className="space-y-1">
            <label className="text-[10px] font-mono font-bold uppercase tracking-wider text-slate-400">
              Competência (AAAA-MM)
            </label>
            <input
              type="month"
              value={competencia}
              onChange={(e) => onSelectCompetencia(e.target.value)}
              className="block px-3 py-2 text-xs rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 text-slate-900 dark:text-white font-mono font-medium focus:outline-none focus:border-[#FF4800]"
            />
          </div>

          {/* Badge de Compliance Legal CLT */}
          <div className="hidden sm:block self-end mb-1">
            <span className="px-3 py-1.5 rounded-full text-[11px] font-mono font-medium bg-[#5646CE]/10 text-[#5646CE] border border-[#5646CE]/20">
              CLT Art. 58 §1º (±5m / máx 10m)
            </span>
          </div>
        </div>

        {/* Botão de Inserção de Ajuste */}
        <div className="self-end lg:self-center">
          <button
            type="button"
            onClick={() => onOpenNovoAjuste && onOpenNovoAjuste()}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#FF4800] hover:bg-[#E03E00] text-white text-xs font-semibold shadow-sm shadow-[#FF4800]/20 transition cursor-pointer"
          >
            <PlusCircle className="w-4 h-4" />
            <span>+ Inserir Ajuste / Atestado</span>
          </button>
        </div>
      </div>

      {/* Grid de 6 KPIs da Apuração Mensal */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {/* Horas Trabalhadas */}
        <div className="p-3.5 rounded-xl border border-emerald-500/20 bg-emerald-500/5 space-y-1">
          <div className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
            Horas Trabalhadas
          </div>
          <div className="text-xl font-mono font-bold text-emerald-600 dark:text-emerald-400">
            {isLoading ? '...' : totais?.trabalhado_formatado || '00:00'}
          </div>
          <div className="text-[10px] text-slate-400">
            Meta: {totais?.previsto_formatado || '40:00'}
          </div>
        </div>

        {/* HE 50% */}
        <div className="p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#1A1A22] space-y-1">
          <div className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
            Horas Extras 50%
          </div>
          <div className="text-xl font-mono font-bold text-slate-900 dark:text-white">
            {isLoading ? '...' : totais?.he_50_formatado || '00:00'}
          </div>
          <div className="text-[10px] text-slate-400">Dias úteis</div>
        </div>

        {/* HE 100% */}
        <div className="p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#1A1A22] space-y-1">
          <div className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
            Horas Extras 100%
          </div>
          <div className="text-xl font-mono font-bold text-slate-900 dark:text-white">
            {isLoading ? '...' : totais?.he_100_formatado || '00:00'}
          </div>
          <div className="text-[10px] text-slate-400">Domingos / Feriados</div>
        </div>

        {/* Adicional Noturno */}
        <div className="p-3.5 rounded-xl border border-indigo-500/20 bg-indigo-500/5 space-y-1">
          <div className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
            Adicional Noturno
          </div>
          <div className="text-xl font-mono font-bold text-[#5646CE] dark:text-indigo-400">
            {isLoading ? '...' : totais?.adicional_noturno_formatado || '00:00'}
          </div>
          <div className="text-[10px] text-slate-400">Hora ficta 52m30s</div>
        </div>

        {/* Atrasos & Faltas */}
        <div className="p-3.5 rounded-xl border border-rose-500/20 bg-rose-500/5 space-y-1">
          <div className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
            Atrasos & Faltas
          </div>
          <div className="text-xl font-mono font-bold text-rose-600 dark:text-rose-400">
            {isLoading ? '...' : totais?.atrasos_faltas_formatado || '00:00'}
          </div>
          <div className="text-[10px] text-slate-400">
            {totais?.total_faltas || 0} falta(s)
          </div>
        </div>

        {/* Saldo Banco Líquido */}
        <div className="p-3.5 rounded-xl border border-[#FF4800]/20 bg-[#FF4800]/5 space-y-1">
          <div className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
            Saldo Banco Líquido
          </div>
          <div className="text-xl font-mono font-bold text-[#FF4800]">
            {isLoading ? '...' : totais?.saldo_banco_formatado || '00:00'}
          </div>
          <div className="text-[10px] text-slate-400">Compensação mensal</div>
        </div>
      </div>

      {/* Demonstrativo Diário de Apuração (PTRP) */}
      <div className="p-6 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#1A1A22] shadow-sm space-y-4">
        <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
          <div>
            <div className="flex items-center gap-2">
              <FileText className="w-5 h-5 text-[#FF4800]" />
              <h2 className="font-display font-bold text-base text-slate-900 dark:text-white">
                Demonstrativo Diário de Apuração (PTRP)
              </h2>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              Batidas consolidadas, cálculo de jornada e ocorrências por dia — Portaria 671
            </p>
          </div>
          <span className="text-[11px] font-mono px-2.5 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400">
            Portaria 671
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-100 dark:border-slate-800 text-slate-400 font-medium">
                <th className="py-2.5 px-3">Data</th>
                <th className="py-2.5 px-3">Batidas Registradas</th>
                <th className="py-2.5 px-3">Trabalhado</th>
                <th className="py-2.5 px-3">Previsto</th>
                <th className="py-2.5 px-3">HE 50%</th>
                <th className="py-2.5 px-3">Noturno</th>
                <th className="py-2.5 px-3">Saldo Banco</th>
                <th className="py-2.5 px-3">Ocorrências / Auditoria</th>
                <th className="py-2.5 px-3 text-right">Ação</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60">
              {isLoading ? (
                <tr>
                  <td colSpan={9} className="py-8 text-center text-slate-400 italic">
                    Carregando apuração diária da competência...
                  </td>
                </tr>
              ) : dias.length > 0 ? (
                dias.map((dia) => (
                  <tr key={dia.data} className="hover:bg-slate-50/60 dark:hover:bg-slate-800/30 transition">
                    <td className="py-3 px-3 font-mono font-medium text-slate-900 dark:text-slate-100 whitespace-nowrap">
                      {dia.data}
                    </td>
                    <td className="py-3 px-3">
                      {dia.batidas && dia.batidas.length > 0 ? (
                        <div className="flex flex-wrap gap-1">
                          {dia.batidas.map((b, bi) => (
                            <span
                              key={bi}
                              className="px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 font-mono text-[11px] font-semibold text-slate-800 dark:text-slate-200"
                            >
                              {b}
                            </span>
                          ))}
                        </div>
                      ) : (
                        <span className="text-slate-400 font-mono text-[11px]">—</span>
                      )}
                    </td>
                    <td className="py-3 px-3 font-mono font-semibold text-slate-900 dark:text-slate-100">
                      {formatMinutes(dia.total_trabalhado_minutos)}
                    </td>
                    <td className="py-3 px-3 font-mono text-slate-500">
                      {formatMinutes(dia.total_previsto_minutos)}
                    </td>
                    <td className="py-3 px-3 font-mono text-slate-700 dark:text-slate-300">
                      {formatMinutes(dia.horas_extras_50_minutos)}
                    </td>
                    <td className="py-3 px-3 font-mono text-slate-700 dark:text-slate-300">
                      {formatMinutes(dia.adicional_noturno_minutos)}
                    </td>
                    <td className="py-3 px-3 font-mono font-semibold">
                      <span
                        className={
                          dia.saldo_banco_minutos > 0
                            ? 'text-emerald-600 dark:text-emerald-400'
                            : dia.saldo_banco_minutos < 0
                            ? 'text-rose-600 dark:text-rose-400'
                            : 'text-slate-500'
                        }
                      >
                        {formatBalance(dia.saldo_banco_minutos)}
                      </span>
                    </td>
                    <td className="py-3 px-3">{renderOcorrencias(dia)}</td>
                    <td className="py-3 px-3 text-right">
                      <button
                        type="button"
                        onClick={() => onOpenNovoAjuste && onOpenNovoAjuste(dia.data)}
                        className="text-xs font-semibold text-[#FF4800] hover:text-[#E03E00] hover:underline cursor-pointer"
                      >
                        Ajustar
                      </button>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={9} className="py-6 text-center text-slate-400 italic">
                    Nenhum registro de apuração para o colaborador na competência {competencia}.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
