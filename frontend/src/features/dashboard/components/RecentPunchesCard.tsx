import React from 'react';
import { LogIn, LogOut, Coffee, Clock, ShieldCheck, ArrowRight } from 'lucide-react';
import { Link } from 'react-router-dom';

export interface PunchRecord {
  id: string | number;
  tipo: 'ENTRADA' | 'SAIDA_INTERVALO' | 'RETORNO_INTERVALO' | 'SAIDA' | string;
  horario: string;
  data: string;
  nsr?: number | string;
  statusFiscal?: string;
}

interface RecentPunchesCardProps {
  punches?: PunchRecord[];
  onViewAll?: () => void;
}

const TIPO_CONFIG: Record<string, { label: string; icon: any; colorClass: string; bgClass: string }> = {
  ENTRADA: {
    label: 'Entrada Jornada',
    icon: LogIn,
    colorClass: 'text-[#46C655]',
    bgClass: 'bg-emerald-500/10 text-[#46C655]',
  },
  SAIDA_INTERVALO: {
    label: 'Saída Intervalo',
    icon: Coffee,
    colorClass: 'text-[#FF4800]',
    bgClass: 'bg-orange-500/10 text-[#FF4800]',
  },
  RETORNO_INTERVALO: {
    label: 'Retorno Intervalo',
    icon: Clock,
    colorClass: 'text-[#141CC9] dark:text-blue-400',
    bgClass: 'bg-blue-500/10 text-[#141CC9] dark:text-blue-400',
  },
  SAIDA: {
    label: 'Saída Fim de Turno',
    icon: LogOut,
    colorClass: 'text-[#E95095]',
    bgClass: 'bg-rose-500/10 text-[#E95095]',
  },
};

export const RecentPunchesCard: React.FC<RecentPunchesCardProps> = ({ punches }) => {
  // Dados de fallback caso não haja batidas recentes carregadas
  const items: PunchRecord[] = punches && punches.length > 0 ? punches : [
    {
      id: 1,
      tipo: 'ENTRADA',
      horario: '08:02',
      data: 'Hoje, 11 Nov',
      nsr: 12450,
      statusFiscal: 'NTP Assinado',
    },
    {
      id: 2,
      tipo: 'SAIDA_INTERVALO',
      horario: '12:05',
      data: 'Hoje, 11 Nov',
      nsr: 12451,
      statusFiscal: 'NTP Assinado',
    },
    {
      id: 3,
      tipo: 'RETORNO_INTERVALO',
      horario: '13:08',
      data: 'Hoje, 11 Nov',
      nsr: 12452,
      statusFiscal: 'NTP Assinado',
    },
  ];

  return (
    <div className="rounded-2xl bg-white dark:bg-slate-900 p-6 shadow-sm border border-slate-200/90 dark:border-slate-800 flex flex-col justify-between h-[235px]">
      <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800/80">
        <h3 className="font-display font-bold text-base text-slate-900 dark:text-white">
          Marcações Recentes
        </h3>
        <Link
          to="/espelho"
          className="text-xs font-semibold text-[#FF4800] hover:text-[#FF671C] flex items-center gap-1 transition-colors"
        >
          Ver Todas
          <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </div>

      <div className="space-y-3 my-auto">
        {items.slice(0, 3).map((item) => {
          const config = TIPO_CONFIG[item.tipo] || TIPO_CONFIG['ENTRADA'];
          const Icon = config.icon;

          return (
            <div
              key={item.id}
              className="flex items-center justify-between py-1 hover:bg-slate-50/50 dark:hover:bg-slate-800/40 rounded-xl px-2 transition-colors"
            >
              <div className="flex items-center gap-3">
                <div
                  className={`w-10 h-10 rounded-full flex items-center justify-center shrink-0 ${config.bgClass}`}
                >
                  <Icon className="w-5 h-5" />
                </div>
                <div>
                  <div className="text-xs font-bold text-slate-900 dark:text-slate-100">
                    {config.label}
                  </div>
                  <div className="text-[11px] text-slate-400 font-medium">
                    {item.data}
                  </div>
                </div>
              </div>

              <div className="text-right">
                <div className={`font-mono text-sm font-bold ${config.colorClass}`}>
                  {item.horario}
                </div>
                <div className="flex items-center gap-1 justify-end text-[10px] text-slate-400 font-mono">
                  <ShieldCheck className="w-3 h-3 text-emerald-500" />
                  <span>NSR #{item.nsr || '001'}</span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
