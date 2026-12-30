export type UserRole =
  | 'customer'
  | 'support'
  | 'accountant'
  | 'ca'
  | 'operations_manager'
  | 'admin'
  | 'auditor'
  | 'super_admin';

export interface CustomerSummary {
  id: number;
  customer_code: string;
  pan_masked: string;
  taxpayer_type: string;
  city?: string;
  state?: string;
  address?: string;
  pincode?: string;
  employer_name?: string;
  preferred_regime?: string;
}

export interface AuthUser {
  id: number;
  org_id?: number;
  full_name: string;
  email: string;
  phone: string;
  role: UserRole;
  status: string;
  email_verified: boolean;
  avatar_initials: string;
  theme_preference: 'light' | 'dark' | 'system';
  accent_color: 'blue' | 'navy' | 'violet' | 'teal' | 'emerald' | 'cyan' | 'burgundy' | 'graphite';
  last_login_at?: string | null;
  created_at?: string;
  permissions: string[];
  is_demo?: boolean;
  customer?: CustomerSummary;
}

export interface TaxCase {
  id: number;
  case_number: string;
  customer_id: number;
  customer_name: string;
  customer_email: string;
  customer_pan_masked: string;
  assigned_accountant_id?: number | null;
  assigned_accountant_name: string;
  assigned_ca_id?: number | null;
  assigned_ca_name: string;
  title: string;
  service_type: string;
  assessment_year: string;
  status: string;
  priority: string;
  progress_percent: number;
  service_fee: number;
  due_date?: string | null;
  is_overdue: boolean;
  description: string;
  ai_summary: string;
  documents_count: number;
  checklist: { label: string; done: boolean }[];
  is_demo?: boolean;
  created_at: string;
  updated_at: string;
  documents?: any[];
  timeline?: any[];
  clarifications?: any[];
  notes?: any[];
  workpapers?: any[];
  approvals?: any[];
}

export interface AIAgent {
  id: number;
  slug: string;
  name: string;
  short_code: string;
  description: string;
  instructions: string;
  prompt_version: string;
  tools: string[];
  permissions: string[];
  is_enabled: boolean;
  status: string;
  max_retries: number;
  timeout_seconds: number;
  provider: string;
  model_name: string;
  total_executions: number;
  failed_executions: number;
  avg_latency_ms: number;
  last_run_at?: string | null;
  recent_executions?: any[];
}

export const ROLE_HOME: Record<UserRole, string> = {
  customer: '/customer/dashboard',
  support: '/support/dashboard',
  accountant: '/accountant/dashboard',
  ca: '/ca/dashboard',
  operations_manager: '/operations/exceptions',
  admin: '/admin/dashboard',
  auditor: '/admin/audit-logs',
  super_admin: '/super-admin/dashboard',
};

export const ROLE_LABELS: Record<UserRole, string> = {
  customer: 'Customer',
  support: 'Support Executive',
  accountant: 'Accountant',
  ca: 'Chartered Accountant',
  operations_manager: 'Operations Manager',
  admin: 'Administrator',
  auditor: 'Security / Auditor',
  super_admin: 'Super Admin',
};
