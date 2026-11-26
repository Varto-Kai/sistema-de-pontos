import { useCallback, useEffect, useRef, useState } from 'react';
import { useAuthStore } from '@/core/auth/auth-store';

export type IntegrityStatus = 'INTEGRO' | 'DIVERGENTE' | 'INDISPONIVEL';

interface IntegrityResponse {
  status?: string;
  total_marcacoes?: number;
  primeiro_nsr_afetado?: number | null;
  inconsistencias?: string[];
}

export interface IntegrityState {
  status: IntegrityStatus;
  totalMarcacoes: number;
  inconsistencias: number;
  checkedAt: Date | null;
  loading: boolean;
  refresh: () => void;
}

/**
 * Consulta real da cadeia fiscal (`/api/fiscal/verificar-integridade`).
 * Apenas admin/gestor têm permissão — para colaborador o hook fica inerte
 * e o estado é INDISPONIVEL (a UI não inventa integridade).
 */
export function useIntegrityStatus(): IntegrityState {
  const token = useAuthStore((s) => s.token);
  const role = useAuthStore((s) => s.user?.role);
  const allowed = role === 'admin' || role === 'gestor';

  const [status, setStatus] = useState<IntegrityStatus>('INDISPONIVEL');
  const [totalMarcacoes, setTotalMarcacoes] = useState(0);
  const [inconsistencias, setInconsistencias] = useState(0);
  const [checkedAt, setCheckedAt] = useState<Date | null>(null);
  const [loading, setLoading] = useState(false);
  const mounted = useRef(true);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const refresh = useCallback(() => {
    if (!allowed || !token) {
      setStatus('INDISPONIVEL');
      return;
    }
    setLoading(true);
    fetch('/api/fiscal/verificar-integridade', {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then(async (res) => {
        if (!mounted.current) return;
        if (!res.ok) {
          setStatus('INDISPONIVEL');
          return;
        }
        const data = (await res.json()) as IntegrityResponse;
        const raw = (data.status || '').toUpperCase();
        setStatus(raw === 'INTEGRO' ? 'INTEGRO' : 'DIVERGENTE');
        setTotalMarcacoes(data.total_marcacoes ?? 0);
        setInconsistencias(data.inconsistencias?.length ?? 0);
        setCheckedAt(new Date());
      })
      .catch(() => {
        if (mounted.current) setStatus('INDISPONIVEL');
      })
      .finally(() => {
        if (mounted.current) setLoading(false);
      });
  }, [allowed, token]);

  useEffect(() => {
    refresh();
    if (!allowed) return;
    const timer = setInterval(refresh, 60_000);
    return () => clearInterval(timer);
  }, [refresh, allowed]);

  return { status, totalMarcacoes, inconsistencias, checkedAt, loading, refresh };
}
