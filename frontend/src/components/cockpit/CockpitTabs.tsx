import { useState, useCallback } from 'react';
import { cn } from '@/lib/utils';

interface CockpitTabsProps {
  tabs: Array<{ id: string; label: string; hint?: string }>;
  value: string;
  onValueChange: (value: string) => void;
  className?: string;
}

/**
 * 4 abas, indicador viaja 240ms (--m-ease-io), teclado ←/→/Home/End.
 */
export function CockpitTabs({
  tabs,
  value,
  onValueChange,
  className,
}: CockpitTabsProps) {
  const [activeIndex, setActiveIndex] = useState(tabs.findIndex((t) => t.id === value));

  const handleKeyDown = useCallback(
    (event: React.KeyboardEvent) => {
      const idx = activeIndex;
      let next = idx;
      if (event.key === 'ArrowRight') next = (idx + 1) % tabs.length;
      else if (event.key === 'ArrowLeft') next = (idx - 1 + tabs.length) % tabs.length;
      else if (event.key === 'Home') next = 0;
      else if (event.key === 'End') next = tabs.length - 1;
      else return;
      event.preventDefault();
      setActiveIndex(next);
      onValueChange(tabs[next].id);
    },
    [activeIndex, tabs, onValueChange]
  );

  return (
    <div className={cn('space-y-2', className)}>
      <div
        role="tablist"
        aria-label="Abas da página"
        className="flex gap-1 border-b border-[var(--p-line)]"
        onKeyDown={handleKeyDown}
      >
        {tabs.map((tab) => {
          const active = tab.id === value;
          return (
            <button
              key={tab.id}
              role="tab"
              aria-selected={active}
              aria-controls={`tabpanel-${tab.id}`}
              id={`tab-${tab.id}`}
              onClick={() => onValueChange(tab.id)}
              className={cn(
                'flex items-center gap-1.5 px-4 py-3.5 text-sm font-medium transition-colors duration-[var(--m-in)] border-b-2',
                'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]',
                active
                  ? 'border-[var(--p-accent)] text-[var(--p-accent)]'
                  : 'border-transparent text-[var(--p-muted)] hover:text-[var(--p-ink)]'
              )}
            >
              {tab.label}
              {tab.hint && (
                <span className="t-micro text-[var(--p-muted)]">{tab.hint}</span>
              )}
            </button>
          );
        })}
      </div>
      <div
        className="relative h-[2px] w-full bg-[var(--p-line)] overflow-hidden"
        style={{ transform: `translateX(${(activeIndex / tabs.length) * 100}%)` }}
      >
        <div
          className="absolute left-0 top-0 h-full bg-[var(--p-accent)] transition-transform duration-[var(--m-slide)] ease-[var(--m-ease-io)]"
          style={{
            width: `${100 / tabs.length}%`,
            transform: `translateX(${(activeIndex / tabs.length) * 100}%)`,
          }}
        />
      </div>
    </div>
  );
}
