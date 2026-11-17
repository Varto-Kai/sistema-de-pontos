import React from 'react';
import { Clock, TrendingUp, TrendingDown, Calendar, ArrowUpRight, Lock, CheckCircle2 } from 'lucide-react';
import { Link } from 'react-router-dom';

export interface CompetenciaItem {
  mes_ano: string;
  label: string;
  status: 'ABERTO' | 'FECHADO' | string;
}

interface TimeBankCardProps {
  saldoFormatado?: string;
  isPositivo?: boolean;
  horasTrabalhadasMes?: string;
  horasPrevistasMes?: string;
  cicloCompensacao?: string;
  fechamentoFolha?: string;
  competencia?: string;
  competenciasDisponiveis?: CompetenciaItem[];
  onCompetenciaChange?: (mesAno: string) => void;
  saldoCompetenciaFormatado?: string;
  posicaoAcumuladaFormatado?: string;
  statusCompetencia?: 'ABERTO' | 'FECHADO' | string;
}

export const TimeBankCard: React.FC<TimeBankCardProps> = ({
  saldoFormatado = '+14:20h',
  isPositivo = true,
  horasTrabalhadasMes = '174h 30m',
  horasPrevistasMes = '160h 00m',
  cicloCompensacao = 'Semestral (CCT 2026)',
  fechamentoFolha = '25/Nov',
  competencia,
  competenciasDisponiveis,
  onCompetenciaChange,
  saldoCompetenciaFormatado,
  posicaoAcumuladaFormatado,
  statusCompetencia,
}) => {
  const progressoPercent = Math.min(100, Math.round((174.5 / 160) * 100));

  const displaySaldo = saldoCompetenciaFormatado || saldoFormatado;
  const saldoPositivo = saldoCompetenciaFormatado ? !saldoCompetenciaFormatado.startsWith('-') : isPositivo;

  return (
    <div className="card-taste relative overflow-hidden rounded-2xl bg-white dark:bg-[#111622] p-6 shadow-xs border border-slate-200/90 dark:border-slate-800 flex flex-col justify-between min-h-[245px] group">
      {/* Top Header: Seletor de Competência & Status */}
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="flex items-center gap-1.5 text-slate-500 dark:text-slate-400 text-[10px] font-mono uppercase tracking-widest">
            <Clock className="w-3.5 h-3.5 text-slate-400 shrink-0" />
            <span>Banco de Horas • Balanço</span>
          </div>

          <div className="flex items-baseline gap-2.5 mt-1.5">
            <span className="font-mono text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
              {displaySaldo}
            </span>
            <span
              className={`inline-flex items-center text-[11px] font-semibold font-mono px-2 py-0.5 rounded-md border ${
                saldoPositivo
                  ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20'
                  : 'bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 border-rose-200 dark:border-rose-800'
              }`}
            >
              {saldoPositivo ? (
                <>
                  <TrendingUp className="w-3 h-3 mr-1 inline text-emerald-600 dark:text-emerald-400" /> Crédito CLT
                </>
              ) : (
                <>
                  <TrendingDown className="w-3 h-3 mr-1 inline text-rose-600" /> Débito
                </>
              )}
            </span>
          </div>
        </div>

        {/* Dropdown de Competência Retroativa */}
        <div className="flex flex-col items-end shrink-0">
          {competenciasDisponiveis && competenciasDisponiveis.length > 0 && onCompetenciaChange ? (
            <div className="flex flex-col items-end">
              <label htmlFor="select-competencia-card" className="text-[10px] font-mono text-slate-400 uppercase mb-1">
                Competência
              </label>
              <select
                id="select-competencia-card"
                value={competencia}
                onChange={(e) => onCompetenciaChange(e.target.value)}
                className="text-xs font-mono font-semibold bg-slate-50 dark:bg-[#131E33] border border-slate-200 dark:border-[#1E2D44] text-slate-900 dark:text-white rounded-lg px-2 py-1 focus:outline-none focus:ring-1 focus:ring-sky-500"
              >
                {competenciasDisponiveis.map((c) => (
                  <option key={c.mes_ano} value={c.mes_ano}>
                    {c.label} {c.status === 'FECHADO' ? '🔒' : '🟢'}
                  </option>
                ))}
              </select>
            </div>
          ) : (
            <div className="flex flex-col items-end">
              <span className="text-[10px] font-mono text-slate-400 uppercase">Ciclo Ativo</span>
              <span className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                {cicloCompensacao.split(' ')[0]}
              </span>
            </div>
          )}

          {statusCompetencia && (
            <span
              className={`mt-1 inline-flex items-center gap-1 text-[10px] font-mono font-bold px-1.5 py-0.5 rounded ${
                statusCompetencia === 'FECHADO'
                  ? 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400 border border-slate-200 dark:border-slate-700'
                  : 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20'
              }`}
            >
              {statusCompetencia === 'FECHADO' ? (
                <>
                  <Lock className="w-2.5 h-2.5" /> Fechada (Snapshot)
                </>
              ) : (
                <>
                  <CheckCircle2 className="w-2.5 h-2.5" /> Em Aberto
                </>
              )}
            </span>
          )}
        </div>
      </div>

      {/* Meio: Delta do Mês vs Posição Acumulada no Ciclo */}
      <div className="my-auto py-2">
        <div className="grid grid-cols-2 gap-4 pb-2">
          <div>
            <div className="text-[9px] text-slate-400 font-mono uppercase">
              Delta da Competência
            </div>
            <div className="font-mono text-sm font-bold text-slate-900 dark:text-white">
              {displaySaldo}
            </div>
          </div>
          <div>
            <div className="text-[9px] text-slate-400 font-mono uppercase">
              Acumulado no Ciclo (Meta: {horasPrevistasMes})
            </div>
            <div className="font-mono text-sm font-semibold text-sky-600 dark:text-sky-400">
              {posicaoAcumuladaFormatado || horasTrabalhadasMes}
            </div>
          </div>
        </div>

        {/* Barra de Progresso Sóbria em Cobalt */}
        <div className="w-full bg-slate-100 dark:bg-slate-800 rounded-full h-1.5 overflow-hidden">
          <div
            className="h-full rounded-full bg-sky-500 transition-all duration-500"
            style={{ width: `${progressoPercent}%` }}
          />
        </div>
      </div>

      {/* Rodapé: Ciclo & Link para o Espelho */}
      <div className="pt-3 border-t border-slate-100 dark:border-slate-800/80 flex items-center justify-between text-xs">
        <div className="flex items-center gap-1.5 text-slate-500 dark:text-slate-400 text-[11px]">
          <Calendar className="w-3.5 h-3.5 text-slate-400" />
          <span>Fechamento: <strong className="text-slate-800 dark:text-slate-200 font-mono">{fechamentoFolha}</strong></span>
        </div>

        <Link
          to="/espelho"
          className="inline-flex items-center gap-1 font-semibold text-xs text-sky-600 dark:text-sky-400 hover:text-sky-500 transition-colors"
        >
          <span>Abrir Espelho</span>
          <ArrowUpRight className="w-3.5 h-3.5" />
        </Link>
      </div>
    </div>
  );
};
