import React from 'react';
import { Compass, AlertTriangle, CheckCircle2, ShieldCheck } from 'lucide-react';
import { GpsLocationData, GpsSimulationMode } from '../types';

export interface GeofenceRadarProps {
  location: GpsLocationData;
  onSelectMode: (mode: GpsSimulationMode) => void;
  className?: string;
}

export const GeofenceRadar: React.FC<GeofenceRadarProps> = ({
  location,
  onSelectMode,
  className = '',
}) => {
  const isInside = location.isInsidePerimeter;
  const distance = location.distanceToSede;

  // Coordenadas visuais no radar SVG (centro: 120, 120)
  // Se estiver na sede (distância <= 200m), coloca dentro do anel de 85px
  // Se estiver fora, projeta para fora do anel (em torno de raio 105px)
  const userPinX = isInside ? 120 : 190;
  const userPinY = isInside ? 100 : 50;

  return (
    <div
      className={`rounded-2xl bg-white dark:bg-slate-900/90 border border-slate-200/80 dark:border-slate-800 p-5 shadow-sm backdrop-blur-sm ${className}`}
    >
      {/* Header do Widget */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-[#FF4800]/10 dark:bg-[#FF4800]/20 flex items-center justify-center text-[#FF4800]">
            <Compass className="w-4 h-4 animate-pulse" />
          </div>
          <div>
            <h3 className="font-display font-bold text-sm text-slate-900 dark:text-white">
              Radar Geofence 200m
            </h3>
            <p className="text-[11px] text-slate-500 font-mono tracking-tight">
              Portaria MTP 671 • Perímetro da Sede
            </p>
          </div>
        </div>

        {/* Badge de Conformidade Legal */}
        {isInside ? (
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[#46C655]/15 border border-[#46C655]/30 text-[#288333] dark:text-[#79DCA6] text-[11px] font-mono font-semibold">
            <CheckCircle2 className="w-3.5 h-3.5 text-[#46C655]" />
            <span>Dentro da Sede</span>
          </div>
        ) : (
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-amber-500/15 border border-amber-500/30 text-amber-700 dark:text-amber-400 text-[11px] font-mono font-semibold">
            <AlertTriangle className="w-3.5 h-3.5 text-amber-500" />
            <span>Perímetro Externo</span>
          </div>
        )}
      </div>

      {/* Visualizador de Radar SVG */}
      <div className="relative w-full aspect-square max-w-[260px] mx-auto rounded-2xl bg-[#0F1117] border border-slate-800 overflow-hidden flex items-center justify-center p-2 shadow-inner">
        {/* Micro-grid de fundo */}
        <div
          className="absolute inset-0 opacity-20 pointer-events-none"
          style={{
            backgroundImage:
              'radial-gradient(circle, #38bdf8 1px, transparent 1px), linear-gradient(to right, rgba(255,255,255,0.05) 1px, transparent 1px), linear-gradient(to bottom, rgba(255,255,255,0.05) 1px, transparent 1px)',
            backgroundSize: '16px 16px, 24px 24px, 24px 24px',
          }}
        />

        {/* SVG dos anéis e varredura */}
        <svg
          viewBox="0 0 240 240"
          className="w-full h-full relative z-10"
          aria-label="Radar de Geofence"
        >
          <defs>
            {/* Gradiente da linha de varredura rotativa */}
            <radialGradient id="sweepGradient" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#FF4800" stopOpacity="0.4" />
              <stop offset="80%" stopColor="#141CC9" stopOpacity="0.1" />
              <stop offset="100%" stopColor="transparent" stopOpacity="0" />
            </radialGradient>
          </defs>

          {/* Eixos Crosshair */}
          <line
            x1="120"
            y1="10"
            x2="120"
            y2="230"
            stroke="#334155"
            strokeWidth="1"
            strokeDasharray="2,3"
          />
          <line
            x1="10"
            y1="120"
            x2="230"
            y2="120"
            stroke="#334155"
            strokeWidth="1"
            strokeDasharray="2,3"
          />

          {/* Anéis Concêntricos de Alcance */}
          {/* Anel 50m */}
          <circle cx="120" cy="120" r="28" fill="none" stroke="#1e293b" strokeWidth="1" />
          <text x="123" y="96" fill="#64748b" fontSize="7" fontFamily="monospace">
            50m
          </text>

          {/* Anel 100m */}
          <circle cx="120" cy="120" r="56" fill="none" stroke="#1e293b" strokeWidth="1" />
          <text x="123" y="68" fill="#64748b" fontSize="7" fontFamily="monospace">
            100m
          </text>

          {/* Anel 200m Regulamentar (Destaque Principal) */}
          <circle
            cx="120"
            cy="120"
            r="85"
            fill={isInside ? 'rgba(70, 198, 85, 0.04)' : 'rgba(255, 72, 0, 0.03)'}
            stroke={isInside ? '#46C655' : '#FF4800'}
            strokeWidth="1.5"
            strokeDasharray={isInside ? 'none' : '4,3'}
            className="transition-colors duration-500"
          />
          <text
            x="123"
            y="39"
            fill={isInside ? '#46C655' : '#FF4800'}
            fontSize="7"
            fontFamily="monospace"
            fontWeight="bold"
          >
            200m (Limite Legal)
          </text>

          {/* Anel Horizonte Externo */}
          <circle
            cx="120"
            cy="120"
            r="110"
            fill="none"
            stroke="#0f172a"
            strokeWidth="1"
            strokeDasharray="1,4"
          />

          {/* Varredura Animada do Radar */}
          <g className="origin-center animate-[spin_6s_linear_infinite]">
            <path
              d="M 120 120 L 225 120 A 105 105 0 0 0 195 45 Z"
              fill="url(#sweepGradient)"
            />
            <line x1="120" y1="120" x2="225" y2="120" stroke="#FF4800" strokeWidth="1" opacity="0.7" />
          </g>

          {/* Vetor de Visada se estiver FORA do perímetro */}
          {!isInside && (
            <line
              x1="120"
              y1="120"
              x2={userPinX}
              y2={userPinY}
              stroke="#F59E0B"
              strokeWidth="1.5"
              strokeDasharray="3,3"
            />
          )}

          {/* Ponto Central Fixo: SEDE (Av. Paulista 1000) */}
          <circle cx="120" cy="120" r="5" fill="#141CC9" />
          <circle cx="120" cy="120" r="2.5" fill="#ffffff" />

          {/* Marcador Móvel: USUÁRIO */}
          <g className="transition-all duration-700 ease-out">
            {/* Efeito de pulso atrás do ponto */}
            <circle
              cx={userPinX}
              cy={userPinY}
              r={isInside ? '8' : '10'}
              fill={isInside ? '#46C655' : '#FF4800'}
              opacity="0.3"
              className="animate-ping"
            />
            {/* Ponto principal */}
            <circle
              cx={userPinX}
              cy={userPinY}
              r="4.5"
              fill={isInside ? '#46C655' : '#FF4800'}
              stroke="#ffffff"
              strokeWidth="1.5"
            />
          </g>
        </svg>

        {/* Coordenadas e Legenda Flutuante sobre o radar */}
        <div className="absolute bottom-2 left-2 right-2 flex items-center justify-between pointer-events-none px-1">
          <span className="text-[9px] font-mono text-slate-400 bg-slate-950/70 px-1.5 py-0.5 rounded">
            SEDE: Paulista 1000
          </span>
          <span
            className={`text-[9px] font-mono font-bold px-1.5 py-0.5 rounded ${
              isInside
                ? 'text-[#79DCA6] bg-[#46C655]/20'
                : 'text-amber-400 bg-amber-500/20'
            }`}
          >
            {distance !== null ? `${distance.toLocaleString('pt-BR')}m` : '--'}
          </span>
        </div>
      </div>

      {/* Telemetria Geodésica Numérica (DM Mono) */}
      <div className="mt-4 p-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800/80 font-mono text-xs">
        <div className="flex items-center justify-between text-slate-600 dark:text-slate-400 mb-1">
          <span className="text-[10px] uppercase tracking-wider text-slate-400">Latitude</span>
          <span className="font-semibold text-slate-800 dark:text-slate-200">
            {location.lat !== null ? location.lat.toFixed(6) : 'N/A (Desk)'}
          </span>
        </div>
        <div className="flex items-center justify-between text-slate-600 dark:text-slate-400 mb-1">
          <span className="text-[10px] uppercase tracking-wider text-slate-400">Longitude</span>
          <span className="font-semibold text-slate-800 dark:text-slate-200">
            {location.lng !== null ? location.lng.toFixed(6) : 'N/A (Desk)'}
          </span>
        </div>
        <div className="flex items-center justify-between text-slate-600 dark:text-slate-400 pt-1 border-t border-slate-200 dark:border-slate-800/60">
          <span className="text-[10px] uppercase tracking-wider text-slate-400">Precisão / Raio</span>
          <span className="font-semibold text-slate-800 dark:text-slate-200">
            ±{location.accuracy}m • Limite 200m
          </span>
        </div>
      </div>

      {/* Seletores de Modo de Simulação / GPS Real */}
      <div className="mt-3">
        <label className="block text-[11px] font-medium text-slate-500 dark:text-slate-400 mb-1.5">
          Origem do Sinal GPS:
        </label>
        <div className="grid grid-cols-3 gap-1.5">
          <button
            type="button"
            onClick={() => onSelectMode('sede')}
            className={`px-2 py-1.5 rounded-lg text-xs font-medium transition cursor-pointer text-center ${
              location.mode === 'sede'
                ? 'bg-[#141CC9] text-white font-semibold shadow-sm'
                : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700'
            }`}
          >
            Sede (0m)
          </button>
          <button
            type="button"
            onClick={() => onSelectMode('externo')}
            className={`px-2 py-1.5 rounded-lg text-xs font-medium transition cursor-pointer text-center ${
              location.mode === 'externo'
                ? 'bg-amber-600 text-white font-semibold shadow-sm'
                : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700'
            }`}
          >
            Externo (6km)
          </button>
          <button
            type="button"
            onClick={() => onSelectMode('real')}
            className={`px-2 py-1.5 rounded-lg text-xs font-medium transition cursor-pointer text-center ${
              location.mode === 'real'
                ? 'bg-[#FF4800] text-white font-semibold shadow-sm'
                : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700'
            }`}
          >
            GPS Real
          </button>
        </div>
      </div>

      {/* Doutrina Portaria 671 (Legal Guarantee Notice) */}
      <div className="mt-3 p-2.5 rounded-xl bg-slate-100/70 dark:bg-slate-950/60 border border-slate-200/80 dark:border-slate-800/60 text-[10px] text-slate-500 dark:text-slate-400 flex items-start gap-2">
        <ShieldCheck className="w-3.5 h-3.5 text-[#141CC9] shrink-0 mt-0.5" />
        <span>
          <strong>Doutrina Portaria 671:</strong> O registro de ponto <u>jamais é bloqueado</u> por
          estar fora da sede. Marcações externas recebem anotação fiscal{' '}
          <code className="text-[#FF4800] font-mono">FORA_GEOFENCE</code> e são aceitas
          normalmente.
        </span>
      </div>
    </div>
  );
};
