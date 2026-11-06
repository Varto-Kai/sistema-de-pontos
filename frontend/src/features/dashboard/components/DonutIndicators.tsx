import React from 'react';
import { MoreHorizontal } from 'lucide-react';
import { DonutRing } from '@/components/charts/DonutRing';

export interface IndicatorMetric {
  valueText: string;
  sublabel: string;
  progressPercent: number;
  strokeDashoffset?: number;
}

export interface DonutIndicatorsData {
  jornada?: Partial<IndicatorMetric>;
  etapas?: Partial<IndicatorMetric>;
  tolerancia?: Partial<IndicatorMetric>;
  fePublica?: Partial<IndicatorMetric>;
}

export interface DonutIndicatorsProps {
  data?: DonutIndicatorsData;
  hojeTrabalhadoMinutos?: number;
  hojePrevistoMinutos?: number;
  batidasRealizadas?: number;
  totalEtapas?: number;
  desvioMinutos?: number;
  repIntegridade100?: boolean;
  isLoading?: boolean;
  className?: string;
}

export const DonutIndicators: React.FC<DonutIndicatorsProps> = ({
  data,
  hojeTrabalhadoMinutos,
  hojePrevistoMinutos = 480,
  batidasRealizadas,
  totalEtapas = 4,
  desvioMinutos,
  repIntegridade100 = true,
  isLoading: _isLoading = false,
  className = '',
}) => {
  // Gauge 1: Jornada Hoje (default offset 50, text "08h" / "meta")
  let jornadaValue = data?.jornada?.valueText ?? '08h';
  let jornadaSub = data?.jornada?.sublabel ?? 'meta';
  let jornadaPercent = data?.jornada?.progressPercent ?? 75.12; // 201 * (1 - 0.7512) = 50
  let jornadaOffset = data?.jornada?.strokeDashoffset ?? 50;

  if (hojeTrabalhadoMinutos !== undefined && !data?.jornada) {
    if (hojeTrabalhadoMinutos > 0) {
      const h = Math.floor(hojeTrabalhadoMinutos / 60);
      const m = hojeTrabalhadoMinutos % 60;
      jornadaValue = `${String(h).padStart(2, '0')}h${m > 0 ? ` ${String(m).padStart(2, '0')}m` : ''}`;
      jornadaPercent = Math.min(100, Math.round((hojeTrabalhadoMinutos / hojePrevistoMinutos) * 100));
      jornadaOffset = Math.round(201 * (1 - jornadaPercent / 100));
    }
  }

  // Gauge 2: Etapas Dia (default offset 100, text "4/4" / "ciclo")
  let etapasValue = data?.etapas?.valueText ?? '4/4';
  let etapasSub = data?.etapas?.sublabel ?? 'ciclo';
  let etapasPercent = data?.etapas?.progressPercent ?? 50.25; // offset 100
  let etapasOffset = data?.etapas?.strokeDashoffset ?? 100;

  if (batidasRealizadas !== undefined && !data?.etapas) {
    etapasValue = `${batidasRealizadas}/${totalEtapas}`;
    etapasPercent = Math.min(100, Math.round((batidasRealizadas / totalEtapas) * 100));
    etapasOffset = Math.round(201 * (1 - etapasPercent / 100));
  }

  // Gauge 3: Tolerância CLT Art. 58 (default offset 35, text "±5m" / "Art. 58")
  let toleranciaValue = data?.tolerancia?.valueText ?? '±5m';
  let toleranciaSub = data?.tolerancia?.sublabel ?? 'Art. 58';
  let toleranciaPercent = data?.tolerancia?.progressPercent ?? 82.59; // offset 35
  let toleranciaOffset = data?.tolerancia?.strokeDashoffset ?? 35;

  if (desvioMinutos !== undefined && !data?.tolerancia) {
    const toleranciaMax = 10;
    const score = desvioMinutos <= toleranciaMax ? Math.max(0, 100 - (desvioMinutos / toleranciaMax) * 100) : 0;
    toleranciaPercent = score;
    toleranciaOffset = Math.round(201 * (1 - toleranciaPercent / 100));
  }

  // Gauge 4: Fé Pública REP-P (default offset 0, text "100%" / "REP-P")
  const fePublicaValue = data?.fePublica?.valueText ?? (repIntegridade100 ? '100%' : 'Audit');
  const fePublicaSub = data?.fePublica?.sublabel ?? 'REP-P';
  const fePublicaPercent = data?.fePublica?.progressPercent ?? 100;
  const fePublicaOffset = data?.fePublica?.strokeDashoffset ?? 0;

  return (
    <div className={`grid grid-cols-2 sm:grid-cols-4 gap-4 ${className}`.trim()}>
      {/* Gauge 1: Jornada Hoje (Card Destaque Tintado) */}
      <div
        className="p-4 rounded-2xl border border-[#46C655]/30 dark:border-[#46C655]/40 flex flex-col items-center text-center shadow-sm hover:shadow-md transition-shadow relative overflow-hidden"
        style={{
          background:
            'linear-gradient(145deg, rgba(70, 198, 85, 0.16), rgba(121, 220, 166, 0.06))',
        }}
      >
        <div className="w-full flex items-center justify-between text-[11px] font-semibold text-slate-700 dark:text-slate-300 mb-2">
          <span>Jornada Hoje</span>
          <MoreHorizontal className="w-3.5 h-3.5 text-slate-400 dark:text-slate-500 cursor-pointer" />
        </div>
        <DonutRing
          label="Jornada Hoje"
          sublabel={jornadaSub}
          valueText={jornadaValue}
          progressPercent={jornadaPercent}
          strokeDashoffset={jornadaOffset}
          color="#46C655"
          trackColor="rgba(70, 198, 85, 0.2)"
        />
      </div>

      {/* Gauge 2: Etapas Dia 4/4 */}
      <div className="p-4 rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900/90 backdrop-blur-md flex flex-col items-center text-center shadow-sm hover:shadow-md transition-shadow">
        <div className="w-full flex items-center justify-between text-[11px] font-semibold text-slate-600 dark:text-slate-400 mb-2">
          <span>Etapas Dia</span>
          <MoreHorizontal className="w-3.5 h-3.5 text-slate-300 dark:text-slate-600 cursor-pointer" />
        </div>
        <DonutRing
          label="Etapas Dia"
          sublabel={etapasSub}
          valueText={etapasValue}
          progressPercent={etapasPercent}
          strokeDashoffset={etapasOffset}
          color="#FF4800"
          trackColor="rgba(255, 72, 0, 0.15)"
        />
      </div>

      {/* Gauge 3: Tolerância CLT Art. 58 */}
      <div className="p-4 rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900/90 backdrop-blur-md flex flex-col items-center text-center shadow-sm hover:shadow-md transition-shadow">
        <div className="w-full flex items-center justify-between text-[11px] font-semibold text-slate-600 dark:text-slate-400 mb-2">
          <span>Tolerância</span>
          <MoreHorizontal className="w-3.5 h-3.5 text-slate-300 dark:text-slate-600 cursor-pointer" />
        </div>
        <DonutRing
          label="Tolerância CLT Art. 58"
          sublabel={toleranciaSub}
          valueText={toleranciaValue}
          progressPercent={toleranciaPercent}
          strokeDashoffset={toleranciaOffset}
          color="#5646CE"
          trackColor="rgba(86, 70, 206, 0.15)"
        />
      </div>

      {/* Gauge 4: Fé Pública 100% REP-P */}
      <div className="p-4 rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900/90 backdrop-blur-md flex flex-col items-center text-center shadow-sm hover:shadow-md transition-shadow">
        <div className="w-full flex items-center justify-between text-[11px] font-semibold text-slate-600 dark:text-slate-400 mb-2">
          <span>Fé Pública</span>
          <MoreHorizontal className="w-3.5 h-3.5 text-slate-300 dark:text-slate-600 cursor-pointer" />
        </div>
        <DonutRing
          label="Fé Pública 100% REP-P"
          sublabel={fePublicaSub}
          valueText={fePublicaValue}
          progressPercent={fePublicaPercent}
          strokeDashoffset={fePublicaOffset}
          color="#141CC9"
          trackColor="rgba(20, 28, 201, 0.15)"
        />
      </div>
    </div>
  );
};
