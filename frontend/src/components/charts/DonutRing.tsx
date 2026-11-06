import React from 'react';

export interface DonutRingProps {
  label: string;
  sublabel: string;
  valueText: string;
  progressPercent: number; // 0 to 100
  color: string; // e.g. '#FF4800', '#46C655', '#5646CE', '#141CC9'
  trackColor: string;
  size?: number; // default 80 (radius 32, circumference 201)
  strokeWidth?: number; // default 6
  strokeDashoffset?: number; // optional explicit offset override
  className?: string;
}

const RADIUS = 32;
const CIRCUMFERENCE = 201; // 2 * Math.PI * 32 ~= 201.06 px

/**
 * DonutRing: Circular SVG progress ring conforming to exact mathematical specs:
 * viewBox="0 0 80 80", cx="40", cy="40", r="32", stroke-width="6", stroke-linecap="round", stroke-dasharray="201"
 * Offset formula: round(201 * (1 - progressPercent / 100))
 * Rotation: -90deg from 12 o'clock, transition stroke-dashoffset 0.6s
 */
export const DonutRing: React.FC<DonutRingProps> = ({
  label,
  sublabel,
  valueText,
  progressPercent,
  color,
  trackColor,
  size = 80,
  strokeWidth = 6,
  strokeDashoffset: explicitOffset,
  className = '',
}) => {
  const clampedProgress = Math.min(100, Math.max(0, progressPercent));
  const calculatedOffset = Math.round(CIRCUMFERENCE * (1 - clampedProgress / 100));
  const offset = explicitOffset !== undefined ? explicitOffset : calculatedOffset;

  return (
    <div
      className={`relative inline-flex items-center justify-center ${className}`.trim()}
      style={{ width: size, height: size }}
      role="progressbar"
      aria-label={label}
      aria-valuenow={clampedProgress}
      aria-valuemin={0}
      aria-valuemax={100}
    >
      <svg
        className="overflow-visible"
        width={size}
        height={size}
        viewBox="0 0 80 80"
        fill="none"
      >
        {/* Track circle */}
        <circle
          cx="40"
          cy="40"
          r={RADIUS}
          stroke={trackColor}
          strokeWidth={strokeWidth}
          fill="none"
        />

        {/* Progress circle */}
        <circle
          cx="40"
          cy="40"
          r={RADIUS}
          stroke={color}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={CIRCUMFERENCE}
          strokeDashoffset={offset}
          fill="none"
          style={{
            transform: 'rotate(-90deg)',
            transformOrigin: '50% 50%',
            transition: 'stroke-dashoffset 0.6s cubic-bezier(0.4, 0, 0.2, 1)',
          }}
          className="-rotate-90 origin-center transition-[stroke-dashoffset] duration-600 ease-[cubic-bezier(0.4,0,0.2,1)]"
        />
      </svg>

      {/* Central content overlay */}
      <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none select-none text-center">
        <span className="text-sm font-extrabold font-mono tabular-nums leading-tight text-slate-800 dark:text-slate-100">
          {valueText}
        </span>
        <span className="text-[10px] font-sans font-medium leading-tight text-slate-500 dark:text-slate-400">
          {sublabel}
        </span>
      </div>
    </div>
  );
};
