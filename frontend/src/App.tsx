import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MotionConfig } from 'framer-motion';
import { AuthProvider } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';
import { ToastProvider } from './components/ToastContext';
import { PublicLayout } from './components/PublicLayout';
import { AppShell } from './components/AppShell';
import { ProtectedRoute } from './components/ProtectedRoute';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

import { HomePage } from './pages/public/HomePage';
import {
  AboutPage,
  AIAgentsPublicPage,
  ContactPage,
  FeaturesPage,
  PlatformPage,
  SecurityPage,
  ServicesPage,
} from './pages/public/PublicInfoPages';
import { ForgotPasswordPage, LoginPage, RegisterPage } from './pages/public/AuthPages';

import {
  CustomerCaseDetailPage,
  CustomerCasesPage,
  CustomerDashboardPage,
  CustomerDocumentsPage,
  CustomerNotificationsPage,
  CustomerPaymentsPage,
  CustomerProfilePage,
  CustomerSettingsPage,
  CustomerSupportPage,
  CustomerUploadPage,
} from './pages/customer/CustomerPortalPages';

import { SupportCustomersPage, SupportDashboardPage, SupportQueriesPage } from './pages/support/SupportPages';

import {
  AccountantCaseWorkspacePage,
  AccountantDashboardPage,
  FinancialAnalysisPage,
  WorkpapersPage,
} from './pages/accountant/AccountantPages';

import { CADashboardPage, CAHistoryPage, CAReviewDetailPage, CAReviewsListPage } from './pages/ca/CAPages';

import { AIAgentsPage, AICommandCentrePage } from './pages/ai/AICommandCentrePages';

import {
  AdminAuditLogsPage,
  AdminCasesPage,
  AdminCustomersPage,
  AdminDashboardPage,
  AdminDocumentsPage,
  AdminEmployeesPage,
  AdminFinancePage,
  AdminNotificationsEmailsPage,
  AdminReportsPage,
  AdminRolesPage,
  AdminSettingsPage,
  AdminUsersPage,
} from './pages/admin/AdminPages';

import {
  SuperAdminDashboardPage,
  SuperAdminOrgsPage,
  SuperAdminSecurityPage,
} from './pages/superadmin/SuperAdminPages';
import {
  ChecklistsPage,
  ExceptionQueuePage,
  KnowledgeBasePage,
  TaxChallansPage,
} from './pages/operations/OperationsPages';
import { ChatAssistantPage } from './pages/chat/ChatAssistantPage';

export const App: React.FC = () => {
  return (
    <MotionConfig reducedMotion="user">
      <QueryClientProvider client={queryClient}>
        <ThemeProvider>
          <ToastProvider>
            <AuthProvider>
              <BrowserRouter>
                <Routes>
              {/* Public Website */}
              <Route element={<PublicLayout />}>
                <Route path="/" element={<HomePage />} />
                <Route path="/about" element={<AboutPage />} />
                <Route path="/platform" element={<PlatformPage />} />
                <Route path="/features" element={<FeaturesPage />} />
                <Route path="/ai-agents" element={<AIAgentsPublicPage />} />
                <Route path="/services" element={<ServicesPage />} />
                <Route path="/security" element={<SecurityPage />} />
                <Route path="/contact" element={<ContactPage />} />
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register" element={<RegisterPage />} />
                <Route path="/forgot-password" element={<ForgotPasswordPage />} />
              </Route>

              {/* Customer Portal */}
              <Route element={<ProtectedRoute roles={['customer', 'admin']} />}>
                <Route element={<AppShell />}>
                  <Route path="/customer/dashboard" element={<CustomerDashboardPage />} />
                  <Route path="/customer/profile" element={<CustomerProfilePage />} />
                  <Route path="/customer/cases" element={<CustomerCasesPage />} />
                  <Route path="/customer/cases/:id" element={<CustomerCaseDetailPage />} />
                  <Route path="/customer/documents" element={<CustomerDocumentsPage />} />
                  <Route path="/customer/upload" element={<CustomerUploadPage />} />
                  <Route path="/customer/support" element={<CustomerSupportPage />} />
                  <Route path="/customer/notifications" element={<CustomerNotificationsPage />} />
                  <Route path="/customer/payments" element={<CustomerPaymentsPage />} />
                  <Route path="/customer/settings" element={<CustomerSettingsPage />} />
                </Route>
              </Route>

              {/* Support Desk */}
              <Route element={<ProtectedRoute roles={['support', 'admin']} />}>
                <Route element={<AppShell />}>
                  <Route path="/support/dashboard" element={<SupportDashboardPage />} />
                  <Route path="/support/customers" element={<SupportCustomersPage />} />
                  <Route path="/support/queries" element={<SupportQueriesPage />} />
                  <Route path="/support/cases" element={<AdminCasesPage />} />
                </Route>
              </Route>

              {/* Accountant Workspace */}
              <Route element={<ProtectedRoute roles={['accountant', 'ca', 'admin']} />}>
                <Route element={<AppShell />}>
                  <Route path="/accountant/dashboard" element={<AccountantDashboardPage />} />
                  <Route path="/accountant/cases" element={<AccountantDashboardPage />} />
                  <Route path="/accountant/workspace/:id" element={<AccountantCaseWorkspacePage />} />
                  <Route path="/accountant/documents" element={<AdminDocumentsPage />} />
                  <Route path="/accountant/financial-analysis" element={<FinancialAnalysisPage />} />
                  <Route path="/accountant/workpapers" element={<WorkpapersPage />} />
                  <Route path="/accountant/tasks" element={<AccountantDashboardPage />} />
                </Route>
              </Route>

              {/* CA Review & Approval */}
              <Route element={<ProtectedRoute roles={['ca', 'admin']} />}>
                <Route element={<AppShell />}>
                  <Route path="/ca/dashboard" element={<CADashboardPage />} />
                  <Route path="/ca/reviews" element={<CAReviewsListPage />} />
                  <Route path="/ca/reviews/:id" element={<CAReviewDetailPage />} />
                  <Route path="/ca/approvals" element={<CAReviewsListPage mode="pending_ca_review" />} />
                  <Route path="/ca/history" element={<CAHistoryPage />} />
                </Route>
              </Route>

              {/* Shared AI Command Centre & Audit Logs */}
              <Route element={<ProtectedRoute roles={['support', 'accountant', 'ca', 'operations_manager', 'auditor', 'admin']} />}>
                <Route element={<AppShell />}>
                  <Route path="/admin/ai-monitoring" element={<AICommandCentrePage />} />
                  <Route path="/admin/ai-agents" element={<AIAgentsPage />} />
                  <Route path="/admin/audit-logs" element={<AdminAuditLogsPage />} />
                </Route>
              </Route>

              {/* Shared Cases Access for Operations Manager */}
              <Route element={<ProtectedRoute roles={['admin', 'operations_manager']} />}>
                <Route element={<AppShell />}>
                  <Route path="/admin/cases" element={<AdminCasesPage />} />
                </Route>
              </Route>

              {/* Operations & Client Proposal Modules */}
              <Route element={<ProtectedRoute roles={['customer', 'support', 'accountant', 'ca', 'operations_manager', 'auditor', 'admin', 'super_admin']} />}>
                <Route element={<AppShell />}>
                  <Route path="/operations/checklists" element={<ChecklistsPage />} />
                  <Route path="/operations/challans" element={<TaxChallansPage />} />
                  <Route path="/operations/kb" element={<KnowledgeBasePage />} />
                  <Route path="/operations/exceptions" element={<ExceptionQueuePage />} />
                </Route>
              </Route>

              {/* Admin Control Centre */}
              <Route element={<ProtectedRoute roles={['admin']} />}>
                <Route element={<AppShell />}>
                  <Route path="/admin/dashboard" element={<AdminDashboardPage />} />
                  <Route path="/admin/users" element={<AdminUsersPage />} />
                  <Route path="/admin/employees" element={<AdminEmployeesPage />} />
                  <Route path="/admin/customers" element={<AdminCustomersPage />} />
                  <Route path="/admin/documents" element={<AdminDocumentsPage />} />
                  <Route path="/admin/finance" element={<AdminFinancePage />} />
                  <Route path="/admin/payments" element={<AdminFinancePage />} />
                  <Route path="/admin/notifications" element={<AdminNotificationsEmailsPage />} />
                  <Route path="/admin/reports" element={<AdminReportsPage />} />
                  <Route path="/admin/roles" element={<AdminRolesPage />} />
                  <Route path="/admin/settings" element={<AdminSettingsPage />} />
                </Route>
              </Route>

              {/* Shared Notifications & AI Chatbot for all authenticated roles */}
              <Route element={<ProtectedRoute roles={['customer', 'support', 'accountant', 'ca', 'operations_manager', 'auditor', 'admin', 'super_admin']} />}>
                <Route element={<AppShell />}>
                  <Route path="/notifications" element={<CustomerNotificationsPage />} />
                  <Route path="/chat" element={<ChatAssistantPage />} />
                </Route>
              </Route>

              {/* Super Admin Console */}
              <Route element={<ProtectedRoute roles={['super_admin']} />}>
                <Route element={<AppShell />}>
                  <Route path="/super-admin/dashboard" element={<SuperAdminDashboardPage />} />
                  <Route path="/super-admin/organisations" element={<SuperAdminOrgsPage />} />
                  <Route path="/super-admin/system" element={<SuperAdminDashboardPage />} />
                  <Route path="/super-admin/security" element={<SuperAdminSecurityPage />} />
                  <Route path="/super-admin/configuration" element={<AdminSettingsPage />} />
                </Route>
              </Route>

              <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
              </BrowserRouter>
            </AuthProvider>
          </ToastProvider>
        </ThemeProvider>
      </QueryClientProvider>
    </MotionConfig>
  );
};

export default App;
