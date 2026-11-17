import React, { useState } from 'react';
import { LogIn, LogOut, Coffee, Clock, ArrowRight, ShieldCheck } from 'lucide-react';
import { Link } from 'react-router-dom';
import { MarcacaoAuditoriaModal } from '@/features/ponto/components/MarcacaoAuditoriaModal';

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

const TIPO_CONFIG: Record<string, { label: string; icon: any }> = {
  ENTRADA: {
    label: 'Entrada Turno',
    icon: LogIn,
  },
  SAIDA_INTERVALO: {
    label: 'Saída Intervalo',
    icon: Coffee,
  },
  RETORNO_INTERVALO: {
    label: 'Retorno Intervalo',
    icon: Clock,
  },
  SAIDA: {
    label: 'Saída Turno',
    icon: LogOut,
  },
};

export const RecentPunchesCard: React.FC<RecentPunchesCardProps> = ({ punches }) => {
  const [selectedMarcacaoId, setSelectedMarcacaoId] = useState<number | null>(null);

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
    <div className="card-taste rounded-2xl bg-white dark:bg-[#111622] p-6 shadow-xs border border-slate-200/90 dark:border-slate-800 flex flex-col justify-between h-[235px]">
      <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800/80">
        <div>
          <h3 className="font-display font-bold text-base text-slate-900 dark:text-white tracking-tight">
            Marcações Recentes
          </h3>
          <p className="text-[10px] font-mono text-slate-400">Sequência Contínua de NSR</p>
        </div>
        <Link
          to="/espelho"
          className="text-xs font-semibold text-sky-600 dark:text-sky-400 hover:text-sky-700 dark:hover:text-sky-300 flex items-center gap-1 transition-colors"
        >
          Ver Todas
          <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </div>

      <div className="space-y-2.5 my-auto">
        {items.slice(0, 3).map((item) => {
          const config = TIPO_CONFIG[item.tipo] || TIPO_CONFIG['ENTRADA'];
          const Icon = config.icon;

          return (
            <div
              key={item.id}
              onClick={() => typeof item.id === 'number' && setSelectedMarcacaoId(item.id)}
              className="flex items-center justify-between py-1.5 px-2.5 rounded-xl hover:bg-slate-50 dark:hover:bg-slate-800/40 transition-colors border border-transparent hover:border-slate-200/60 dark:hover:border-slate-700/50 cursor-pointer box-border"
              title="Clique para auditar comprovante e foto"
            >
              <div className="flex items-center gap-2.5">
                <div className="p-1.5 rounded-lg border bg-slate-50 dark:bg-slate-800/80 text-slate-700 dark:text-slate-300 border-slate-200/80 dark:border-slate-700/70">
                  <Icon className="w-3.5 h-3.5" />
                </div>
                <div>
                  <div className="text-xs font-semibold text-slate-800 dark:text-slate-200 leading-tight">
                    {config.label}
                  </div>
                  <div className="text-[10px] text-slate-400 font-mono">
                    {item.data}
                  </div>
                </div>
              </div>

              <div className="text-right">
                <div className="font-mono text-xs font-bold text-slate-900 dark:text-white">
                  {item.horario}
                </div>
                <div className="text-[9px] font-mono text-slate-400 flex items-center justify-end gap-1">
                  <ShieldCheck className="w-2.5 h-2.5 text-slate-400" />
                  <span>NSR #{item.nsr}</span>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      <MarcacaoAuditoriaModal
        marcacaoId={selectedMarcacaoId}
        onClose={() => setSelectedMarcacaoId(null)}
      />
    </div>
  );
};
