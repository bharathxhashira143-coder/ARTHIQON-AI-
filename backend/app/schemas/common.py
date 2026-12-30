from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=180)
    password: str = Field(..., min_length=4, max_length=128)


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=140)
    email: str = Field(..., min_length=5, max_length=180)
    phone: str = Field(default="", max_length=30)
    password: str = Field(..., min_length=6, max_length=128)
    pan_number: str = Field(default="", max_length=20)
    taxpayer_type: str = Field(default="Individual - Salaried")
    consent_accepted: bool = Field(default=True)


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    theme_preference: Optional[str] = None
    accent_color: Optional[str] = None
    pan_number: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    address: Optional[str] = None
    pincode: Optional[str] = None
    employer_name: Optional[str] = None
    preferred_regime: Optional[str] = None
    taxpayer_type: Optional[str] = None


class OtpSendRequest(BaseModel):
    email: str
    purpose: str = "verify_email"


class OtpVerifyRequest(BaseModel):
    email: str
    purpose: str = "verify_email"
    code: str


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    email: str
    code: str
    new_password: str = Field(..., min_length=6, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=4, max_length=128)
    new_password: str = Field(..., min_length=6, max_length=128)


class DocumentRenameRequest(BaseModel):
    original_filename: Optional[str] = Field(default=None, min_length=1, max_length=240)
    category: Optional[str] = Field(default=None, min_length=1, max_length=80)
    assessment_year: Optional[str] = Field(default=None, min_length=4, max_length=20)


class CaseCreateRequest(BaseModel):
    customer_id: Optional[int] = None
    title: str = Field(..., min_length=3, max_length=200)
    service_type: str = Field(..., min_length=2, max_length=100)
    assessment_year: str = Field(default="AY 2026-27")
    priority: str = Field(default="medium")
    description: str = Field(default="")
    service_fee: Optional[float] = None


class CaseUpdateRequest(BaseModel):
    title: Optional[str] = None
    service_type: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    progress_percent: Optional[int] = None
    assigned_accountant_id: Optional[int] = None
    assigned_ca_id: Optional[int] = None
    description: Optional[str] = None
    checklist: Optional[List[Dict[str, Any]]] = None
    due_date: Optional[str] = None


class NoteCreateRequest(BaseModel):
    content: str = Field(..., min_length=2)
    is_internal: bool = True


class ClarificationCreateRequest(BaseModel):
    question: str = Field(..., min_length=3)


class ClarificationRespondRequest(BaseModel):
    response: str = Field(..., min_length=1)


class SupportQueryCreateRequest(BaseModel):
    subject: str = Field(..., min_length=3, max_length=200)
    message: str = Field(..., min_length=3)
    case_id: Optional[int] = None
    category: str = "general"


class SupportQueryUpdateRequest(BaseModel):
    status: Optional[str] = None
    priority: Optional[str] = None
    human_response: Optional[str] = None
    assigned_to_name: Optional[str] = None


class ExtractionCorrectionRequest(BaseModel):
    fields: Dict[str, Any]
    summary: Optional[str] = None
    is_verified: bool = True


class TransactionCorrectionRequest(BaseModel):
    category: str
    notes: Optional[str] = ""
    is_verified: bool = True


class CADecisionRequest(BaseModel):
    decision: str  # approved, rejected, returned_for_correction
    comments: str = Field(..., min_length=2)
    workpaper_id: Optional[int] = None


class AgentConfigUpdateRequest(BaseModel):
    is_enabled: Optional[bool] = None
    instructions: Optional[str] = None
    prompt_version: Optional[str] = None
    max_retries: Optional[int] = None
    timeout_seconds: Optional[int] = None
    provider: Optional[str] = None
    model_name: Optional[str] = None


class AgentRunRequest(BaseModel):
    agent_slug: str
    case_id: Optional[int] = None
    document_id: Optional[int] = None
    query: Optional[str] = None
    email_id: Optional[int] = None
    extra: Dict[str, Any] = Field(default_factory=dict)


class PipelineRunRequest(BaseModel):
    case_id: int
    document_id: Optional[int] = None
    pipeline_name: str = "document_to_ca_pipeline"


class UserAdminCreateRequest(BaseModel):
    full_name: str = Field(..., min_length=2)
    email: str = Field(..., min_length=5)
    phone: str = ""
    password: str = Field(default="Arthiqon@2026", min_length=6)
    role: str = "customer"
    status: str = "active"
    department: str = "Direct Tax"
    designation: str = "Tax Accountant"
    icai_membership_no: str = ""
    pan_number: str = ""


class UserAdminUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    role: Optional[str] = None
    status: Optional[str] = None


class EmployeeCreateUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    password: Optional[str] = None
    role: Optional[str] = None
    department: Optional[str] = None
    designation: Optional[str] = None
    icai_membership_no: Optional[str] = None
    specialization: Optional[str] = None
    max_capacity: Optional[int] = None
    status: Optional[str] = None


class CustomerAdminUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    pan_number: Optional[str] = None
    taxpayer_type: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    status: Optional[str] = None
    assigned_accountant_id: Optional[int] = None


class InvoiceCreateRequest(BaseModel):
    customer_id: int
    case_id: Optional[int] = None
    description: str
    subtotal: float = Field(..., gt=0)
    gst_rate: float = 0.18
    fee_category: str = "professional_service_fee"


class PaymentRecordRequest(BaseModel):
    invoice_id: Optional[int] = None
    customer_id: Optional[int] = None
    case_id: Optional[int] = None
    amount: float = Field(..., gt=0)
    method: str = "UPI (Test Mode)"
    payment_type: str = "professional_service_fee"


class NotificationTemplateUpdateRequest(BaseModel):
    name: Optional[str] = None
    subject: Optional[str] = None
    body: Optional[str] = None
    is_active: Optional[bool] = None


class EmailDraftRequest(BaseModel):
    recipient: str
    subject: str
    body: str
    matched_customer_id: Optional[int] = None
    matched_case_id: Optional[int] = None
    simulate_send: bool = True


class EmailInboundRequest(BaseModel):
    sender: str
    subject: str
    body: str


class SettingUpdateRequest(BaseModel):
    settings: Dict[str, Any]


class RolePolicyUpdateRequest(BaseModel):
    label: Optional[str] = None
    description: Optional[str] = None
    permissions: Optional[List[str]] = None


class OrganisationRequest(BaseModel):
    name: str
    code: str
    firm_registration_no: str = ""
    gstin: str = ""
    email: str = ""
    phone: str = ""
    city: str = "Bengaluru"
    state: str = "Karnataka"
    plan: str = "enterprise"
    status: str = "active"
