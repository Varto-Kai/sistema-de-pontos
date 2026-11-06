import React from 'react';

export interface BadgeProps {
  children: React.ReactNode;
  variant?: 'orange' | 'blue' | 'emerald' | 'rose' | 'slate';
  className?: string;
}

export const Badge: React.FC<BadgeProps> = ({ children, variant = 'slate', className = '' }) => {
  const variantStyles = {
    orange: 'bg-orange-50 text-[#FF4800] border-orange-200 dark:bg-orange-950/40 dark:text-orange-400 dark:border-orange-800/60',
    blue: 'bg-blue-50 text-[#141CC9] border-blue-200 dark:bg-blue-950/40 dark:text-blue-300 dark:border-blue-800/60',
    emerald: 'bg-emerald-50 text-[#46C655] border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-400 dark:border-emerald-800/60',
    rose: 'bg-rose-50 text-[#E95095] border-rose-200 dark:bg-rose-950/40 dark:text-rose-400 dark:border-rose-800/60',
    slate: 'bg-slate-100 text-slate-700 border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700',
  };

  return (
    <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold border ${variantStyles[variant]} ${className}`.trim()}>
      {children}
    </span>
  );
};