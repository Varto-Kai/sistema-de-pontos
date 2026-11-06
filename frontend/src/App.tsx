import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { AppLayout } from '@/layouts/AppLayout';
import { LoginPage } from '@/features/auth/pages/LoginPage';
import { PunchClockPage } from '@/features/ponto/pages/PunchClockPage';
import { ManagerDashboardPage } from '@/features/ptrp/pages/ManagerDashboardPage';
import { TimesheetPage } from '@/features/espelho/pages/TimesheetPage';
import { AuditCompliancePage } from '@/features/admin/pages/AuditCompliancePage';
import { RequireAuth, RequireRole, RedirectIfAuthenticated } from '@/core/auth/RouteGuards';
import { ROUTE_ROLES } from '@/core/auth/rbac';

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
          <Route
            path="/"
            element={
              <RequireRole roles={ROUTE_ROLES['/']}>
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
