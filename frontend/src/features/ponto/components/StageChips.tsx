import React from 'react';
import { CheckCircle2, Clock, PlusCircle } from 'lucide-react';
import { StageStatus, ProximaEtapaInfo } from '../types';

export interface StageChipsProps {
  etapas?: StageStatus[];
  proximaEtapa?: ProximaEtapaInfo | null;
  batidasRealizadasCount?: number;
  className?: string;
}

const DEFAULT_STAGES: StageStatus[] = [
  {
    indice: 1,
    nome: 'Entrada',
    horario_previsto: '08:00',
    realizada: false,
    horario_registrado: null,
    nsr: null,
  },
  {
    indice: 2,
    nome: 'Intervalo',
    horario_previsto: '12:00',
    realizada: false,
    horario_registrado: null,
    nsr: null,
  },
  {
    indice: 3,
    nome: 'Retorno',
    horario_previsto: '13:00',
    realizada: false,
    horario_registrado: null,
    nsr: null,
  },
  {
    indice: 4,
    nome: 'Saída',
    horario_previsto: '17:00',
    realizada: false,
    horario_registrado: null,
    nsr: null,
  },
];

export const StageChips: React.FC<StageChipsProps> = ({
  etapas = DEFAULT_STAGES,
  proximaEtapa,
  batidasRealizadasCount = 0,
  className = '',
}) => {
  // As 4 primeiras etapas contratuais
  const baseStages = etapas.length > 0 ? etapas.slice(0, 4) : DEFAULT_STAGES;
  // Marcações extras (se houver mais de 4 batidas realizadas)
  const extraStages = etapas.length > 4 ? etapas.slice(4) : [];

  return (
    <div
      className={`rounded-2xl bg-white dark:bg-slate-900/90 border border-slate-200/80 dark:border-slate-800 p-5 shadow-sm backdrop-blur-sm ${className}`}
    >
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-[#46C655]/10 dark:bg-[#46C655]/20 flex items-center justify-center text-[#46C655]">
            <Clock className="w-4 h-4 text-[#46C655]" />
          </div>
          <div>
            <h3 className="font-display font-bold text-sm text-slate-900 dark:text-white">
              Ciclo Diário de Marcações (4 Etapas CLT)
            </h3>
            <p className="text-[11px] text-slate-500 font-mono">
              Jornada Contratual • Art. 74 CLT & Portaria 671
            </p>
          </div>
        </div>

        <span className="text-xs font-mono font-semibold px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
          {batidasRealizadasCount}/4 Concluídas
        </span>
      </div>

      {/* Grade com as 4 Etapas Contratuais */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {baseStages.map((stage, idx) => {
          const isRealizada = stage.realizada;
          const isProxima =
            !isRealizada &&
            (proximaEtapa?.indice === stage.indice ||
              (!proximaEtapa && idx === batidasRealizadasCount));

          return (
            <div
              key={stage.indice}
              className={`p-3.5 rounded-xl border transition-all ${
                isRealizada
                  ? 'bg-[#46C655]/10 dark:bg-[#46C655]/15 border-[#46C655]/40 text-slate-900 dark:text-white shadow-xs'
                  : isProxima
                    ? 'bg-[#FF4800]/10 dark:bg-[#FF4800]/15 border-[#FF4800] text-slate-900 dark:text-white ring-1 ring-[#FF4800]/30 shadow-xs'
                    : 'bg-slate-50 dark:bg-slate-800/30 border-slate-200/80 dark:border-slate-800 text-slate-400 dark:text-slate-500'
              }`}
            >
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-[11px] font-mono font-medium text-slate-500 dark:text-slate-400">
                  {stage.indice}. {stage.nome}
                </span>

                {isRealizada ? (
                  <CheckCircle2 className="w-4 h-4 text-[#46C655] shrink-0" />
                ) : isProxima ? (
                  <span className="relative flex h-2 w-2">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#FF4800] opacity-75" />
                    <span className="relative inline-flex rounded-full h-2 w-2 bg-[#FF4800]" />
                  </span>
                ) : (
                  <span className="w-2 h-2 rounded-full bg-slate-300 dark:bg-slate-700" />
                )}
              </div>

              {/* Horário Principal (Registrado se Realizada, ou Previsto se Pendente) */}
              <div className="flex items-baseline justify-between mt-1">
                <span
                  className={`text-lg font-mono font-bold tracking-tight ${
                    isRealizada
                      ? 'text-[#288333] dark:text-[#79DCA6]'
                      : isProxima
                        ? 'text-[#FF4800]'
                        : 'text-slate-500 dark:text-slate-400'
                  }`}
                >
                  {isRealizada ? stage.horario_registrado : stage.horario_previsto}
                </span>

                {/* Tag de Status */}
                {isRealizada ? (
                  <span className="text-[10px] font-mono text-[#288333] dark:text-[#79DCA6] font-semibold">
                    {stage.nsr ? `NSR #${stage.nsr}` : 'Confirmada'}
                  </span>
                ) : isProxima ? (
                  <span className="text-[10px] font-mono text-[#FF4800] font-semibold">
                    Próxima
                  </span>
                ) : (
                  <span className="text-[10px] font-mono text-slate-400">Pendente</span>
                )}
              </div>

              {/* Sub-rótulo de horário contratual previsto quando realizada */}
              {isRealizada && stage.horario_previsto && (
                <div className="text-[10px] font-mono text-slate-400 mt-0.5">
                  Escala: {stage.horario_previsto}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Marcações Extras se houver mais de 4 batidas realizadas (Art. 74 CLT Portaria 671) */}
      {extraStages.length > 0 && (
        <div className="mt-3 pt-3 border-t border-slate-200/80 dark:border-slate-800">
          <div className="flex items-center gap-1.5 text-xs font-mono font-medium text-slate-600 dark:text-slate-300 mb-2">
            <PlusCircle className="w-3.5 h-3.5 text-[#141CC9]" />
            <span>Marcações Suplementares / Extras (Portaria 671):</span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {extraStages.map((extra) => (
              <div
                key={extra.indice}
                className="p-2.5 rounded-xl bg-[#5646CE]/10 border border-[#5646CE]/30 text-xs font-mono"
              >
                <div className="text-[10px] text-slate-500">{extra.nome}</div>
                <div className="font-bold text-[#5646CE] dark:text-indigo-400">
                  {extra.horario_registrado}
                </div>
                <div className="text-[9px] text-slate-400">NSR #{extra.nsr}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
