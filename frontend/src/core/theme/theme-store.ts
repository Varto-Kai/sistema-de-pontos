import { create } from 'zustand';

export type ThemeMode = 'light' | 'dark' | 'system';

interface ThemeState {
  theme: ThemeMode;
  resolvedTheme: 'light' | 'dark';
  setTheme: (theme: ThemeMode) => void;
  toggleTheme: () => void;
}

export const getSystemTheme = (): 'light' | 'dark' => {
  if (typeof window === 'undefined' || !window.matchMedia) return 'light';
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
};

export const applyThemeToDOM = (resolved: 'light' | 'dark') => {
  if (typeof document === 'undefined') return;
  const root = document.documentElement;
  if (resolved === 'dark') {
    root.classList.add('dark');
  } else {
    root.classList.remove('dark');
  }
  root.style.colorScheme = resolved;
};

export const useThemeStore = create<ThemeState>((set, get) => {
  let storedTheme: ThemeMode | null = null;
  try {
    if (typeof localStorage !== 'undefined') {
      storedTheme = localStorage.getItem('kairos-theme') as ThemeMode | null;
    }
  } catch (_) {
    // localStorage inacessível (ex: sandbox/iframe/modo privado)
  }

  const initialTheme: ThemeMode = storedTheme || 'system';
  const initialResolved = initialTheme === 'system' ? getSystemTheme() : initialTheme;

  if (typeof window !== 'undefined') {
    applyThemeToDOM(initialResolved);

    // Listener para reagir a alterações na preferência do sistema operacional quando em modo 'system'
    try {
      const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
      const handleSystemChange = (e: MediaQueryListEvent) => {
        if (get().theme === 'system') {
          const nextResolved = e.matches ? 'dark' : 'light';
          applyThemeToDOM(nextResolved);
          set({ resolvedTheme: nextResolved });
        }
      };
      if (mediaQuery.addEventListener) {
        mediaQuery.addEventListener('change', handleSystemChange);
      } else if ((mediaQuery as any).addListener) {
        (mediaQuery as any).addListener(handleSystemChange);
      }
    } catch (_) {}
  }

  return {
    theme: initialTheme,
    resolvedTheme: initialResolved,
    setTheme: (theme: ThemeMode) => {
      const resolved = theme === 'system' ? getSystemTheme() : theme;
      try {
        if (typeof localStorage !== 'undefined') {
          localStorage.setItem('kairos-theme', theme);
        }
      } catch (_) {}
      applyThemeToDOM(resolved);
      set({ theme, resolvedTheme: resolved });
    },
    toggleTheme: () => {
      const currentResolved = get().resolvedTheme;
      const nextTheme = currentResolved === 'dark' ? 'light' : 'dark';
      get().setTheme(nextTheme);
    },
  };
});
