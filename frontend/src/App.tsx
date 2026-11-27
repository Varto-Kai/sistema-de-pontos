import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { AppLayout } from '@/layouts/AppLayout';
import { LoginPage } from '@/features/auth/pages/LoginPage';
import { OnboardingPage } from '@/features/auth/pages/OnboardingPage';
import { ForgotPasswordPage } from '@/features/auth/pages/ForgotPasswordPage';
import { ResetPasswordPage } from '@/features/auth/pages/ResetPasswordPage';
import { DashboardPage } from '@/features/dashboard/pages/DashboardPage';
import { PunchClockPage } from '@/features/ponto/pages/PunchClockPage';
import { ManagerDashboardPage } from '@/features/ptrp/pages/ManagerDashboardPage';
import { TimesheetPage } from '@/features/espelho/pages/TimesheetPage';
import { EscalasPage } from '@/features/escalas/pages/EscalasPage';
import { AuditCompliancePage } from '@/features/admin/pages/AuditCompliancePage';
import { UserInviteManagement } from '@/features/admin/pages/UserInviteManagement';
import { TotensFleetPage } from '@/features/admin/pages/TotensFleetPage';
import { ColaboradoresPage } from '@/features/colaboradores/pages/ColaboradoresPage';
import { CentralPendenciasPage } from '@/features/pendencias/pages/CentralPendenciasPage';
import { PainelAssinaturasPage } from '@/features/assinaturas/pages/PainelAssinaturasPage';
import { GestaoFeriasPage } from '@/features/ferias/pages/GestaoFeriasPage';
import { ProntuarioDigitalPage } from '@/features/documentos/pages/ProntuarioDigitalPage';
import { MeusDocumentosPage } from '@/features/documentos/pages/MeusDocumentosPage';
import { AdmissaoDigitalPage } from '@/features/admissoes/pages/AdmissaoDigitalPage';
import { CandidatoAdmissaoPublicPage } from '@/features/admissoes/pages/CandidatoAdmissaoPublicPage';
import { TotemKioskPage } from '@/features/totem/pages/TotemKioskPage';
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
      <Route
        path="/esqueci-senha"
        element={
          <RedirectIfAuthenticated>
            <ForgotPasswordPage />
          </RedirectIfAuthenticated>
        }
      />
      <Route path="/redefinir-senha" element={<ResetPasswordPage />} />
      <Route path="/onboarding" element={<OnboardingPage />} />
      <Route path="/admissao/:token" element={<CandidatoAdmissaoPublicPage />} />
      <Route path="/totem" element={<TotemKioskPage />} />

      <Route element={<RequireAuth />}>
        <Route element={<AppLayout />}>
          <Route
            path="/dashboard"
            element={
              <RequireRole roles={ROUTE_ROLES['/dashboard']}>
                <DashboardPage />
              </RequireRole>
            }
          />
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
            path="/escalas"
            element={
              <RequireRole roles={ROUTE_ROLES['/escalas']}>
                <EscalasPage />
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
          <Route
            path="/colaboradores"
            element={
              <RequireRole roles={ROUTE_ROLES['/colaboradores']}>
                <ColaboradoresPage />
              </RequireRole>
            }
          />
          <Route
            path="/pendencias"
            element={
              <RequireRole roles={ROUTE_ROLES['/pendencias']}>
                <CentralPendenciasPage />
              </RequireRole>
            }
          />
          <Route
            path="/assinaturas"
            element={
              <RequireRole roles={ROUTE_ROLES['/assinaturas']}>
                <PainelAssinaturasPage />
              </RequireRole>
            }
          />
          <Route
            path="/ferias"
            element={
              <RequireRole roles={ROUTE_ROLES['/ferias']}>
                <GestaoFeriasPage />
              </RequireRole>
            }
          />
          <Route
            path="/gestao/documentos"
            element={
              <RequireRole roles={ROUTE_ROLES['/gestao/documentos']}>
                <ProntuarioDigitalPage />
              </RequireRole>
            }
          />
          <Route
            path="/meus-documentos"
            element={
              <RequireRole roles={ROUTE_ROLES['/meus-documentos']}>
                <MeusDocumentosPage />
              </RequireRole>
            }
          />
          <Route
            path="/admissoes"
            element={
              <RequireRole roles={ROUTE_ROLES['/admissoes']}>
                <AdmissaoDigitalPage />
              </RequireRole>
            }
          />
          <Route
            path="/admin/convites"
            element={
              <RequireRole roles={ROUTE_ROLES['/admin/convites']}>
                <UserInviteManagement />
              </RequireRole>
            }
          />
          <Route
            path="/admin/totens"
            element={
              <RequireRole roles={['admin', 'gestor']}>
                <TotensFleetPage />
              </RequireRole>
            }
          />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};
