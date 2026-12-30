# ARTHIQON AI — Database Schema

ORM: SQLAlchemy 2.x (compatible with PostgreSQL 16 in production and SQLite in development).

| Table | Purpose | Key Relationships |
|---|---|---|
| `organisations` | CA firm / practice tenants | Referenced by `users`, `customers`, `employees`, `tax_cases` |
| `users` | Auth identity, role, status, theme preferences | 1:1 `customers` or `employees` |
| `role_policies` | RBAC permission matrices for all 6 roles | Unique `role` |
| `login_history` | Login success/failure/lockout log | FK `users.id` |
| `otp_tokens` | Hashed temporary OTP / reset codes | Indexed `email`, `purpose` |
| `customers` | Taxpayer profile, PAN (masked in API), regime | FK `users.id`, `employees.id` |
| `employees` | Staff profile, department, ICAI no., capacity | FK `users.id` |
| `tax_cases` | Filing/advisory cases, status, priority, checklist | FK `customers.id`, `employees.id` |
| `case_timeline` | Chronological audit events per case | FK `tax_cases.id` |
| `case_notes` | Internal/external notes per case | FK `tax_cases.id`, `users.id` |
| `clarification_requests` | Accountant/CA questions & client replies | FK `tax_cases.id` |
| `support_queries` | Customer support tickets + AI triage output | FK `customers.id`, `tax_cases.id` |
| `documents` | Uploaded metadata, SHA-256 hash, duplicate flag | FK `customers.id`, `tax_cases.id` |
| `extracted_data` | Structured JSON fields, page refs, confidence | FK `documents.id`, `tax_cases.id` |
| `financial_transactions` | Normalized bank entries, AI category, flags | FK `customers.id`, `tax_cases.id`, `documents.id` |
| `workpapers` | Versioned draft computations & regime estimates | FK `tax_cases.id`, `customers.id` |
| `ai_agents` | Registry of all 8 agents, instructions, metrics | Unique `slug` |
| `agent_executions` | Every single/pipeline execution log & latency | FK `ai_agents.slug`, `tax_cases.id` |
| `agent_tasks` | Actionable human/AI task items | FK `ai_agents.slug`, `tax_cases.id`, `users.id` |
| `email_messages` | Inbound/outbound email intel & drafts | FK `customers.id`, `tax_cases.id` |
| `notification_templates` | Configurable message templates | Unique `code` |
| `notifications` | In-app/channel delivery tracking | FK `users.id`, `tax_cases.id` |
| `invoices` | Professional service fee invoices | FK `customers.id`, `tax_cases.id` |
| `payments` | Test/live fee payment receipts | FK `invoices.id`, `customers.id` |
| `approvals` | Immutable CA approval/rejection records | FK `tax_cases.id`, `workpapers.id`, `users.id` |
| `audit_logs` | Read-only immutable platform audit trail | Indexed `action`, `user_email`, `case_id` |
| `system_settings` | Branding, tax year, AI, upload & security settings | Unique `key` |

## Indexes & Constraints
- Composite index `ix_cases_status_ay` on `tax_cases(status, assessment_year)`.
- Composite index `ix_txns_customer_ay` on `financial_transactions(customer_id, assessment_year)`.
- Foreign keys enforced at the database level (`PRAGMA foreign_keys=ON` enabled on SQLite).
- Unique constraints on `users.email`, `customers.customer_code`, `employees.employee_code`, `tax_cases.case_number`, `invoices.invoice_number`, `payments.receipt_number`, `ai_agents.slug`.
