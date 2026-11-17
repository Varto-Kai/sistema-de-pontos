import React, { useState } from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import {
  Building2,
  TrendingUp,
  TrendingDown,
  Filter,
  X,
  Briefcase,
} from 'lucide-react';

export interface ColaboradorSetorItem {
  id: number;
  nome: string;
  matricula?: string;
  cargo?: string;
  departamento: string;
  saldo_minutos: number;
  saldo_formatado: string;
  creditos_minutos: number;
  debitos_minutos: number;
}

export interface SetorBancoHorasItem {
  departamento: string;
  creditos_minutos: number;
  creditos_horas: number;
  debitos_minutos: number;
  debitos_horas: number;
  saldo_liquido_minutos: number;
  saldo_liquido_horas: number;
  saldo_liquido_formatado: string;
  total_colaboradores: number;
  colaboradores: ColaboradorSetorItem[];
}

interface SectorTimeBankGroupedChartProps {
  setores?: SetorBancoHorasItem[];
  mesAno?: string;
}

export const SectorTimeBankGroupedChart: React.FC<SectorTimeBankGroupedChartProps> = ({
  setores = [],
  mesAno,
}) => {
  const [selectedDepto, setSelectedDepto] = useState<string | null>(null);

  // Fallback demonstrativo elegante caso a lista esteja vazia
  const chartData = (setores.length > 0 ? setores : [
    {
      departamento: 'Operações',
      creditos_horas: 38.5,
      debitos_horas: 12.0,
      saldo_liquido_horas: 26.5,
      saldo_liquido_formatado: '+26h 30m',
      total_colaboradores: 14,
      colaboradores: [],
    },
    {
      departamento: 'Logística',
      creditos_horas: 24.0,
      debitos_horas: 19.5,
      saldo_liquido_horas: 4.5,
      saldo_liquido_formatado: '+04h 30m',
      total_colaboradores: 10,
      colaboradores: [],
    },
    {
      departamento: 'Engenharia / TI',
      creditos_horas: 42.0,
      debitos_horas: 8.0,
      saldo_liquido_horas: 34.0,
      saldo_liquido_formatado: '+34h 00m',
      total_colaboradores: 16,
      colaboradores: [],
    },
    {
      departamento: 'Atendimento',
      creditos_horas: 15.0,
      debitos_horas: 22.0,
      saldo_liquido_horas: -7.0,
      saldo_liquido_formatado: '-07h 00m',
      total_colaboradores: 8,
      colaboradores: [],
    },
    {
      departamento: 'Comercial',
      creditos_horas: 18.0,
      debitos_horas: 14.0,
      saldo_liquido_horas: 4.0,
      saldo_liquido_formatado: '+04h 00m',
      total_colaboradores: 6,
      colaboradores: [],
    },
  ]).map((s) => ({
    departamento: s.departamento,
    creditos: s.creditos_horas,
    debitos: s.debitos_horas,
    saldoLiquido: s.saldo_liquido_horas,
    saldoFormatado: s.saldo_liquido_formatado,
    totalColaboradores: s.total_colaboradores,
    rawSetor: s,
  }));

  const activeSetorObj = selectedDepto
    ? setores.find((s) => s.departamento === selectedDepto)
    : null;

  const handleBarClick = (data: any) => {
    if (data && data.activePayload && data.activePayload.length > 0) {
      const depto = data.activePayload[0].payload.departamento;
      setSelectedDepto((prev) => (prev === depto ? null : depto));
    }
  };

  return (
    <div className="space-y-4">
      {/* Card Principal do Gráfico de Colunas Agrupadas */}
      <div className="p-6 rounded-2xl bg-white dark:bg-[#0D1524] border border-slate-200/90 dark:border-[#1E2D44] shadow-xs">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 mb-6">
          <div className="flex items-center gap-3">
            <span className="p-2.5 rounded-2xl bg-sky-500/10 text-sky-600 dark:text-sky-400">
              <Building2 className="w-5 h-5" />
            </span>
            <div>
              <h3 className="text-base font-display font-bold text-slate-900 dark:text-white">
                Balanço de Banco de Horas por Setor & Equipe
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                {mesAno ? `Competência ${mesAno} • ` : ''}Comparativo de créditos (Nordic Cyan) vs débitos de compensação (Rose) por departamento
              </p>
            </div>
          </div>

          {selectedDepto && (
            <button
              onClick={() => setSelectedDepto(null)}
              className="btn-pressable inline-flex items-center gap-1.5 px-3 py-1 rounded-xl text-xs font-mono font-bold bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 transition-colors"
            >
              <Filter className="w-3.5 h-3.5 text-sky-500" />
              <span>Filtro ativo: {selectedDepto}</span>
              <X className="w-3.5 h-3.5 ml-1 text-slate-400" />
            </button>
          )}
        </div>

        {/* Gráfico Recharts Grouped Bar */}
        <div className="h-[280px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={chartData}
              onClick={handleBarClick}
              margin={{ top: 10, right: 10, left: -20, bottom: 20 }}
            >
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#334155" opacity={0.25} />
              <XAxis
                dataKey="departamento"
                tick={{ fontSize: 11, fill: '#94A3B8' }}
                tickLine={false}
                axisLine={false}
                interval={0}
                angle={-15}
                textAnchor="end"
              />
              <YAxis
                tick={{ fontSize: 11, fill: '#94A3B8' }}
                tickLine={false}
                axisLine={false}
                unit="h"
              />
              <Tooltip
                content={({ active, payload, label }) => {
                  if (active && payload && payload.length) {
                    const cred = payload.find((p) => p.dataKey === 'creditos')?.value || 0;
                    const deb = payload.find((p) => p.dataKey === 'debitos')?.value || 0;
                    const saldo = (Number(cred) - Number(deb)).toFixed(1);
                    return (
                      <div className="p-3 rounded-xl bg-slate-900/95 text-white border border-slate-800 shadow-xl text-xs font-sans">
                        <div className="font-bold font-display text-sky-400 mb-1">{label}</div>
                        <div className="flex items-center justify-between gap-4 py-0.5 text-sky-300 font-mono">
                          <span>Créditos:</span>
                          <span className="font-bold">+{cred}h</span>
                        </div>
                        <div className="flex items-center justify-between gap-4 py-0.5 text-rose-400 font-mono">
                          <span>Débitos:</span>
                          <span className="font-bold">-{deb}h</span>
                        </div>
                        <div className="border-t border-slate-700/80 mt-1.5 pt-1.5 flex items-center justify-between gap-4 font-mono font-bold">
                          <span>Saldo Líquido:</span>
                          <span className={Number(saldo) >= 0 ? 'text-emerald-400' : 'text-rose-400'}>
                            {Number(saldo) >= 0 ? `+${saldo}h` : `${saldo}h`}
                          </span>
                        </div>
                        <p className="text-[10px] text-slate-400 mt-1 italic">Clique para filtrar equipe</p>
                      </div>
                    );
                  }
                  return null;
                }}
              />
              <Legend
                verticalAlign="top"
                align="right"
                wrapperStyle={{ paddingBottom: 12, fontSize: 12 }}
                formatter={(value) => (
                  <span className="text-xs font-medium text-slate-600 dark:text-slate-300">
                    {value === 'creditos' ? 'Créditos de Horas (Extras)' : 'Débitos de Compensação (Atrasos)'}
                  </span>
                )}
              />
              <Bar
                dataKey="creditos"
                fill="#0284C7"
                radius={[6, 6, 0, 0]}
                maxBarSize={32}
                cursor="pointer"
              />
              <Bar
                dataKey="debitos"
                fill="#F43F5E"
                radius={[6, 6, 0, 0]}
                maxBarSize={32}
                cursor="pointer"
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Tabela de Drilldown de Colaboradores do Setor */}
      {selectedDepto && activeSetorObj && (
        <div className="p-5 sm:p-6 rounded-2xl bg-white dark:bg-[#0D1524] border border-slate-200/90 dark:border-[#1E2D44] shadow-xs animate-in fade-in-50 duration-200">
          <div className="flex items-center justify-between mb-4 pb-3 border-b border-slate-100 dark:border-[#1E2D44]">
            <div className="flex items-center gap-2">
              <Building2 className="w-4 h-4 text-sky-500" />
              <h4 className="text-sm font-display font-bold text-slate-900 dark:text-white">
                Colaboradores de {selectedDepto} ({activeSetorObj.colaboradores.length})
              </h4>
            </div>
            <div className="flex items-center gap-3">
              <span className="text-xs text-slate-500 dark:text-slate-400 font-mono">
                Saldo Setorial: <strong className={activeSetorObj.saldo_liquido_minutos >= 0 ? 'text-emerald-600 dark:text-emerald-400' : 'text-rose-600'}>
                  {activeSetorObj.saldo_liquido_formatado}
                </strong>
              </span>
              <button
                onClick={() => setSelectedDepto(null)}
                className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 p-1"
                aria-label="Limpar filtro"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {activeSetorObj.colaboradores.map((colab) => {
              const pos = colab.saldo_minutos >= 0;
              return (
                <div
                  key={colab.id}
                  className="p-3.5 rounded-xl bg-slate-50/70 dark:bg-[#131E33] border border-slate-200/80 dark:border-[#1E2D44] flex flex-col justify-between gap-2"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <span className="font-display font-bold text-xs text-slate-900 dark:text-white block truncate">
                        {colab.nome}
                      </span>
                      <span className="text-[11px] text-slate-500 dark:text-slate-400 flex items-center gap-1 mt-0.5">
                        <Briefcase className="w-3 h-3 shrink-0" />
                        <span className="truncate">{colab.cargo || 'Colaborador'}</span>
                      </span>
                    </div>
                    <span
                      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-mono font-bold ${
                        pos
                          ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20'
                          : 'bg-rose-500/10 text-rose-600 dark:text-rose-400 border border-rose-500/20'
                      }`}
                    >
                      {pos ? <TrendingUp className="w-3 h-3" /> : <TrendingDown className="w-3 h-3" />}
                      {colab.saldo_formatado}
                    </span>
                  </div>

                  <div className="flex items-center justify-between pt-2 border-t border-slate-200/60 dark:border-slate-800 text-[10px] text-slate-400 font-mono">
                    <span>Extras: +{(colab.creditos_minutos / 60).toFixed(1)}h</span>
                    <span>Débitos: -{(colab.debitos_minutos / 60).toFixed(1)}h</span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};
