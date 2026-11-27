import { cn } from '@/lib/utils';

interface SkeletonProps {
  className?: string;
}

/**
 * Skeleton com o mesmo shape do conteúdo final. Nunca spinner central.
 */
export function Skeleton({ className }: SkeletonProps) {
  return (
    <div
      className={cn(
        'animate-pulse rounded-[var(--r-sm)] bg-[var(--p-surface)] border border-[var(--p-line)]',
        className
      )}
      aria-hidden="true"
    />
  );
}
