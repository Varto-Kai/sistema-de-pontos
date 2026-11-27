import { X, CheckCircle2 } from 'lucide-react';
import { cn } from '@/lib/utils';

interface ToastProps {
  open: boolean;
  onClose: () => void;
  title: string;
  description?: string;
  variant?: 'default' | 'ok' | 'warn' | 'danger' | 'seal';
}

/**
 * Toast canto inferior direito, 4s, dismissível, role="status".
 */
export function Toast({ open, onClose, title, description, variant = 'default' }: ToastProps) {
  if (!open) return null;

  const Icon = variant === 'ok' ? CheckCircle2 : variant === 'danger' ? X : null;

  return (
    <div
      role="status"
      aria-live="polite"
      className={cn(
        'fixed bottom-5 right-5 z-50 flex w-[min(420px,90vw)] flex-col items-end gap-2',
        'animate-in fade-in slide-in-from-right-2 duration-[var(--m-in)] ease-[var(--m-ease)]'
      )}
    >
      <div className={cn(
        'flex items-start gap-3 rounded-[var(--r-md)] border border-[var(--p-line)] bg-[var(--p-card)] p-4 shadow-[var(--shadow-float)]',
        'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]'
      )}
      >
        {Icon && <Icon className="mt-0.5 size-4 shrink-0 text-[var(--p-accent)]" aria-hidden="true" />}
        <div className="flex-1 min-w-0 space-y-1">
          <h3 className="t-label text-[var(--p-ink)]">{title}</h3>
          {description && (
            <p className="t-micro text-[var(--p-muted)] leading-snug">{description}</p>
          )}
        </div>
        <button
          type="button"
          onClick={onClose}
          className="rounded-[var(--r-sm)] p-1.5 text-[var(--p-muted)] hover:bg-[var(--p-bg)] hover:text-[var(--p-ink)] transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]"
          aria-label="Fechar aviso"
        >
          <X className="size-4" aria-hidden="true" />
        </button>
      </div>
    </div>
  );
}
