import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  AlertTriangle,
  ShieldAlert,
  ShieldCheck,
  Clock,
  Building2,
  ChevronDown,
  ChevronUp,
  Briefcase,
  TrendingUp,
  TrendingDown,
  Scale,
  Calendar,
  Loader2,
} from 'lucide-react';
import { apiClient } from '@/core/api/client';

export interface ColaboradorRiscoItem {
  id: number;
  nome: string;
  cargo?: string;
  nivel_risco: 'CRITICO' | 'ATENCAO' | 'EQUILIBRADO';
  saldo_horas: number;
  motivo: string;
}

export interface DepartamentoRiscoItem {
  departamento: string;
  nivel_risco: 'CRITICO' | 'ATENCAO' | 'EQUILIBRADO';
  motivos: string[];
  horas_excedentes: number;
  horas_debito: number;
  total_colaboradores: number;
  total_colaboradores_risco: number;
  colaboradores_risco: ColaboradorRiscoItem[];
}

export interface DesviosJornadaResponse {
  periodo: 'semanal' | 'mensal';
  kpis: {
    total_colaboradores_avaliados: number;
    total_colaboradores_criticos: number;
    total_colaboradores_atencao: number;
    total_colaboradores_equilibrados: number;
    passivo_horas_excedentes_total: number;
    debito_horas_total: number;
    risco_geral_empresa: 'CRITICO' | 'ATENCAO' | 'EQUILIBRADO';
  };
  departamentos: DepartamentoRiscoItem[];
}

export const DesviosJornadaPanel: React.FC = () => {
  const [periodo, setPeriodo] = useState<'semanal' | 'mensal'>('mensal');
  const [expandedDeptos, setExpandedDeptos] = useState<Record<string, boolean>>({});

  const { data, isLoading } = useQuery<DesviosJornadaResponse>({
    queryKey: ['analiticos-desvios-jornada', periodo],
    queryFn: () => apiClient(`/api/analiticos/desvios-jornada?periodo=${periodo}`),
  });

  const toggleDepto = (depto: string) => {
    setExpandedDeptos((prev) => ({
      ...prev,
      [depto]: !prev[depto],
    }));
  };

  const kpis = data?.kpis;
  const departamentos = data?.departamentos || [];

  const getRiscoBadge = (risco: 'CRITICO' | 'ATENCAO' | 'EQUILIBRADO') => {
    switch (risco) {
      case 'CRITICO':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-mono font-bold bg-rose-500/15 text-rose-600 dark:text-rose-400 border border-rose-500/30">
            <span className="w-1.5 h-1.5 rounded-full bg-rose-500 animate-pulse" />
            🔴 Crítico (Art. 59)
          </span>
        );
      case 'ATENCAO':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-mono font-bold bg-amber-500/15 text-amber-600 dark:text-amber-400 border border-amber-500/30">
            <span className="w-1.5 h-1.5 rounded-full bg-amber-500" />
            🟡 Atenção
          </span>
        );
      case 'EQUILIBRADO':
      default:
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-mono font-bold bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border border-emerald-500/30">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
            🟢 Equilibrado
          </span>
        );
    }
  };

  return (
    <div className="space-y-6">
      {/* Header do Painel com Seletor de Período Semanal vs Mensal */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 p-5 rounded-2xl bg-white dark:bg-[#0D1524] border border-slate-200/90 dark:border-[#1E2D44] shadow-xs">
        <div className="flex items-center gap-3">
          <span className="p-2.5 rounded-2xl bg-rose-500/10 text-rose-600 dark:text-rose-400">
            <Scale className="w-6 h-6" />
          </span>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-base font-display font-extrabold text-slate-900 dark:text-white">
                Painel de Desvios de Jornada & Riscos Trabalhistas
              </h3>
              <span className="px-2 py-0.5 rounded text-[11px] font-mono font-bold bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400 border border-slate-200 dark:border-slate-700">
                Art. 59 CLT
              </span>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              Monitoramento preventivo de horas suplementares excessivas, passivo acumulado e débitos setoriais
            </p>
          </div>
        </div>

        {/* Toggle Semanal / Mensal */}
        <div className="p-1 rounded-xl bg-slate-100 dark:bg-[#131E33] border border-slate-200/90 dark:border-[#1E2D44] inline-flex items-center gap-1 shadow-2xs">
          <button
            onClick={() => setPeriodo('semanal')}
            className={`btn-pressable flex items-center gap-1.5 px-3 py-1.5 text-xs font-mono font-bold rounded-lg transition-all ${
              periodo === 'semanal'
                ? 'bg-white dark:bg-[#0D1524] text-sky-600 dark:text-sky-400 shadow-xs border border-slate-200/60 dark:border-sky-500/30'
                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
            }`}
          >
            <Calendar className="w-3.5 h-3.5" />
            Visão Semanal
          </button>
          <button
            onClick={() => setPeriodo('mensal')}
            className={`btn-pressable flex items-center gap-1.5 px-3 py-1.5 text-xs font-mono font-bold rounded-lg transition-all ${
              periodo === 'mensal'
                ? 'bg-white dark:bg-[#0D1524] text-sky-600 dark:text-sky-400 shadow-xs border border-slate-200/60 dark:border-sky-500/30'
                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
            }`}
          >
            <Calendar className="w-3.5 h-3.5" />
            Visão Mensal (Ciclo)
          </button>
        </div>
      </div>

      {/* 4 Cards de Telemetria de Risco */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Card 1: Críticos Art. 59 */}
        <div className="p-4 rounded-2xl bg-white dark:bg-[#0D1524] border border-slate-200/90 dark:border-[#1E2D44] shadow-xs flex flex-col justify-between">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400 font-mono">
            <span>Risco Crítico CLT</span>
            <ShieldAlert className="w-4 h-4 text-rose-500" />
          </div>
          <div className="my-2">
            <span className="text-3xl font-display font-extrabold text-rose-600 dark:text-rose-400 font-mono">
              {kpis?.total_colaboradores_criticos ?? 0}
            </span>
            <span className="text-xs text-slate-400 block mt-0.5">
              {periodo === 'semanal' ? '> 2h extras/dia na semana' : '> 40h extras acumuladas'}
            </span>
          </div>
          <div className="pt-2 border-t border-slate-100 dark:border-slate-800 text-[11px] text-rose-600 dark:text-rose-400 font-medium">
            🔴 Passivo Iminente
          </div>
        </div>

        {/* Card 2: Alerta de Débitos */}
        <div className="p-4 rounded-2xl bg-white dark:bg-[#0D1524] border border-slate-200/90 dark:border-[#1E2D44] shadow-xs flex flex-col justify-between">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400 font-mono">
            <span>Atenção (Débito)</span>
            <AlertTriangle className="w-4 h-4 text-amber-500" />
          </div>
          <div className="my-2">
            <span className="text-3xl font-display font-extrabold text-amber-600 dark:text-amber-400 font-mono">
              {kpis?.total_colaboradores_atencao ?? 0}
            </span>
            <span className="text-xs text-slate-400 block mt-0.5">
              Débito superior a 10% da jornada
            </span>
          </div>
          <div className="pt-2 border-t border-slate-100 dark:border-slate-800 text-[11px] text-amber-600 dark:text-amber-400 font-medium">
            🟡 Atrasos / Ausências
          </div>
        </div>

        {/* Card 3: Conformidade Operacional */}
        <div className="p-4 rounded-2xl bg-white dark:bg-[#0D1524] border border-slate-200/90 dark:border-[#1E2D44] shadow-xs flex flex-col justify-between">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400 font-mono">
            <span>Em Conformidade</span>
            <ShieldCheck className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="my-2">
            <span className="text-3xl font-display font-extrabold text-emerald-600 dark:text-emerald-400 font-mono">
              {kpis?.total_colaboradores_equilibrados ?? 0}
            </span>
            <span className="text-xs text-slate-400 block mt-0.5">
              Jornadas regulares CLT
            </span>
          </div>
          <div className="pt-2 border-t border-slate-100 dark:border-slate-800 text-[11px] text-emerald-600 dark:text-emerald-400 font-medium">
            🟢 Regime Regular
          </div>
        </div>

        {/* Card 4: Passivo Financeiro Total */}
        <div className="p-4 rounded-2xl bg-white dark:bg-[#0D1524] border border-slate-200/90 dark:border-[#1E2D44] shadow-xs flex flex-col justify-between">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400 font-mono">
            <span>Passivo Total Estimado</span>
            <Clock className="w-4 h-4 text-sky-500" />
          </div>
          <div className="my-2">
            <span className="text-3xl font-display font-extrabold text-slate-900 dark:text-white font-mono">
              +{(kpis?.passivo_horas_excedentes_total ?? 0).toFixed(1)}h
            </span>
            <span className="text-xs text-slate-400 block mt-0.5">
              Débitos totais: -{(kpis?.debito_horas_total ?? 0).toFixed(1)}h
            </span>
          </div>
          <div className="pt-2 border-t border-slate-100 dark:border-slate-800 text-[11px] text-sky-600 dark:text-sky-400 font-medium font-mono">
            Saldo Líquido Consolidado
          </div>
        </div>
      </div>

      {/* Tabela de Departamentos e Matriz de Criticidade */}
      <div className="p-6 rounded-2xl bg-white dark:bg-[#0D1524] border border-slate-200/90 dark:border-[#1E2D44] shadow-xs">
        <div className="flex items-center justify-between mb-4 pb-3 border-b border-slate-100 dark:border-[#1E2D44]">
          <div>
            <h4 className="text-sm font-display font-bold text-slate-900 dark:text-white">
              Matriz de Risco Setorial por Departamento
            </h4>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              Departamentos ranqueados por severidade jurídica e passivo de horas acumuladas
            </p>
          </div>
          <span className="text-xs font-mono font-bold text-slate-400">
            {departamentos.length} {departamentos.length === 1 ? 'setor monitorado' : 'setores monitorados'}
          </span>
        </div>

        {isLoading ? (
          <div className="py-16 flex flex-col items-center justify-center gap-3 text-slate-400">
            <Loader2 className="w-6 h-6 animate-spin text-sky-500" />
            <span className="text-xs font-mono">Apurando matriz de risco de conformidade...</span>
          </div>
        ) : departamentos.length === 0 ? (
          <div className="py-12 text-center text-slate-400">
            <ShieldCheck className="w-8 h-8 mx-auto mb-2 opacity-40 text-emerald-500" />
            <p className="text-sm font-semibold">Nenhum departamento com inconformidade registrada</p>
          </div>
        ) : (
          <div className="space-y-3">
            {departamentos.map((dep) => {
              const isExpanded = !!expandedDeptos[dep.departamento];
              return (
                <div
                  key={dep.departamento}
                  className="rounded-2xl border border-slate-200/80 dark:border-[#1E2D44] bg-slate-50/50 dark:bg-[#131E33]/40 overflow-hidden transition-all"
                >
                  {/* Linha do Departamento */}
                  <div
                    onClick={() => toggleDepto(dep.departamento)}
                    className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 cursor-pointer hover:bg-slate-100/60 dark:hover:bg-[#131E33] transition-colors"
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <div className="p-2 rounded-xl bg-slate-200/70 dark:bg-[#0A101D] text-slate-700 dark:text-slate-300">
                        <Building2 className="w-4 h-4 text-sky-500" />
                      </div>
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <span className="font-display font-bold text-sm text-slate-900 dark:text-white truncate">
                            {dep.departamento}
                          </span>
                          <span className="text-xs text-slate-400 font-mono">
                            ({dep.total_colaboradores} colaboradores)
                          </span>
                        </div>
                        <p className="text-xs text-slate-500 dark:text-slate-400 truncate mt-0.5">
                          {dep.motivos[0] || 'Conformidade operacional mantida.'}
                        </p>
                      </div>
                    </div>

                    <div className="flex items-center gap-4 shrink-0">
                      <div className="flex items-center gap-3 font-mono text-xs">
                        <span className="text-emerald-600 dark:text-emerald-400 font-bold flex items-center gap-1">
                          <TrendingUp className="w-3.5 h-3.5" />
                          +{dep.horas_excedentes}h
                        </span>
                        <span className="text-rose-600 dark:text-rose-400 font-bold flex items-center gap-1">
                          <TrendingDown className="w-3.5 h-3.5" />
                          -{dep.horas_debito}h
                        </span>
                      </div>
                      <div>{getRiscoBadge(dep.nivel_risco)}</div>
                      <button className="text-slate-400 hover:text-slate-600 p-1">
                        {isExpanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                      </button>
                    </div>
                  </div>

                  {/* Detalhes Expansíveis de Colaboradores em Risco */}
                  {isExpanded && dep.colaboradores_risco.length > 0 && (
                    <div className="p-4 border-t border-slate-200/70 dark:border-[#1E2D44] bg-white/70 dark:bg-[#0D1524]/70 space-y-2 animate-in fade-in-50 duration-150">
                      <span className="text-xs font-mono font-bold text-slate-500 uppercase block mb-2">
                        Colaboradores com Desvios no Departamento ({dep.colaboradores_risco.length}):
                      </span>
                      <div className="grid gap-2 sm:grid-cols-2">
                        {dep.colaboradores_risco.map((colab) => (
                          <div
                            key={colab.id}
                            className="p-3 rounded-xl bg-slate-50 dark:bg-[#131E33] border border-slate-200 dark:border-[#1E2D44] text-xs flex flex-col gap-1.5"
                          >
                            <div className="flex items-center justify-between">
                              <span className="font-bold text-slate-900 dark:text-white font-display">
                                {colab.nome}
                              </span>
                              <span className="font-mono font-bold text-slate-700 dark:text-slate-300">
                                {colab.saldo_horas >= 0 ? `+${colab.saldo_horas}h` : `${colab.saldo_horas}h`}
                              </span>
                            </div>
                            <span className="text-[11px] text-slate-400 flex items-center gap-1">
                              <Briefcase className="w-3 h-3 shrink-0" />
                              {colab.cargo || 'Colaborador'}
                            </span>
                            <p className="text-[11px] text-rose-600 dark:text-rose-400 font-sans italic mt-0.5">
                              {colab.motivo}
                            </p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
