import { useState, useEffect } from 'react';

export type ClockSource = 'dispositivo';

/**
 * Relógio de alta precisão ao vivo (estilo cronômetro atômico).
 * Centraliza o setInterval único, prevenindo re-renderizações desnecessárias.
 *
 * `source` é declarado explicitamente: até existir integração NTP comprovada,
 * a UI deve rotular o relógio como "dispositivo" — nunca "sincronizado NTP.br".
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
  const source: ClockSource = 'dispositivo';

  return { time, formattedTime, source };
}
