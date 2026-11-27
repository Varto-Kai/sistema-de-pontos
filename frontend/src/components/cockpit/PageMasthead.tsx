import { Link, useLocation } from 'react-router-dom';

interface PageMastheadProps {
  eyebrow: string;
  title: string;
  lead?: string;
  factLabel?: string;
  factValue: React.ReactNode;
  action: React.ReactNode;
  visual: React.ReactNode;
}

/**
 * Padrão único de masthead (hero da página): ocupa a primeira tela sozinha.
 * Texto/controles à esquerda (span 5), visual vivo da página à direita (span 6).
 * Nunca ilustração genérica — o visual é a própria UI da página.
 */
export function PageMasthead({
  eyebrow,
  title,
  lead,
  factLabel,
  factValue,
  action,
  visual,
}: PageMastheadProps) {
  const location = useLocation();

  return (
    <div className="mb-8">
      <nav aria-label="Breadcrumbs" className="flex items-center gap-1 mb-6">
        <Link
          to="/"
          className="t-mono text-[var(--p-muted)] hover:text-[var(--p-accent)] transition-colors"
        >
          Início
        </Link>
        <span className="t-micro text-[var(--p-muted)]">/</span>
        <span className="t-mono text-[var(--p-ink)]">{location.pathname}</span>
      </nav>

      <div className="grid gap-6 md:gap-8 lg:gap-10 items-start">
        <div className="md:col-span-5 lg:col-span-5 space-y-4">
          <p className="t-label text-[var(--p-muted)]">{eyebrow}</p>
          <h1 className="t-display-l font-semibold tracking-[-0.02em] text-[var(--p-ink)]">
            {title}
          </h1>
          {lead && <p className="t-small text-[var(--p-muted)] leading-relaxed">{lead}</p>}
          {factLabel && factValue && (
            <div className="flex items-end gap-3">
              <span className="t-stat font-mono text-[var(--p-accent)] tabular-nums">
                {factValue}
              </span>
              {factLabel && (
                <span className="t-micro text-[var(--p-muted)] whitespace-nowrap">{factLabel}</span>
              )}
            </div>
          )}
          <div className="flex items-center gap-3">{action}</div>
        </div>

        <div className="md:col-span-7 lg:col-span-7">
          <div className="rounded-[var(--r-xl)] border border-[var(--p-line)] bg-[var(--p-card)] p-1 lg:p-6 shadow-[var(--shadow-float)]">
            {visual}
          </div>
        </div>
      </div>
    </div>
  );
}
