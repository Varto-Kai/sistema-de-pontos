import React, { useEffect, useState } from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuthStore, type UserRole } from './auth-store';
import { homeFor } from './rbac';

/**
 * Exige sessão autenticada. Na montagem, valida o token contra `/api/auth/me`
 * (token expirado/revogado => logout e retorno à tela de login).
 */
export const RequireAuth: React.FC = () => {
  const { token, user, setSession, logout } = useAuthStore();
  const location = useLocation();
  const [validated, setValidated] = useState(false);

  useEffect(() => {
    if (!token) return;
    let cancelled = false;
    fetch('/api/auth/me', { headers: { Authorization: `Bearer ${token}` } })
      .then(async (res) => {
        if (cancelled) return;
        if (res.status === 401 || res.status === 403) {
          await logout();
          return;
        }
        if (res.ok) {
          const me = await res.json();
          setSession(token, me);
        }
        setValidated(true);
      })
      .catch(() => {
        // Sem rede: mantém a sessão local (contingência offline REP-P)
        if (!cancelled) setValidated(true);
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

