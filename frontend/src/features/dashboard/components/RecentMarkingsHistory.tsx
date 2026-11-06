import React, { useMemo } from 'react';
import { Link } from 'react-router-dom';
import { Clock, ArrowRight } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';

export interface MarkingDayItem {
  data: string; // "YYYY-MM-DD"
  batidas: string[];
  total_trabalhado_minutos: number;
  total_previsto_minutos?: number;
  saldo_banco_minutos?: number;
  eh_falta?: boolean;
  tem_atestado?: boolean;
  isento_controle?: boolean;
}

export interface RecentMarkingsHistoryProps {
  days?: MarkingDayItem[];
  isLoading?: boolean;
  competenciaMesAno?: string;
  emptyStateActionHref?: string;
  className?: string;
}

const DIAS_SEMANA_ABREV = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'];

function formatarMinutosParaHhMm(minutos: number): string {
  const abs = Math.abs(minutos);
  const h = Math.floor(abs / 60);
  const m = abs % 60;
  return `${String(h).padStart(2, '0')}h ${String(m).padStart(2, '0')}m`;
}

function formatarSaldoBanco(minutos: number): string {
  if (minutos === 0) return '+00:00';
  const sinal = minutos > 0 ? '+' : '-';
  const abs = Math.abs(minutos);
  const h = Math.floor(abs / 60);
  const m = abs % 60;
  return `${sinal}${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`;
}

export const RecentMarkingsHistory: React.FC<RecentMarkingsHistoryProps> = ({
  days = [],
  isLoading = false,
  competenciaMesAno = 'Novembro 2026',
  emptyStateActionHref = '/ponto',
  className = '',
}) => {
  const hojeIso = useMemo(() => new Date().toISOString().slice(0, 10), []);

  const ultimosDias = useMemo(() => {
    if (!days || days.length === 0) return [];
    return [...days].slice(-5).reverse();
  }, [days]);

  const temAlgumaBatida = useMemo(() => {
    return ultimosDias.some((d) => d.batidas && d.batidas.length > 0);
  }, [ultimosDias]);

  return (
    <Card className={`p-6 space-y-5 bg-white dark:bg-slate-900/90 border border-slate-200/80 dark:border-slate-800 rounded-2xl shadow-sm ${className}`.trim()}>
      {/* Header do Feed */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pb-4 border-b border-slate-100 dark:border-slate-800/80">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-base font-display font-bold text-slate-900 dark:text-slate-100">
              Histórico Recente de Marcações
            </h2>
            <span className="hidden sm:inline-flex items-center px-2 py-0.5 rounded text-[10px] font-mono font-medium bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300">
              Últimos 5 dias
            </span>
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Registros consolidados e apurações diárias na competência {competenciaMesAno}
          </p>
        </div>

        <div className="flex items-center gap-3">
          <span className="px-3 py-1 rounded-full text-xs font-mono font-medium bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300 border border-slate-200/60 dark:border-slate-700/60">
            {competenciaMesAno}
          </span>
          <Link
            to="/espelho"
            className="text-xs font-semibold text-[#FF4800] hover:text-[#FF671C] transition-colors flex items-center gap-1"
          >
            <span>Ver Espelho</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </div>

      {/* Conteúdo Dinâmico */}
      {isLoading ? (
        <div className="py-12 flex flex-col items-center justify-center space-y-3">
          <div className="w-6 h-6 border-2 border-[#FF4800] border-t-transparent rounded-full animate-spin" />
          <p className="text-xs font-mono text-slate-400 animate-pulse">
            Carregando histórico de marcações...
          </p>
        </div>
      ) : !temAlgumaBatida ? (
        <div className="py-10 px-6 rounded-xl border border-dashed border-slate-200 dark:border-slate-800 text-center flex flex-col items-center justify-center space-y-3 bg-slate-50/50 dark:bg-slate-950/30">
          <div className="w-12 h-12 rounded-2xl bg-orange-50 dark:bg-orange-950/40 text-[#FF4800] flex items-center justify-center border border-orange-200/50 dark:border-orange-800/50">
            <Clock className="w-6 h-6" />
          </div>
          <div className="max-w-md">
            <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
              Nenhuma marcação registrada nesta competência
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Seus registros no relógio de ponto aparecerão aqui imediatamente após o primeiro registro.
            </p>
          </div>
          <Link to={emptyStateActionHref}>
            <Button size="sm" variant="primary" className="mt-2 flex items-center gap-2">
              <Clock className="w-4 h-4" />
              <span>Registrar Ponto Agora</span>
            </Button>
          </Link>
        </div>
      ) : (
        <div className="divide-y divide-slate-100 dark:divide-slate-800/80">
          {ultimosDias.map((d) => {
            const dateObj = new Date(`${d.data}T12:00:00`);
            const diaSemana = DIAS_SEMANA_ABREV[dateObj.getDay()];
            const parts = d.data.split('-');
            const mes = parts[1] || '';
            const dia = parts[2] || '';
            const ehHoje = d.data === hojeIso;
            const ehFimDeSemana = diaSemana === 'Dom' || diaSemana === 'Sáb';

            // Determinação do status e badge
            const temBatidas = d.batidas && d.batidas.length > 0;
            const ehIncompleto = temBatidas && d.batidas.length % 2 !== 0;

            let badgeElement: React.ReactNode;
            if (ehFimDeSemana && !temBatidas) {
              badgeElement = (
                <Badge variant="slate" className="font-mono text-[11px]">
                  DSR
                </Badge>
              );
            } else if (ehIncompleto) {
              badgeElement = (
                <Badge variant="orange" className="font-mono text-[11px]">
                  Incompleto
                </Badge>
              );
            } else if (d.total_trabalhado_minutos > 0) {
              badgeElement = (
                <Badge variant="emerald" className="font-mono text-[11px]">
                  Apurado
                </Badge>
              );
            } else {
              badgeElement = (
                <span className="text-slate-400 font-mono text-[11px]">Sem batidas</span>
              );
            }

            return (
              <div
                key={d.data}
                className="py-3.5 px-2 rounded-xl hover:bg-slate-50/80 dark:hover:bg-slate-800/40 transition-colors flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3"
              >
                {/* Lado Esquerdo: Data, Dia da Semana e Pílulas de Batida */}
                <div className="flex items-start sm:items-center gap-3">
                  <div className="w-16 shrink-0 font-mono text-xs">
                    <span
                      className={`font-bold ${
                        ehHoje ? 'text-[#FF4800]' : 'text-slate-800 dark:text-slate-200'
                      }`}
                    >
                      {diaSemana}
                    </span>
                    <span className="text-slate-400 dark:text-slate-500 ml-1.5 font-normal">
                      {dia}/{mes}
                    </span>
                  </div>

                  <div className="flex-1 min-w-0">
                    {ehFimDeSemana && !temBatidas ? (
                      <span className="text-xs text-slate-500 dark:text-slate-400 italic">
                        Descanso Semanal Remunerado (DSR)
                      </span>
                    ) : temBatidas ? (
                      <div className="flex flex-wrap items-center gap-1.5">
                        {d.batidas.map((hora, idx) => {
                          const ehUltimaBatidaHoje = ehHoje && idx === d.batidas.length - 1;
                          return (
                            <span
                              key={idx}
                              className={`px-2.5 py-0.5 rounded-md font-mono text-xs font-semibold tracking-wide border ${
                                ehUltimaBatidaHoje
                                  ? 'bg-orange-50 text-[#FF4800] border-orange-200 dark:bg-orange-950/50 dark:text-orange-400 dark:border-orange-800/60 ring-1 ring-orange-500/20'
                                  : 'bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-200 border-slate-200/80 dark:border-slate-700/80'
                              }`}
                            >
                              {hora}
                            </span>
                          );
                        })}
                      </div>
                    ) : (
                      <span className="text-xs text-slate-400 dark:text-slate-500 italic">
                        Nenhum registro no expediente
                      </span>
                    )}
                    <span className="text-[11px] text-slate-400 dark:text-slate-500 mt-0.5 block">
                      {ehHoje ? 'Expediente atual de hoje' : ehFimDeSemana ? 'Folga legal' : 'Dia útil'}
                    </span>
                  </div>
                </div>

                {/* Lado Direito: Status Badge, Horas Trabalhadas e Saldo do Banco */}
                <div className="flex items-center justify-between sm:justify-end gap-5 shrink-0 pl-16 sm:pl-0">
                  {badgeElement}

                  <div className="text-right font-mono w-20">
                    <span className="font-bold text-sm text-slate-900 dark:text-slate-100 block">
                      {d.total_trabalhado_minutos > 0
                        ? formatarMinutosParaHhMm(d.total_trabalhado_minutos)
                        : '00h 00m'}
                    </span>
                    <span
                      className={`text-[11px] font-medium block ${
                        (d.saldo_banco_minutos || 0) > 0
                          ? 'text-emerald-600 dark:text-emerald-400'
                          : (d.saldo_banco_minutos || 0) < 0
                          ? 'text-rose-600 dark:text-rose-400'
                          : 'text-slate-400 dark:text-slate-500'
                      }`}
                    >
                      {formatarSaldoBanco(d.saldo_banco_minutos || 0)}
                    </span>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </Card>
  );
};
