import React from 'react';
import { Sun, Moon } from 'lucide-react';
import { useThemeStore } from '@/core/theme/theme-store';

export const ThemeToggle: React.FC = () => {
  const { resolvedTheme, toggleTheme } = useThemeStore();
  const isDark = resolvedTheme === 'dark';
  const label = isDark ? 'Mudar para Modo Claro (Papel)' : 'Mudar para Modo Escuro (Tinta)';

  return (
    <button
      type="button"
      id="theme-toggle-btn"
      onClick={toggleTheme}
      title={label}
      aria-label={label}
      className="inline-flex h-11 w-11 items-center justify-center rounded-full border border-[var(--p-line)] bg-[var(--p-surface)] text-[var(--p-ink)] hover:border-[var(--p-line-strong)] transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)] focus-visible:ring-offset-2 cursor-pointer"
    >
      {isDark ? (
        <Sun className="w-4 h-4 text-[var(--warn)]" aria-hidden="true" />
      ) : (
        <Moon className="w-4 h-4 text-[var(--p-accent)]" aria-hidden="true" />
      )}
    </button>
  );
};
