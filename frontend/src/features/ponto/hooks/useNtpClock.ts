import { useState, useEffect, useCallback, useRef } from 'react';

const TIMEZONE = 'America/Sao_Paulo';

const timeFormatter = new Intl.DateTimeFormat('pt-BR', {
  timeZone: TIMEZONE,
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
  hour12: false,
});

const dateFormatter = new Intl.DateTimeFormat('pt-BR', {
  timeZone: TIMEZONE,
  weekday: 'long',
  day: '2-digit',
  month: 'long',
  year: 'numeric',
});

function capitalizeFirstLetter(str: string): string {
  if (!str) return str;
  return str.charAt(0).toUpperCase() + str.slice(1);
}

export function useNtpClock() {
  const [offsetMs, setOffsetMs] = useState<number>(0);
  const [isSynced, setIsSynced] = useState<boolean>(false);
  const [currentDate, setCurrentDate] = useState<Date>(() => new Date());
  const offsetRef = useRef<number>(0);

  const syncNtp = useCallback(async () => {
    if (typeof navigator !== 'undefined' && !navigator.onLine) {
      setIsSynced(false);
      return;
    }

    try {
      const t0 = Date.now();
      const res = await fetch('/api/health', {
        method: 'GET',
        cache: 'no-store',
      }).catch(() => null);

      if (!res) {
        setIsSynced(false);
        return;
      }

      const t1 = Date.now();
      const dateHeader = res.headers.get('Date');

      if (dateHeader) {
        const serverTime = Date.parse(dateHeader);
        if (!isNaN(serverTime)) {
          const rtt = t1 - t0;
          // SNTP Latency Compensation: theta = (t_server + RTT/2) - t1
          const theta = Math.round(serverTime + rtt / 2 - t1);
          offsetRef.current = theta;
          setOffsetMs(theta);
          setIsSynced(true);
        }
      } else {
        // Fallback: servidor online sem cabeçalho Date explícito
        setIsSynced(true);
      }
    } catch {
      setIsSynced(false);
    }
  }, []);

  useEffect(() => {
    syncNtp();
    // Resincroniza a cada 5 minutos
    const syncInterval = setInterval(syncNtp, 5 * 60 * 1000);
    return () => clearInterval(syncInterval);
  }, [syncNtp]);

  useEffect(() => {
    const handleOnline = () => {
      syncNtp();
    };
    window.addEventListener('online', handleOnline);
    return () => window.removeEventListener('online', handleOnline);
  }, [syncNtp]);

  // Tick a cada 1 segundo
  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentDate(new Date(Date.now() + offsetRef.current));
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  const timeString = timeFormatter.format(currentDate);
  const rawDateString = dateFormatter.format(currentDate);
  const dateString = capitalizeFirstLetter(rawDateString);
  const isSkewed = Math.abs(offsetMs) > 5 * 60 * 1000; // Desvio > 5 minutos

  return {
    currentDate,
    timeString,
    dateString,
    offsetMs,
    isSynced,
    isSkewed,
    syncNtp,
  };
}
