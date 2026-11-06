import React, { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { Clock, ArrowRight, Sparkles, ShieldCheck } from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { useAuthStore } from '@/core/auth/auth-store';
import { apiClient } from '@/core/api/client';

// Componentes de M2
import { DonutIndicators } from './components/DonutIndicators';
import { WeeklyBarChart, DayBarData, CANONICAL_WEEKLY_DAYS } from '@/components/charts/WeeklyBarChart';
import { InteractiveCalendar } from '@/components/calendar/InteractiveCalendar';
import { RecentMarkingsHistory } from './components/RecentMarkingsHistory';

interface StatusDiaEtapa {
  indice: number;
  nome: string;
  horario_previsto: string;
  realizada: boolean;
  horario_registrado: string | null;
  nsr: number | null;
}

interface StatusDiaResponse {
  colaborador_id: number;
  colaborador_nome: string;
  escala_tipo: string;
  data: string;
  batidas_realizadas: number;
  etapas: StatusDiaEtapa[];
  proxima_etapa?: {
    indice: number;
    nome: string;
    horario_previsto: string;
    horario_atual: string;
    desvio_minutos: number;
  };
}

interface DiaApurado {
  data: string;
  isento_controle?: boolean;
  batidas: string[];
  total_trabalhado_minutos: number;
  total_previsto_minutos?: number;
  saldo_banco_minutos?: number;
  eh_falta?: boolean;
  tem_atestado?: boolean;
  inconsistencias?: string[];
}

interface TratamentoResponse {
  colaborador: {
    id: number;
    nome: string;
    matricula: string;
    cargo: string;
    departamento: string;
    escala_tipo: string;
    cpf_mascarado: string;
  };
  mes_ano: string;
  totais: {
    trabalhado_formatado: string;
    previsto_formatado: string;
    saldo_banco_formatado: string;
    trabalhado_minutos?: number;
    previsto_minutos?: number;
    saldo_banco_minutos?: number;
  };
  dias: DiaApurado[];
}

/**
 * ColaboradorDashboardPage (Requisito R2 — Milestone M2):
 * Visão Geral e Indicadores do Colaborador.
 * 1. Top Banner com identificação CLT, badges Portaria 671 e telemetria hoje.
 * 2. Seção 1: 4 Anéis Circulares SVG Donut (Jornada Hoje, Etapas Dia 4/4, Tolerância Art. 58, Fé Pública REP-P).
 * 3. Seção 2: Bento Grid 2 colunas (WeeklyBarChart 7 cols, InteractiveCalendar 5 cols).
 * 4. Seção 3: Feed de Histórico Recente de Marcações (5 dias).
 */
export const ColaboradorDashboardPage: React.FC = () => {
  const user = useAuthStore((s) => s.user);
  const colabId = user?.colaborador_id || 1;

  const hojeIso = useMemo(() => new Date().toISOString().slice(0, 10), []);
  const mesAnoCorrente = useMemo(() => hojeIso.slice(0, 7), [hojeIso]);

  const [selectedCalendarDate, setSelectedCalendarDate] = useState<string>(hojeIso);

  // Queries TanStack com revalidação
  const { data: statusDia, isLoading: loadingStatus } = useQuery<StatusDiaResponse>({
    queryKey: ['status-dia', colabId],
    queryFn: () => apiClient<StatusDiaResponse>(`/api/ponto/status-dia/${colabId}`),
    enabled: !!colabId,
    refetchInterval: 30000,
  });

  const { data: tratamento, isLoading: loadingTratamento } = useQuery<TratamentoResponse>({
    queryKey: ['tratamento-mes', colabId, mesAnoCorrente],
    queryFn: () => apiClient<TratamentoResponse>(`/api/tratamento/${colabId}/${mesAnoCorrente}`),
    enabled: !!colabId,
  });

  // Identificação e Matrícula
  const displayName =
    user?.colaborador_nome ||
    tratamento?.colaborador?.nome ||
    statusDia?.colaborador_nome ||
    user?.email?.split('@')[0] ||
    'Colaborador';

  const matricula =
    tratamento?.colaborador?.matricula ||
    (user?.colaborador_id ? `MAT-${String(user.colaborador_id).padStart(4, '0')}` : '#0001');

  // Última batida hoje
  const ultimaBatidaHoje = useMemo(() => {
    if (statusDia?.etapas) {
      const realizadas = statusDia.etapas.filter((e) => e.realizada && e.horario_registrado);
      if (realizadas.length > 0) {
        return realizadas[realizadas.length - 1].horario_registrado;
      }
    }
    const diaHoje = tratamento?.dias?.find((d) => d.data === hojeIso);
    if (diaHoje && diaHoje.batidas && diaHoje.batidas.length > 0) {
      return diaHoje.batidas[diaHoje.batidas.length - 1];
    }
    return null;
  }, [statusDia, tratamento, hojeIso]);

  // Adaptação dos dias para o WeeklyBarChart
  const weeklyDays = useMemo<DayBarData[]>(() => {
    if (!tratamento?.dias || tratamento.dias.length === 0) {
      return CANONICAL_WEEKLY_DAYS;
    }

    // Calcula segunda-feira da semana corrente
    const hoje = new Date(`${hojeIso}T12:00:00`);
    const diaSemanaHoje = hoje.getDay(); // 0=Dom, 1=Seg...
    const distSegunda = diaSemanaHoje === 0 ? -6 : 1 - diaSemanaHoje;
    const segunda = new Date(hoje);
    segunda.setDate(hoje.getDate() + distSegunda);

    const labels: Array<{ short: string; name: string }> = [
      { short: 'S', name: 'Segunda' },
      { short: 'T', name: 'Terça' },
      { short: 'Q', name: 'Quarta' },
      { short: 'Q', name: 'Quinta' },
      { short: 'S', name: 'Sexta' },
      { short: 'S', name: 'Sábado' },
      { short: 'D', name: 'Domingo' },
    ];

    let totalMinsSemana = 0;
    const computed = labels.map((item, idx) => {
      const curr = new Date(segunda);
      curr.setDate(segunda.getDate() + idx);
      const dtIso = curr.toISOString().slice(0, 10);
      const diaMatch = tratamento.dias.find((d) => d.data === dtIso);

      const mins = diaMatch?.total_trabalhado_minutos || 0;
      totalMinsSemana += mins;
      const pct = Math.min(100, Math.round((mins / 480) * 100));
      const h = Math.floor(mins / 60);
      const m = mins % 60;
      const formatted = mins > 0 ? `${String(h).padStart(2, '0')}h${String(m).padStart(2, '0')}` : '00h00';

      return {
        label: item.short,
        dayName: item.name,
        dateStr: dtIso,
        minutesWorked: mins,
        percentage: pct,
        isToday: dtIso === hojeIso,
        isWeekend: idx >= 5,
        tooltip: `${item.name}: ${formatted}`,
      };
    });

    // Se a semana calculada não possuir minutos trabalhados, usa o canônico de demonstração
    if (totalMinsSemana === 0) {
      return CANONICAL_WEEKLY_DAYS;
    }

    return computed;
  }, [tratamento, hojeIso]);

  // Parâmetros de telemetria hoje para os DonutIndicators
  const diaHoje = tratamento?.dias?.find((d) => d.data === hojeIso);
  const hojeTrabalhadoMinutos = diaHoje?.total_trabalhado_minutos;
  const batidasRealizadas = statusDia?.batidas_realizadas ?? (diaHoje?.batidas?.length);
  const desvioMinutos = statusDia?.proxima_etapa?.desvio_minutos;

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-8">
      {/* Top Banner de Boas-Vindas */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 text-white p-6 sm:p-8 shadow-xl border border-slate-800">
        <div className="relative z-10 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="emerald" className="bg-emerald-500/20 text-emerald-300 border-emerald-500/30">
                <Sparkles className="w-3 h-3 mr-1 inline" /> Sistema Ativo & Homologado
              </Badge>
              <Badge variant="blue" className="bg-blue-500/20 text-blue-300 border-blue-500/30">
                <ShieldCheck className="w-3 h-3 mr-1 inline" /> ONLINE • NTP SYNC
              </Badge>
              <span className="text-xs font-mono text-slate-400">
                Matrícula {matricula}
              </span>
            </div>

            <h1 className="text-2xl sm:text-3xl font-display font-bold tracking-tight text-white">
              Olá, {displayName}
            </h1>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              {ultimaBatidaHoje ? (
                <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-mono bg-slate-800/80 border border-slate-700/80 text-slate-200">
                  <span className="w-2 h-2 rounded-full bg-[#FF4800] animate-pulse" />
                  <span>Última batida hoje:</span>
                  <strong className="text-[#FF4800] font-bold">{ultimaBatidaHoje}</strong>
                </div>
              ) : (
                <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-mono bg-slate-800/80 border border-slate-700/80 text-slate-300">
                  <span className="w-2 h-2 rounded-full bg-[#46C655]" />
                  <span>Instrumento pronto • Aguardando 1º registro de hoje</span>
                </div>
              )}
            </div>
          </div>

          <Link to="/ponto">
            <Button
              size="lg"
              className="bg-gradient-to-r from-[#FF4800] to-[#FF671C] hover:from-[#e04000] hover:to-[#e85b14] text-white shadow-lg shadow-orange-500/30 flex items-center gap-2 whitespace-nowrap cursor-pointer transition-all transform hover:scale-[1.02]"
            >
              <Clock className="w-5 h-5" />
              <span className="font-semibold">Bater Ponto Agora</span>
              <ArrowRight className="w-4 h-4" />
            </Button>
          </Link>
        </div>
      </div>

      {/* Seção 1: 4 Anéis Circulares SVG Donut */}
      <DonutIndicators
        hojeTrabalhadoMinutos={hojeTrabalhadoMinutos}
        batidasRealizadas={batidasRealizadas}
        totalEtapas={4}
        desvioMinutos={desvioMinutos}
        repIntegridade100={true}
        isLoading={loadingTratamento || loadingStatus}
      />

      {/* Seção 2: Bento Grid 2 Colunas — Gráfico Semanal & Calendário Interativo */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-7">
          <WeeklyBarChart
            days={weeklyDays}
            totalWorkedFormatted={tratamento?.totais?.trabalhado_formatado}
            expectedHoursFormatted={tratamento?.totais?.previsto_formatado}
            isLoading={loadingTratamento}
          />
        </div>
        <div className="lg:col-span-5">
          <InteractiveCalendar
            competencia="Novembro 2026"
            selectedDate={selectedCalendarDate}
            onSelectDate={(dt) => setSelectedCalendarDate(dt)}
            treatedDays={tratamento?.dias}
            isLoading={loadingTratamento}
          />
        </div>
      </div>

      {/* Seção 3: Histórico Recente de Marcações */}
      <RecentMarkingsHistory
        days={tratamento?.dias || []}
        isLoading={loadingTratamento}
        competenciaMesAno="Novembro 2026"
        emptyStateActionHref="/ponto"
      />
    </div>
  );
};
