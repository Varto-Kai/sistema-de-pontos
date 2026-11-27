import { cn } from '@/lib/utils';

interface EmptyStateProps {
  title: string;
  description?: string;
  action?: React.ReactNode;
  className?: string;
}

/**
 * Estado vazio: nunca um card vazio. Sempre ícone (texto), frase e 1 ação.
 */
export function EmptyState({ title, description, action, className }: EmptyStateProps) {
  return (
    <div
      className={cn(
        'flex flex-col items-center justify-center py-12 text-center space-y-3',
        className
      )}
    >
      <div className="flex h-12 w-12 items-center justify-center rounded-full bg-[var(--p-surface)] border border-[var(--p-line)] text-[var(--p-muted)] text-xl" aria-hidden="true">
        ─
      </div>
      <h3 className="t-h3 text-[var(--p-ink)]">{title}</h3>
      {description && <p className="t-small text-[var(--p-muted)] max-w-[420px]">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}
