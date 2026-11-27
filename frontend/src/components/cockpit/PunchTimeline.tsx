interface PunchEvent {
  hora: string;
  tipo: string;
  nsr: number | string;
  origem: string;
  intervalo?: boolean;
}

/**
 * Linha vertical com batidas e intervalos. Vãos rotulados como intervalo.
 */
export function PunchTimeline({ events }: { events: PunchEvent[] }) {
  if (events.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-10 text-center text-[var(--p-muted)] text-xs">
        Sem batidas registradas neste período.
      </div>
    );
  }

  return (
    <div className="relative flex gap-6">
      <div className="hidden w-0.5 bg-[var(--p-line)] lg:block absolute left-1/2 top-4 bottom-4 -translate-x-1/2" />
      {events.map((event, index) => {
        const isLast = index === events.length - 1;
        return (
          <div
            key={`${event.hora}-${index}`}
            className="relative flex items-start gap-3"
          >
            <div className="relative z-10 flex h-8 w-8 items-center justify-center rounded-full bg-[var(--p-card)] border border-[var(--p-accent)] text-[var(--p-accent)] text-xs font-semibold shadow-[var(--shadow-float)]">
              {event.hora.slice(0, 2)}
            </div>
            <div className="flex flex-col min-w-0">
              <span className="t-micro font-semibold text-[var(--p-ink)] uppercase">
                {event.tipo}
              </span>
              <span className="t-mono text-[11px] text-[var(--p-muted)]">
                NSR #{event.nsr} · {event.origem}
              </span>
              {event.intervalo && (
                <span className="t-micro text-[var(--p-muted)] mt-0.5">Intervalo</span>
              )}
            </div>
            {!isLast && (
              <div className="absolute left-1/2 top-8 bottom-[calc(100%+8px)] w-0.5 bg-[var(--p-line)] -translate-x-1/2" />
            )}
          </div>
        );
      })}
    </div>
  );
}
