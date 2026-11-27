import React from 'react';
import { Copy, ClipboardCheck } from 'lucide-react';
import { cn } from '@/lib/utils';

interface HashCopyProps {
  hash: string;
  label?: string;
  className?: string;
}

/**
 * Mono 11px, truncado no meio, botão 44px, toast "Hash copiado".
 */
export function HashCopy({ hash, label = 'Hash SHA-256', className }: HashCopyProps) {
  const [copied, setCopied] = React.useState(false);
  const hashCurto = `${hash.slice(0, 8)}…${hash.slice(-8)}`;

  React.useEffect(() => {
    if (!copied) return;
    const t = setTimeout(() => setCopied(false), 1600);
    return () => clearTimeout(t);
  }, [copied]);

  const copiar = async () => {
    try {
      await navigator.clipboard.writeText(hash);
      setCopied(true);
    } catch {
      // Falha silenciosa: o hash continua visível para cópia manual.
    }
  };

  return (
    <div className={cn('flex items-center gap-2 whitespace-nowrap', className)}>
      <span className="t-micro text-[var(--p-muted)]">{label}</span>
      <span className="t-mono text-[var(--p-ink)] truncate max-w-[150px]">{hashCurto}</span>
      <button
        type="button"
        onClick={copiar}
        aria-label="Copiar hash"
        title="Copiar hash para a área de transferência"
        className={cn(
          'inline-flex h-11 w-11 items-center justify-center rounded-[var(--r-sm)] border border-[var(--p-line)] bg-[var(--p-card)] text-[var(--p-accent)] transition-colors hover:bg-[var(--p-bg)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]',
          copied && 'bg-[var(--ok)] text-[var(--ok-ink,var(--p-bg))]'
        )}
      >
        {copied ? (
          <ClipboardCheck className="size-4" aria-hidden="true" />
        ) : (
          <Copy className="size-4" aria-hidden="true" />
        )}
      </button>
    </div>
  );
}
