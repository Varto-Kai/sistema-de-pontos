import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import * as Dialog from '@radix-ui/react-dialog';
import { ArrowRight, LogOut, Moon, RefreshCw, Search, Sun, type LucideIcon } from 'lucide-react';
import type { UserRole } from '@/core/auth/auth-store';
import { resolveTitle, visibleItems, type NavItemConfig } from './navigation';
import { cn } from '@/lib/utils';

interface CommandPaletteProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  role: UserRole | undefined;
  isDark: boolean;
  onToggleTheme: () => void;
  onSyncQueue: () => void;
  onLogout: () => void;
}

interface PaletteAction {
  id: string;
  label: string;
  hint: string;
  icon: LucideIcon;
  run: () => void;
}

function normalize(value: string): string {
  return value
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase();
}

/**
 * Busca rápida ⌘K / Ctrl+K. Rotas do papel atual + ações de sessão.
 * Foco preso pelo Radix Dialog; setas navegam, Enter executa, Esc fecha.
 */
export function CommandPalette({
  open,
  onOpenChange,
  role,
  isDark,
  onToggleTheme,
  onSyncQueue,
  onLogout,
}: CommandPaletteProps) {
  const navigate = useNavigate();
  const [query, setQuery] = useState('');
  const [activeIndex, setActiveIndex] = useState(0);

  const routeActions = useMemo<PaletteAction[]>(() => {
    const toAction = (item: NavItemConfig): PaletteAction => ({
      id: item.url,
      label: resolveTitle(item.title, role),
      hint: item.url,
      icon: item.icon,
      run: () => {
        navigate(item.url);
        onOpenChange(false);
      },
    });
    return visibleItems(role).map(toAction);
  }, [role, navigate, onOpenChange]);

  const actions = useMemo<PaletteAction[]>(
    () => [
      ...routeActions,
      {
        id: 'theme',
        label: isDark ? 'Mudar para Modo Claro (Papel)' : 'Mudar para Modo Escuro (Tinta)',
        hint: 'tema',
        icon: isDark ? Sun : Moon,
        run: () => {
          onToggleTheme();
          onOpenChange(false);
        },
      },
      {
        id: 'sync',
        label: 'Sincronizar fila offline',
        hint: 'fila',
        icon: RefreshCw,
        run: () => {
          onSyncQueue();
          onOpenChange(false);
        },
      },
      {
        id: 'logout',
        label: 'Sair da sessão',
        hint: 'sessão',
        icon: LogOut,
        run: () => {
          onOpenChange(false);
          onLogout();
        },
      },
    ],
    [routeActions, isDark, onToggleTheme, onSyncQueue, onLogout, onOpenChange]
  );

  const filtered = useMemo(() => {
    const term = normalize(query.trim());
    if (!term) return actions;
    return actions.filter((action) =>
      normalize(`${action.label} ${action.hint}`).includes(term)
    );
  }, [actions, query]);

  useEffect(() => {
    setActiveIndex(0);
  }, [query, open]);

  useEffect(() => {
    if (!open) setQuery('');
  }, [open]);

  const execute = (action: PaletteAction | undefined) => {
    if (action) action.run();
  };

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-[rgb(20_21_15/0.48)] data-[state=open]:animate-in data-[state=open]:fade-in-0" />
        <Dialog.Content
          aria-label="Busca rápida"
          className="fixed left-1/2 top-[12vh] z-50 w-[min(560px,calc(100vw-2rem))] -translate-x-1/2 overflow-hidden rounded-[var(--r-xl)] border border-[var(--p-line)] bg-[var(--p-card)] shadow-[var(--shadow-float)]"
        >
          <Dialog.Title className="sr-only">Busca rápida</Dialog.Title>
          <div className="flex items-center gap-3 border-b border-[var(--p-line)] px-4">
            <Search className="size-4 shrink-0 text-[var(--p-muted)]" aria-hidden="true" />
            <input
              autoFocus
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === 'ArrowDown') {
                  event.preventDefault();
                  setActiveIndex((i) => (filtered.length ? (i + 1) % filtered.length : 0));
                } else if (event.key === 'ArrowUp') {
                  event.preventDefault();
                  setActiveIndex((i) =>
                    filtered.length ? (i - 1 + filtered.length) % filtered.length : 0
                  );
                } else if (event.key === 'Enter') {
                  event.preventDefault();
                  execute(filtered[activeIndex]);
                }
              }}
              placeholder="Buscar rota ou ação…"
              aria-label="Buscar rota ou ação"
              className="h-14 w-full bg-transparent text-base text-[var(--p-ink)] placeholder:text-[var(--p-muted)] focus:outline-none"
            />
            <kbd className="hidden shrink-0 rounded-[var(--r-sm)] border border-[var(--p-line)] px-1.5 py-0.5 font-mono text-[10px] text-[var(--p-muted)] sm:block">
              ESC
            </kbd>
          </div>

          <ul role="listbox" aria-label="Resultados" className="max-h-[52vh] overflow-y-auto p-2">
            {filtered.length === 0 && (
              <li className="px-3 py-6 text-center text-sm text-[var(--p-muted)]">
                Nada encontrado para “{query}”.
              </li>
            )}
            {filtered.map((action, index) => {
              const Icon = action.icon;
              const selected = index === activeIndex;
              return (
                <li key={action.id} role="option" aria-selected={selected}>
                  <button
                    type="button"
                    onMouseEnter={() => setActiveIndex(index)}
                    onClick={() => execute(action)}
                    className={cn(
                      'flex w-full items-center gap-3 rounded-[var(--r-md)] px-3 py-2.5 text-left transition-colors duration-[var(--m-in)]',
                      'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]',
                      selected ? 'bg-[var(--p-bg)]' : 'hover:bg-[var(--p-bg)]'
                    )}
                  >
                    <Icon className="size-4 shrink-0 text-[var(--p-accent)]" aria-hidden="true" />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-medium text-[var(--p-ink)]">
                        {action.label}
                      </span>
                      <span className="block truncate font-mono text-[10px] uppercase tracking-[0.08em] text-[var(--p-muted)]">
                        {action.hint}
                      </span>
                    </span>
                    <ArrowRight
                      className={cn(
                        'size-3.5 shrink-0 transition-opacity',
                        selected ? 'opacity-100 text-[var(--p-muted)]' : 'opacity-0'
                      )}
                      aria-hidden="true"
                    />
                  </button>
                </li>
              );
            })}
          </ul>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
