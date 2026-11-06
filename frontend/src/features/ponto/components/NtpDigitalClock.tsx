import React from 'react';
import { Wifi, WifiOff, AlertTriangle, ShieldCheck } from 'lucide-react';

export interface NtpDigitalClockProps {
  timeString: string;
  dateString: string;
  isOnline: boolean;
  isSynced: boolean;
  isSkewed: boolean;
  offsetMs: number;
  batidasRealizadasCount?: number;
  className?: string;
}

export const NtpDigitalClock: React.FC<NtpDigitalClockProps> = ({
  timeString,
  dateString,
  isOnline,
  isSynced,
  isSkewed,
  offsetMs,
  batidasRealizadasCount = 0,
  className = '',
}) => {
  return (
    <div
      className={`rounded-2xl p-6 sm:p-7 text-white shadow-xl relative overflow-hidden ${className}`}
      style={{
        background: 'linear-gradient(135deg, #1A1A22 0%, #242638 60%, #141CC9 100%)',
      }}
    >
      {/* Decoração sutil de fundo */}
      <div
        className="absolute inset-0 opacity-10 pointer-events-none"
        style={{
          backgroundImage:
            'radial-gradient(circle at top right, #FF4800 0%, transparent 60%), radial-gradient(circle at bottom left, #141CC9 0%, transparent 70%)',
        }}
      />

      {/* Topo do Banner: Data e Badges de Status */}
      <div className="relative z-10 flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-white/10">
        <div>
          <span className="text-xs sm:text-sm font-medium text-slate-300 font-sans tracking-wide">
            {dateString}
          </span>
          <p className="text-[11px] text-slate-400 font-mono">
            Horário Oficial de Brasília • America/Sao_Paulo (-03:00)
          </p>
        </div>

        <div className="flex items-center gap-2">
          {/* Badge de Conexão e Sincronismo NTP */}
          {isOnline ? (
            <div className="flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#46C655]/20 text-[#79DCA6] border border-[#46C655]/40 text-xs font-mono font-semibold">
              <span className="w-2 h-2 rounded-full bg-[#46C655] animate-pulse" />
              <Wifi className="w-3.5 h-3.5 text-[#46C655]" />
              <span>{isSynced ? 'ONLINE • NTP SYNC' : 'ONLINE • SINCRONIZANDO'}</span>
            </div>
          ) : (
            <div className="flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#FF4800]/20 text-[#FF671C] border border-[#FF4800]/40 text-xs font-mono font-semibold">
              <WifiOff className="w-3.5 h-3.5 text-[#FF671C]" />
              <span>OFFLINE • CONTINGÊNCIA</span>
            </div>
          )}

          {/* Badge de Progresso do Dia */}
          <div className="px-2.5 py-1 rounded-full bg-white/10 border border-white/15 text-xs font-mono text-slate-200">
            {batidasRealizadasCount}/4 batidas
          </div>
        </div>
      </div>

      {/* Visor Digital Principal */}
      <div className="relative z-10 pt-5 flex flex-col sm:flex-row sm:items-baseline justify-between gap-3">
        <div>
          <div className="flex items-baseline gap-3">
            <span
              id="registro-relogio-digital"
              className="text-4xl sm:text-6xl font-mono font-bold tracking-tight text-white tnum drop-shadow-md"
            >
              {timeString}
            </span>
            <span className="text-xs sm:text-sm font-mono text-slate-400 font-normal">
              BRT (UTC-3)
            </span>
          </div>

          <p className="text-xs text-slate-300 mt-1 flex items-center gap-1.5">
            <ShieldCheck className="w-3.5 h-3.5 text-[#46C655]" />
            <span>Fé Pública Criptográfica • Portaria MTP 671/2021 (Art. 74 CLT)</span>
          </p>
        </div>

        {/* Alerta de Desvio de Relógio (se houver skew > 5 min) */}
        {isSkewed && (
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-amber-500/20 border border-amber-500/40 text-amber-200 text-xs font-mono">
            <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
            <span>
              Desvio local de {Math.round(Math.abs(offsetMs) / 60000)} min em relação ao servidor.
            </span>
          </div>
        )}
      </div>
    </div>
  );
};
