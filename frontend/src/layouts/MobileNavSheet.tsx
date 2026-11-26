import { Link, useLocation } from 'react-router-dom';
import { LogOut } from 'lucide-react';
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';
import { ThemeToggle } from '@/components/ui/ThemeToggle';
import type { UserRole } from '@/core/auth/auth-store';
import { resolveTitle, type NavGroupConfig } from './navigation';
import { cn } from '@/lib/utils';

interface MobileNavSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  groups: NavGroupConfig[];
  role: UserRole | undefined;
  queueLength: number;
  userName: string;
  roleLabel: string;
  onLogout: () => void;
}

/**
 * Navegação mobile: sheet full-height com os mesmos grupos do MegaMenu.
 * Fecha ao navegar; nenhum item fixo além da TopBar.
 */
export function MobileNavSheet({
  open,
  onOpenChange,
  groups,
  role,
  queueLength,
  userName,
  roleLabel,
  onLogout,
}: MobileNavSheetProps) {
  const location = useLocation();

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side="left" className="flex w-[min(360px,88vw)] flex-col p-0">
        <SheetHeader className="border-b border-[var(--p-line)] px-5 py-4 text-left">
          <SheetTitle className="flex items-center gap-3">
            <span className="flex size-8 items-center justify-center rounded-[var(--r-sm)] bg-[var(--p-action)] text-sm font-semibold text-[var(--p-action-ink)]">
              K
            </span>
            <span className="text-left">
              <span className="block text-sm font-semibold tracking-[-0.01em] text-[var(--p-ink)]">
                Kairós
              </span>
              <span className="block font-mono text-[10px] uppercase tracking-[0.12em] text-[var(--p-muted)]">
                REP-P
              </span>
            </span>
          </SheetTitle>
        </SheetHeader>

        <nav aria-label="Navegação" className="flex-1 overflow-y-auto px-3 py-4">
          {groups.map((group) => (
            <div key={group.id} className="mb-4">
              <p className="t-label px-3 text-[var(--p-muted)]">{group.title}</p>
              <ul className="mt-1.5 space-y-0.5">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  const active = location.pathname === item.url;
                  const badge = item.badge?.(queueLength);
                  return (
                    <li key={item.url}>
                      <Link
                        to={item.url}
                        onClick={() => onOpenChange(false)}
                        aria-current={active ? 'page' : undefined}
                        className={cn(
                          'flex items-center gap-3 rounded-[var(--r-md)] px-3 py-2.5 text-sm transition-colors duration-[var(--m-in)]',
                          'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]',
                          active
                            ? 'bg-[var(--p-bg)] font-medium text-[var(--p-ink)]'
                            : 'text-[var(--p-ink)]/85 hover:bg-[var(--p-bg)]'
                        )}
                      >
                        <Icon className="size-4 shrink-0 text-[var(--p-accent)]" aria-hidden="true" />
                        <span className="min-w-0 flex-1 truncate">
                          {resolveTitle(item.title, role)}
                        </span>
                        {badge && (
                          <span className="rounded-[var(--r-sm)] border border-[var(--warn)]/40 px-1.5 py-0.5 font-mono text-[10px] text-[var(--warn)]">
                            {badge}
                          </span>
                        )}
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
        </nav>

        <div className="border-t border-[var(--p-line)] p-4">
          <p className="truncate text-sm font-medium text-[var(--p-ink)]">{userName}</p>
          <p className="mt-0.5 font-mono text-[10px] uppercase tracking-[0.08em] text-[var(--p-muted)]">
            {roleLabel}
          </p>
          <div className="mt-3 flex items-center gap-2">
            <ThemeToggle />
            <button
              type="button"
              onClick={onLogout}
              className="inline-flex h-11 flex-1 items-center justify-center gap-2 rounded-full border border-[var(--p-line)] px-3 text-sm text-[var(--p-ink)] transition-colors hover:border-[var(--danger)]/50 hover:text-[var(--danger)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]"
            >
              <LogOut className="size-4" aria-hidden="true" />
              Sair
            </button>
          </div>
        </div>
      </SheetContent>
    </Sheet>
  );
}
