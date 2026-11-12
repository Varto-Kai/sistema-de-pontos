import { useState, useEffect } from 'react';

/**
 * Hook reutilizável para relógio de alta precisão ao vivo (estilo cronômetro atômico).
 * Centraliza o setInterval único, prevenindo re-renderizações desnecessárias e duplicações.
 */
export function useLiveClock() {
  const [time, setTime] = useState<Date>(() => new Date());

  useEffect(() => {
    const timer = setInterval(() => {
      setTime(new Date());
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  const formattedTime = time.toLocaleTimeString('pt-BR', { hour12: false });

  return { time, formattedTime };
}
