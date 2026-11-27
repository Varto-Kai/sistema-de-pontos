import React, { useEffect, useState } from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { apiClient, ApiError } from '@/core/api/client';
import { useAuthStore, type AuthUser, type UserRole } from './auth-store';
import { homeFor } from './rbac';

/**
 * Exige sessão autenticada. Na montagem, valida o token contra `/api/auth/me`
 * (com renovação automática em 401; se revogado/expirado, limpa sessão local).
 */
export const RequireAuth: React.FC = () => {
  const { token, user, setSession, clearLocalSession } = useAuthStore();
  const location = useLocation();
  const [validated, setValidated] = useState(false);

  useEffect(() => {
    if (!token || validated) return;
    let cancelled = false;
    apiClient<AuthUser>('/api/auth/me')
      .then((me) => {
        if (cancelled) return;
        const activeToken = useAuthStore.getState().token || token;
        setSession(activeToken, me);
        setValidated(true);
      })
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof ApiError && (err.status === 401 || err.status === 403)) {
          clearLocalSession();
          return;
        }
        // Sem rede: mantém a sessão local (contingência offline REP-P)
        setValidated(true);
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  if (!token || !user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  if (!validated) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950 bg-mesh-kairos">
        <span className="font-mono text-xs tracking-widest uppercase text-slate-400 animate-pulse">
          Validando sessão…
        </span>
      </div>
    );
  }

  return <Outlet />;
};

/** Restringe a rota aos perfis informados; demais perfis voltam à sua tela inicial. */
export const RequireRole: React.FC<{ roles: UserRole[]; children: React.ReactNode }> = ({
  roles,
  children,
}) => {
  const user = useAuthStore((s) => s.user);
  if (!user || !roles.includes(user.role)) {
    return <Navigate to={homeFor(user?.role)} replace />;
  }
  return <>{children}</>;
};

/** Impede que um usuário já autenticado volte à tela de login. */
export const RedirectIfAuthenticated: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { token, user } = useAuthStore();
  if (token && user) {
    return <Navigate to={homeFor(user.role)} replace />;
  }
  return <>{children}</>;
};

