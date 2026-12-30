# ARTHIQON AI — REST API Documentation

Base URL: `http://localhost:8000`  
Interactive OpenAPI Swagger UI: `http://localhost:8000/docs`  
Authentication: Bearer JWT (`Authorization: Bearer <token>`)

## System
- `GET /api/health` — Application & database engine health check.

## Authentication (`/api/auth`)
- `POST /api/auth/register` — Register customer account with consent & masked PAN.
- `POST /api/auth/login` — Authenticate and issue JWT (records login history & audit log).
- `POST /api/auth/logout` — Record logout audit event.
- `GET /api/auth/me` — Current authenticated user profile & permissions.
- `PUT /api/auth/profile` — Update profile, theme, and accent preferences.
- `GET /api/auth/login-history` — Recent sign-in attempts for current user.
- `POST /api/auth/otp/send` — Generate OTP (dev simulation mode clearly flagged).
- `POST /api/auth/otp/verify` — Verify OTP code.
- `POST /api/auth/forgot-password` — Generate reset code.
- `POST /api/auth/reset-password` — Verify code and reset password.

## Customer Portal (`/api/customer`)
- `GET /api/customer/overview` — Dashboard KPIs, recent cases & notifications.
- `GET /api/customer/notifications` — List user notifications.
- `POST /api/customer/notifications/{id}/read` / `read-all` — Mark notifications read.
- `GET /api/customer/support` / `POST /api/customer/support` — Ticket history & Customer Intelligence Agent triage.
- `GET /api/customer/payments` / `POST /api/customer/payments/pay` — Invoices & test-mode fee payment.

## Support Desk (`/api/support`)
- `GET /api/support/dashboard` — Open/escalated query stats.
- `GET /api/support/queries` / `PUT /api/support/queries/{id}` — Manage & resolve queries.
- `GET /api/support/customers` — Customer directory (masked PAN).

## Cases (`/api/cases`)
- `GET /api/cases` — Role-scoped case listing with search & filters.
- `POST /api/cases` — Create service request.
- `GET /api/cases/{id}` — Full detail (documents, extractions, workpapers, timeline, clarifications, notes).
- `PUT /api/cases/{id}` — Update status, priority, assignment, checklist (non-CAs blocked from setting `approved`).
- `POST /api/cases/{id}/submit-ca` — Submit case & workpaper to CA approval queue.
- `POST /api/cases/{id}/notes` — Internal notes.
- `POST /api/cases/{id}/clarifications` & `/{clar_id}/respond` — Clarification workflow.

## Documents (`/api/documents`)
- `GET /api/documents` — Role-isolated document listing.
- `POST /api/documents/upload` — Multi-file upload, SHA-256 duplicate check, automatic Document Intelligence & Financial Analysis trigger.
- `GET /api/documents/{id}/download` — Isolated download endpoint.
- `POST /api/documents/{id}/process` — Reprocess document via Document Intelligence Agent.
- `PUT /api/documents/extractions/{id}` — Human verification & field correction.
- `DELETE /api/documents/{id}` — Admin-only deletion with audit log.

## Financial Analysis (`/api/financial`)
- `GET /api/financial/transactions` — List transactions with flagged filter.
- `PUT /api/financial/transactions/{id}` — Verify/override AI classification.
- `GET /api/financial/summary` — Income, interest, expense & flag summary.
- `GET /api/financial/historical-comparison/{customer_id}` — Trigger Historical Comparison Agent.
- `GET /api/financial/workpapers` & `POST /api/financial/workpapers/generate/{case_id}` — Draft workpapers.
- `GET /api/financial/export/transactions?fmt=csv|xlsx` — Export transactions.

## CA Review & Approval (`/api/ca`)
- `GET /api/ca/dashboard` — Approval queue stats & recent decisions.
- `GET /api/ca/reviews?status=...` — Filtered review queue.
- `POST /api/ca/reviews/{case_id}/decision` — CA-only `approved` / `rejected` / `returned_for_correction`.
- `GET /api/ca/history` — Immutable approval history.

## Multi-Agent AI (`/api/ai`)
- `GET /api/ai/status` — Live Ollama/OpenAI connectivity check.
- `GET /api/ai/overview` — Command Centre KPIs, agents, and live pipeline nodes.
- `GET /api/ai/agents` & `GET /api/ai/agents/{slug}` & `PUT /api/ai/agents/{slug}` — Registry & config.
- `POST /api/ai/run` — Execute a single agent.
- `POST /api/ai/pipeline/run` — Execute full Central AI Orchestrator pipeline.
- `GET /api/ai/executions` & `POST /api/ai/executions/{id}/retry` & `/mark-reviewed` — Monitoring & controls.

## Administration (`/api/admin`)
- `GET /api/admin/dashboard` — Database-driven KPIs, charts & recent audit activity.
- `GET/POST/PUT /api/admin/users` — User management.
- `GET/POST/PUT /api/admin/employees` — Employee management & workload.
- `GET/PUT /api/admin/customers` — Customer management.
- `GET /api/admin/finance`, `POST /api/admin/invoices`, `POST /api/admin/payments` — Billing & test-mode payments.
- `GET /api/admin/notifications`, `PUT /api/admin/notifications/templates/{id}` — Notification templates & history.
- `GET /api/admin/emails`, `POST /api/admin/emails/inbound-demo`, `POST /api/admin/emails/draft` — Email Intelligence demo workflows.
- `GET /api/admin/reports/export/{cases|customers|employees|revenue|ai}?fmt=csv|xlsx` — CSV & Excel exports.
- `GET /api/admin/audit-logs` — **Read-only** immutable audit log (no PUT/DELETE routes exist).
- `GET/PUT /api/admin/roles` — Role policy inspection (updates restricted to Super Admin).
- `GET/PUT /api/admin/settings` — System configuration.

## Super Admin (`/api/super-admin`)
- `GET /api/super-admin/dashboard` — Global stats & runtime diagnostics.
- `GET/POST /api/super-admin/organisations` — Multi-tenant organisation management.
- `GET /api/super-admin/security` — Security posture checklist.
