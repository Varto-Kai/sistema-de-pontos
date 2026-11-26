import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { ChevronDown, ShieldCheck, ShieldAlert, ShieldX } from 'lucide-react';
import type { UserRole } from '@/core/auth/auth-store';
import type { IntegrityState } from '@/core/hooks/useIntegrityStatus';
import { resolveTitle, type NavGroupConfig } from './navigation';
import { ClockColon } from '@/components/cockpit/ClockColon';
import { cn } from '@/lib/utils';

interface MegaMenuProps {
  groups: NavGroupConfig[];
  role: UserRole | undefined;
  queueLength: number;
  integrity: IntegrityState;
  clock: string;
  roleLabel: string;
}

/**
 * Mega menu do TopBar: colunas de rotas (RBAC) + card vivo de integridade.
 * Abre por clique ou Enter, fecha com Esc / clique fora / navegação.
 * Nenhum dado fictício: o card mostra o retorno real de /api/fiscal/verificar-integridade.
 */
export function MegaMenu({ groups, role, queueLength, integrity, clock, roleLabel }: MegaMenuProps) {
  const location = useLocation();
  const [openId, setOpenId] = useState<string | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);
  const triggerRefs = useRef<Record<string, HTMLButtonElement | null>>({});

  const close = useCallback((restoreFocus = false) => {
    setOpenId((current) => {
      if (current && restoreFocus) triggerRefs.current[current]?.focus();
      return null;
    });
  }, []);

  // Fecha ao navegar
  useEffect(() => {
    setOpenId(null);
  }, [location.pathname]);

  // Clique fora fecha
  useEffect(() => {
    if (!openId) return;
    const onPointerDown = (event: MouseEvent) => {
      if (!containerRef.current?.contains(event.target as Node)) setOpenId(null);
    };
    document.addEventListener('mousedown', onPointerDown);
    return () => document.removeEventListener('mousedown', onPointerDown);
  }, [openId]);

  // Foco no primeiro link ao abrir
  useEffect(() => {
    if (!openId) return;
    const first = panelRef.current?.querySelector<HTMLElement>('a[href], button:not([disabled])');
    first?.focus();
  }, [openId]);

  const openGroup = groups.find((group) => group.id === openId);

  return (
    <div
      ref={containerRef}
      className="relative flex h-16 items-center"
      onKeyDown={(event) => {
        if (event.key === 'Escape' && openId) {
          event.stopPropagation();
          close(true);
        }
      }}
    >
      <nav aria-label="Navegação principal" className="flex items-center gap-0.5">
        {groups.map((group) => {
          const expanded = openId === group.id;
          const active = group.items.some((item) => item.url === location.pathname);
          return (
            <button
              key={group.id}
              ref={(node) => {
                triggerRefs.current[group.id] = node;
              }}
              type="button"
              aria-expanded={expanded}
              aria-controls={`mega-panel-${group.id}`}
              aria-haspopup="true"
              onClick={() => setOpenId(expanded ? null : group.id)}
              className={cn(
                'inline-flex h-9 items-center gap-1.5 rounded-full px-3 text-sm font-medium transition-colors duration-[var(--m-in)]',
                'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)] focus-visible:ring-offset-2',
                expanded || active
                  ? 'bg-[var(--p-surface)] text-[var(--p-ink)]'
                  : 'text-[var(--p-muted)] hover:text-[var(--p-ink)]'
              )}
            >
              {group.title}
              <ChevronDown
                className={cn('size-3.5 transition-transform duration-[var(--m-in)]', expanded && 'rotate-180')}
                aria-hidden="true"
              />
            </button>
          );
        })}
      </nav>

      {openGroup && (
        <div
          ref={panelRef}
          id={`mega-panel-${openGroup.id}`}
          role="group"
          aria-label={openGroup.title}
          className={cn(
            'mega-panel absolute left-0 top-full z-50 rounded-[var(--r-xl)] border border-[var(--p-line)] bg-[var(--p-card)] p-6 shadow-[var(--shadow-float)]',
            openGroup.items.length <= 2
              ? 'w-[min(600px,calc(100vw-2rem))]'
              : 'w-[min(860px,calc(100vw-2rem))]'
          )}
        >
          <div className="grid grid-cols-12 gap-6">
            <div className="col-span-8">
              <p className="t-label text-[var(--p-muted)]">{openGroup.title}</p>
              <ul className="mt-3 grid grid-cols-2 gap-x-6 gap-y-0.5">
                {openGroup.items.map((item) => {
                  const Icon = item.icon;
                  const badge = item.badge?.(queueLength);
                  return (
                    <li key={item.url}>
                      <Link
                        to={item.url}
                        aria-current={location.pathname === item.url ? 'page' : undefined}
                        className={cn(
                          'group flex items-start gap-3 rounded-[var(--r-md)] px-3 py-2.5 transition-colors duration-[var(--m-in)]',
                          'hover:bg-[var(--p-bg)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]',
                          location.pathname === item.url && 'bg-[var(--p-bg)]'
                        )}
                      >
                        <Icon
                          className="mt-0.5 size-4 shrink-0 text-[var(--p-accent)]"
                          aria-hidden="true"
                        />
                        <span className="min-w-0">
                          <span className="block text-sm font-medium leading-tight text-[var(--p-ink)]">
                            {resolveTitle(item.title, role)}
                          </span>
                          <span className="mt-0.5 block font-mono text-[10px] uppercase tracking-[0.08em] text-[var(--p-muted)]">
                            {item.url}
                          </span>
                        </span>
                        {badge && (
                          <span className="ml-auto rounded-[var(--r-sm)] border border-[var(--warn)]/40 px-1.5 py-0.5 font-mono text-[10px] text-[var(--warn)]">
                            {badge}
                          </span>
                        )}
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </div>

            <aside className="col-span-4 border-l border-[var(--p-line)] pl-6">
              <p className="t-label text-[var(--p-muted)]">Sessão</p>
              <p className="mt-2 text-sm font-medium text-[var(--p-ink)]">{roleLabel}</p>

              <div className="mt-4 flex items-center justify-between">
                <span className="t-micro text-[var(--p-muted)]">RELÓGIO</span>
                <ClockColon time={clock} size="sm" />
              </div>
              <div className="mt-2 flex items-center justify-between">
                <span className="t-micro text-[var(--p-muted)]">FILA OFFLINE</span>
                <span className="t-mono text-xs text-[var(--p-ink)]">
                  {queueLength > 0 ? `${queueLength} pendente(s)` : 'vazia'}
                </span>
              </div>

              <div className="mt-4 rounded-[var(--r-md)] border border-[var(--p-line)] p-3">
                <IntegrityBadge integrity={integrity} />
              </div>
            </aside>
          </div>
        </div>
      )}
    </div>
  );
}

function IntegrityBadge({ integrity }: { integrity: IntegrityState }) {
  const { status, totalMarcacoes, inconsistencias, checkedAt } = integrity;

  if (status === 'INDISPONIVEL') {
    return (
      <div className="flex items-start gap-2">
        <ShieldX className="mt-0.5 size-4 shrink-0 text-[var(--p-muted)]" aria-hidden="true" />
        <div>
          <p className="text-xs font-medium text-[var(--p-ink)]">Cadeia não instrumentada</p>
          <p className="mt-0.5 text-[11px] leading-snug text-[var(--p-muted)]">
            Sem leitura disponível para este perfil.
          </p>
        </div>
      </div>
    );
  }

  const integro = status === 'INTEGRO';
  const Icon = integro ? ShieldCheck : ShieldAlert;

  return (
    <div className="flex items-start gap-2">
      <Icon
        className={cn('mt-0.5 size-4 shrink-0', integro ? 'text-[var(--ok)]' : 'text-[var(--danger)]')}
        aria-hidden="true"
      />
      <div className="min-w-0">
        <p className="text-xs font-medium text-[var(--p-ink)]">
          {integro ? 'Cadeia íntegra' : 'Cadeia divergente'}
        </p>
        <p className="mt-0.5 t-mono text-[11px] text-[var(--p-muted)]">
          {totalMarcacoes} registro(s)
          {!integro && ` · ${inconsistencias} inconsistência(s)`}
        </p>
        {checkedAt && (
          <p className="mt-1 t-micro text-[var(--p-muted)]">
            {checkedAt.toLocaleTimeString('pt-BR', { hour12: false })}
          </p>
        )}
      </div>
    </div>
  );
}
