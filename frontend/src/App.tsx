import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { AppLayout } from '@/layouts/AppLayout';
import { PunchClockPage } from '@/features/ponto/pages/PunchClockPage';
import { ManagerDashboardPage } from '@/features/ptrp/pages/ManagerDashboardPage';
import { TimesheetPage } from '@/features/espelho/pages/TimesheetPage';
import { AuditCompliancePage } from '@/features/admin/pages/AuditCompliancePage';

export const App: React.FC = () => {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route path="/" element={<PunchClockPage />} />
        <Route path="/ptrp" element={<ManagerDashboardPage />} />
        <Route path="/espelho" element={<TimesheetPage />} />
        <Route path="/admin" element={<AuditCompliancePage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
};