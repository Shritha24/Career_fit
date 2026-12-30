import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { ProtectedRoute } from './components/common/ProtectedRoute';
import { DashboardLayout } from './components/layout/DashboardLayout';
import { ErrorBoundary } from './components/common/ErrorBoundary';

// Public Pages
import { LandingPage } from './pages/public/LandingPage';
import { AdminLogin } from './pages/public/AdminLogin';
import { TPOLogin } from './pages/public/TPOLogin';
import { StudentLogin } from './pages/public/StudentLogin';
import { ChangePasswordPage } from './pages/public/ChangePasswordPage';


// Admin Pages
import { AdminDashboard } from './pages/admin/AdminDashboard';
import { CollegesPage } from './pages/admin/CollegesPage';
import { CollegeWorkspacePage } from './pages/admin/CollegeWorkspacePage';
import { BatchWorkspacePage } from './pages/admin/BatchWorkspacePage';
import { StudentsPage } from './pages/admin/StudentsPage';
import { AssessmentsPage } from './pages/admin/AssessmentsPage';
import { PsychometricPage } from './pages/admin/PsychometricPage';
import { ReportsReviewPage } from './pages/admin/ReportsReviewPage';
import { AISettingsPage } from './pages/admin/AISettingsPage';
import { TemplatesPage } from './pages/admin/TemplatesPage';
import { AuditLogsPage } from './pages/admin/AuditLogsPage';
import { ProfilePage } from './pages/admin/profile/ProfilePage';

// TPO Pages
import { TPODashboard } from './pages/tpo/TPODashboard';
import { TPOStudentsPage } from './pages/tpo/TPOStudentsPage';
import { TPOReportsPage } from './pages/tpo/TPOReportsPage';
import { TPOSkillGapsPage } from './pages/tpo/TPOSkillGapsPage';

// Student Pages
import { StudentDashboard } from './pages/student/StudentDashboard';
import { StudentAssessmentsPage } from './pages/student/StudentAssessmentsPage';
import { StudentPsychometricPage } from './pages/student/StudentPsychometricPage';
import { StudentCareerIntelligencePage } from './pages/student/StudentCareerIntelligencePage';
import { StudentResumeAnalysisPage } from './pages/student/StudentResumeAnalysisPage';
import { StudentReportsPage } from './pages/student/StudentReportsPage';

export function App() {
  return (
    <ErrorBoundary fallbackTitle="Application Error" fallbackMessage="An error occurred in the platform. Click retry to recover.">
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            {/* Public Routes */}
            <Route path="/" element={<LandingPage />} />
            <Route path="/admin/login" element={<AdminLogin />} />
            <Route path="/tpo/login" element={<TPOLogin />} />
            <Route path="/student/login" element={<StudentLogin />} />

            {/* Password Change Route (for authenticated users) */}
            <Route element={<ProtectedRoute />}>
              <Route path="/change-password" element={<ChangePasswordPage />} />
            </Route>

            {/* Admin Protected Routes */}
            <Route element={<ProtectedRoute allowedRoles={['admin']} />}>
              <Route path="/admin/dashboard" element={<DashboardLayout><AdminDashboard /></DashboardLayout>} />
              <Route path="/admin/colleges" element={<DashboardLayout><CollegesPage /></DashboardLayout>} />
              <Route path="/admin/colleges/:collegeId" element={<DashboardLayout><ErrorBoundary fallbackTitle="College Workspace Error" fallbackMessage="The College Workspace encountered an unexpected error."><CollegeWorkspacePage /></ErrorBoundary></DashboardLayout>} />
              <Route path="/admin/colleges/:collegeId/workspace" element={<DashboardLayout><ErrorBoundary fallbackTitle="College Workspace Error" fallbackMessage="The College Workspace encountered an unexpected error."><CollegeWorkspacePage /></ErrorBoundary></DashboardLayout>} />
              <Route path="/admin/colleges/:collegeId/batches/:batchId" element={<DashboardLayout><ErrorBoundary fallbackTitle="Batch Workspace Error" fallbackMessage="The Student Master or Batch Workspace encountered a rendering error."><BatchWorkspacePage /></ErrorBoundary></DashboardLayout>} />
              <Route path="/admin/batches/:batchId" element={<DashboardLayout><ErrorBoundary fallbackTitle="Batch Workspace Error" fallbackMessage="The Student Master or Batch Workspace encountered a rendering error."><BatchWorkspacePage /></ErrorBoundary></DashboardLayout>} />
              <Route path="/admin/students" element={<DashboardLayout><StudentsPage /></DashboardLayout>} />
              <Route path="/admin/assessments" element={<Navigate to="/admin/dashboard" replace />} />
              <Route path="/admin/psychometric" element={<DashboardLayout><PsychometricPage /></DashboardLayout>} />
              <Route path="/admin/reports" element={<DashboardLayout><ReportsReviewPage /></DashboardLayout>} />
              <Route path="/admin/ai-settings" element={<DashboardLayout><AISettingsPage /></DashboardLayout>} />
              <Route path="/admin/templates" element={<DashboardLayout><TemplatesPage /></DashboardLayout>} />
              <Route path="/admin/audit-logs" element={<DashboardLayout><AuditLogsPage /></DashboardLayout>} />
              <Route path="/admin/profile" element={<DashboardLayout><ProfilePage /></DashboardLayout>} />
            </Route>

            {/* TPO Protected Routes */}
            <Route element={<ProtectedRoute allowedRoles={['tpo', 'admin']} />}>
              <Route path="/tpo/dashboard" element={<DashboardLayout><TPODashboard /></DashboardLayout>} />
              <Route path="/tpo/students" element={<DashboardLayout><TPOStudentsPage /></DashboardLayout>} />
              <Route path="/tpo/reports" element={<DashboardLayout><TPOReportsPage /></DashboardLayout>} />
              <Route path="/tpo/skill-gaps" element={<DashboardLayout><TPOSkillGapsPage /></DashboardLayout>} />
            </Route>

            {/* Student Protected Routes (Strictly Read-Only Intelligence Views) */}
            <Route element={<ProtectedRoute allowedRoles={['student', 'admin']} />}>
              <Route path="/student/dashboard" element={<DashboardLayout><StudentDashboard /></DashboardLayout>} />
              <Route path="/student/assessments" element={<Navigate to="/student/dashboard" replace />} />
              <Route path="/student/psychometric" element={<Navigate to="/student/career-analysis" replace />} />
              <Route path="/student/career-analysis" element={<DashboardLayout><StudentCareerIntelligencePage /></DashboardLayout>} />
              <Route path="/student/resume-analysis" element={<DashboardLayout><StudentResumeAnalysisPage /></DashboardLayout>} />
              <Route path="/student/reports" element={<DashboardLayout><StudentReportsPage /></DashboardLayout>} />
            </Route>

            {/* Catch-all fallback */}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ErrorBoundary>
  );
}

export default App;
