import { useEffect, useMemo, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  LogOut,
  Menu,
  Moon,
  RefreshCw,
  Sun,
  ChevronDown,
} from 'lucide-react';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { ClockColon } from '@/components/cockpit/ClockColon';
import { useAuthStore } from '@/core/auth/auth-store';
import { useOfflineQueueStore } from '@/core/store/offline-queue-store';
import { useThemeStore } from '@/core/theme/theme-store';
import { useLiveClock } from '@/core/hooks/useLiveClock';
import { useIntegrityStatus } from '@/core/hooks/useIntegrityStatus';
import { ROLE_LABEL, homeFor } from '@/core/auth/rbac';
import { MegaMenu } from './MegaMenu';
import { MobileNavSheet } from './MobileNavSheet';
import { CommandPalette } from './CommandPalette';
import { StatusStrip } from './StatusStrip';
import { visibleGroups } from './navigation';
import { cn } from '@/lib/utils';

function initialsOf(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return '?';
  const first = parts[0][0] ?? '';
  const last = parts.length > 1 ? parts[parts.length - 1][0] : '';
  return (first + last).toUpperCase();
}

/**
 * Top Dynamic Action Bar — 64px, opaca, hairline inferior.
 * Marca · MegaMenu (RBAC) · relógio do dispositivo · fila · ⌘K · usuário.
 * No mobile vira marca + relógio + botão de menu (sheet).
 */
export function TopBar() {
  const navigate = useNavigate();
  const location = useLocation();
  const { user, logout } = useAuthStore();
  const { queue, isSyncing, isOfflineMode, syncError, lastSyncedCount, syncQueue } =
    useOfflineQueueStore();
  const { resolvedTheme, toggleTheme } = useThemeStore();
  const { formattedTime } = useLiveClock();
  const integrity = useIntegrityStatus();

  const [mobileOpen, setMobileOpen] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);

  const role = user?.role;
  const isDark = resolvedTheme === 'dark';
  const groups = useMemo(() => visibleGroups(role), [role]);
  const displayName = user?.colaborador_nome || user?.email || 'Usuário';
  const roleLabel = role ? ROLE_LABEL[role] : 'Sessão';
  const queueLength = queue.length;

  // ⌘K / Ctrl+K
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        setPaletteOpen((open) => !open);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

  const handleLogout = async () => {
    if (queueLength > 0) {
      const confirmed = window.confirm(
        `Você possui ${queueLength} marcação(ões) offline pendentes. Deseja sair agora?`
      );
      if (!confirmed) return;
    }
    await logout();
    navigate('/login', { replace: true });
  };

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-[var(--p-line)] bg-[var(--p-bg)]">
        <div className="mx-auto flex h-16 items-center gap-3 px-4 md:px-6 lg:px-8">
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            aria-label="Abrir menu de navegação"
            className="inline-flex size-11 shrink-0 items-center justify-center rounded-full text-[var(--p-ink)] transition-colors hover:bg-[var(--p-surface)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)] lg:hidden"
          >
            <Menu className="size-5" aria-hidden="true" />
          </button>

          <Link
            to={homeFor(role)}
            className="flex shrink-0 items-center gap-2.5 rounded-[var(--r-sm)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]"
            aria-label="Kairós — início"
          >
            <span className="flex size-8 items-center justify-center rounded-[var(--r-sm)] bg-[var(--p-action)] text-sm font-semibold text-[var(--p-action-ink)]">
              K
            </span>
            <span className="hidden flex-col leading-none sm:flex">
              <span className="text-[15px] font-semibold tracking-[-0.02em] text-[var(--p-ink)]">
                Kairós
              </span>
              <span className="mt-1 font-mono text-[9px] uppercase tracking-[0.16em] text-[var(--p-muted)]">
                REP-P
              </span>
            </span>
          </Link>

          <div className="ml-2 hidden lg:block">
            <MegaMenu
              groups={groups}
              role={role}
              queueLength={queueLength}
              integrity={integrity}
              clock={formattedTime}
              roleLabel={roleLabel}
            />
          </div>

          <div className="ml-auto flex items-center gap-1.5">
            <ClockColon time={formattedTime} className="hidden px-2 sm:inline-flex" />

            {queueLength > 0 && (
              <button
                type="button"
                onClick={() => syncQueue()}
                disabled={isSyncing}
                title="Clique para sincronizar a fila offline"
                className="inline-flex h-9 items-center gap-1.5 rounded-full border border-[var(--warn)]/40 px-2.5 font-mono text-[11px] text-[var(--warn)] transition-colors hover:bg-[var(--warn)]/10 disabled:opacity-60"
              >
                <RefreshCw className={cn('size-3.5', isSyncing && 'animate-spin')} aria-hidden="true" />
                {queueLength}
              </button>
            )}

            <button
              type="button"
              onClick={() => setPaletteOpen(true)}
              aria-label="Busca rápida (Ctrl K)"
              className="hidden h-9 items-center gap-1.5 rounded-full border border-[var(--p-line)] px-3 font-mono text-[11px] text-[var(--p-muted)] transition-colors hover:border-[var(--p-line-strong)] hover:text-[var(--p-ink)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)] md:inline-flex"
            >
              <span aria-hidden="true">⌘K</span>
            </button>

            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <button
                  type="button"
                  aria-label={`Menu da conta de ${displayName}`}
                  className="inline-flex h-11 items-center gap-2 rounded-full pl-1 pr-2 transition-colors hover:bg-[var(--p-surface)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]"
                >
                  <Avatar className="size-8">
                    <AvatarFallback className="bg-[var(--p-surface)] font-mono text-[11px] font-medium text-[var(--p-ink)]">
                      {initialsOf(displayName)}
                    </AvatarFallback>
                  </Avatar>
                  <ChevronDown className="hidden size-3.5 text-[var(--p-muted)] sm:block" aria-hidden="true" />
                </button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-64 rounded-[var(--r-md)] border-[var(--p-line)] bg-[var(--p-card)]">
                <DropdownMenuLabel className="font-normal">
                  <span className="block truncate text-sm font-medium text-[var(--p-ink)]">
                    {displayName}
                  </span>
                  <span className="mt-0.5 block font-mono text-[10px] uppercase tracking-[0.08em] text-[var(--p-muted)]">
                    {roleLabel}
                  </span>
                </DropdownMenuLabel>
                <DropdownMenuSeparator className="bg-[var(--p-line)]" />
                <DropdownMenuItem
                  onSelect={() => toggleTheme()}
                  className="gap-2 focus:bg-[var(--p-bg)]"
                >
                  {isDark ? <Sun className="size-4" aria-hidden="true" /> : <Moon className="size-4" aria-hidden="true" />}
                  {isDark ? 'Modo claro' : 'Modo escuro'}
                </DropdownMenuItem>
                <DropdownMenuItem
                  onSelect={() => syncQueue()}
                  className="gap-2 focus:bg-[var(--p-bg)]"
                >
                  <RefreshCw className="size-4" aria-hidden="true" />
                  Sincronizar fila ({queueLength})
                </DropdownMenuItem>
                <DropdownMenuSeparator className="bg-[var(--p-line)]" />
                <DropdownMenuItem
                  onSelect={() => void handleLogout()}
                  className="gap-2 text-[var(--danger)] focus:bg-[var(--p-bg)] focus:text-[var(--danger)]"
                >
                  <LogOut className="size-4" aria-hidden="true" />
                  Sair
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
      </header>

      <StatusStrip
        clock={formattedTime}
        queueLength={queueLength}
        isSyncing={isSyncing}
        isOfflineMode={isOfflineMode}
        syncError={syncError}
        lastSyncedCount={lastSyncedCount}
        integrity={integrity}
      />

      <MobileNavSheet
        open={mobileOpen}
        onOpenChange={setMobileOpen}
        groups={groups}
        role={role}
        queueLength={queueLength}
        userName={displayName}
        roleLabel={roleLabel}
        onLogout={() => void handleLogout()}
      />

      <CommandPalette
        open={paletteOpen}
        onOpenChange={setPaletteOpen}
        role={role}
        isDark={isDark}
        onToggleTheme={toggleTheme}
        onSyncQueue={() => void syncQueue()}
        onLogout={() => void handleLogout()}
      />

      {/* Rota ativa anunciada para leitores de tela ao navegar */}
      <span className="sr-only" aria-live="polite">
        {location.pathname}
      </span>
    </>
  );
}
