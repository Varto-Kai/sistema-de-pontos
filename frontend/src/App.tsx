import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { AppLayout } from '@/layouts/AppLayout';
import { LoginPage } from '@/features/auth/pages/LoginPage';
import { PunchClockPage } from '@/features/ponto/pages/PunchClockPage';
import { ColaboradorDashboardPage } from '@/features/dashboard/ColaboradorDashboardPage';
import { ManagerDashboardPage } from '@/features/ptrp/pages/ManagerDashboardPage';
import { TimesheetPage } from '@/features/espelho/pages/TimesheetPage';
import { AuditCompliancePage } from '@/features/admin/pages/AuditCompliancePage';
import { RequireAuth, RequireRole, RedirectIfAuthenticated } from '@/core/auth/RouteGuards';
import { ROUTE_ROLES, homeFor } from '@/core/auth/rbac';
import { useAuthStore } from '@/core/auth/auth-store';

const RootRedirect: React.FC = () => {
  const user = useAuthStore((s) => s.user);
  return <Navigate to={homeFor(user?.role)} replace />;
};

export const App: React.FC = () => {
  return (
    <Routes>
      <Route
        path="/login"
        element={
          <RedirectIfAuthenticated>
            <LoginPage />
          </RedirectIfAuthenticated>
        }
      />

      <Route element={<RequireAuth />}>
        <Route element={<AppLayout />}>
          <Route path="/" element={<RootRedirect />} />
          <Route
            path="/dashboard"
            element={
              <RequireRole roles={ROUTE_ROLES['/dashboard']}>
                <ColaboradorDashboardPage />
              </RequireRole>
            }
          />
          <Route
            path="/ponto"
            element={
              <RequireRole roles={ROUTE_ROLES['/ponto']}>
                <PunchClockPage />
              </RequireRole>
            }
          />
          <Route
            path="/espelho"
            element={
              <RequireRole roles={ROUTE_ROLES['/espelho']}>
                <TimesheetPage />
              </RequireRole>
            }
          />
          <Route
            path="/ptrp"
            element={
              <RequireRole roles={ROUTE_ROLES['/ptrp']}>
                <ManagerDashboardPage />
              </RequireRole>
            }
          />
          <Route
            path="/admin"
            element={
              <RequireRole roles={ROUTE_ROLES['/admin']}>
                <AuditCompliancePage />
              </RequireRole>
            }
          />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};
