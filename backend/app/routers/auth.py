from __future__ import annotations

from datetime import datetime, timedelta, timezone

from pathlib import Path
from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.permissions import ROLE_PERMISSIONS
from app.core.security import (
    create_access_token,
    generate_otp_code,
    get_current_user,
    hash_password,
    log_audit,
    mask_pan,
    verify_password,
)
from app.models.entities import Customer, LoginHistory, Organisation, OtpToken, User
from app.schemas.common import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    OtpSendRequest,
    OtpVerifyRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    ResetPasswordRequest,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
settings = get_settings()


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def serialize_user(user: User, db: Session) -> dict:
    data = {
        "id": user.id,
        "org_id": user.org_id,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "role": user.role,
        "status": user.status,
        "email_verified": user.email_verified,
        "avatar_initials": user.avatar_initials,
        "theme_preference": user.theme_preference,
        "accent_color": user.accent_color,
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "permissions": sorted(list(ROLE_PERMISSIONS.get(user.role, set()))),
        "is_demo": user.is_demo,
    }
    if user.role == "customer":
        cust = db.query(Customer).filter(Customer.user_id == user.id).first()
        if cust:
            data["customer"] = {
                "id": cust.id,
                "customer_code": cust.customer_code,
                "pan_masked": mask_pan(cust.pan_number),
                "taxpayer_type": cust.taxpayer_type,
                "city": cust.city,
                "state": cust.state,
                "address": cust.address,
                "pincode": cust.pincode,
                "employer_name": cust.employer_name,
                "preferred_regime": cust.preferred_regime,
            }
    return data


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if "@" not in email:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    if not payload.consent_accepted:
        raise HTTPException(status_code=400, detail="Please accept data privacy consent to register.")

    org = db.query(Organisation).first()
    parts = [p for p in payload.full_name.strip().split() if p]
    initials = "".join(p[0].upper() for p in parts[:2]) or "CU"

    user = User(
        org_id=org.id if org else None,
        full_name=payload.full_name.strip(),
        email=email,
        phone=payload.phone.strip(),
        password_hash=hash_password(payload.password),
        role="customer",
        status="active",
        email_verified=False,
        avatar_initials=initials,
    )
    db.add(user)
    db.flush()

    cust_count = db.query(Customer).count()
    cust = Customer(
        user_id=user.id,
        org_id=org.id if org else None,
        customer_code=f"CUST-{1001 + cust_count}",
        pan_number=payload.pan_number.strip().upper(),
        taxpayer_type=payload.taxpayer_type,
        consent_accepted=True,
        consent_timestamp=utcnow(),
    )
    db.add(cust)
    log_audit(
        db,
        action="user_registered",
        entity_type="user",
        entity_id=str(user.id),
        user=user,
        details={"role": "customer", "email": email},
        request=request,
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(str(user.id), user.role, {"email": user.email})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": serialize_user(user, db),
        "otp_simulation_mode": settings.OTP_SIMULATION_MODE,
    }


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    ip = request.client.host if request.client else "local"
    ua = request.headers.get("user-agent", "")[:250]

    if not user or not verify_password(payload.password, user.password_hash):
        db.add(
            LoginHistory(
                user_id=user.id if user else None,
                email=email,
                status="failed",
                ip_address=ip,
                user_agent=ua,
                reason="Invalid email or password",
            )
        )
        log_audit(
            db,
            action="login_failed",
            entity_type="user",
            user_email=email,
            user_role=user.role if user else "unknown",
            details={"reason": "invalid_credentials"},
            ip_address=ip,
            status_text="failed",
        )
        db.commit()
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    if user.status != "active":
        db.add(
            LoginHistory(
                user_id=user.id,
                email=email,
                status="locked",
                ip_address=ip,
                user_agent=ua,
                reason=f"Account status: {user.status}",
            )
        )
        db.commit()
        raise HTTPException(
            status_code=403,
            detail=f"Your account is currently {user.status}. Please contact support.",
        )

    user.last_login_at = utcnow()
    db.add(
        LoginHistory(
            user_id=user.id,
            email=email,
            status="success",
            ip_address=ip,
            user_agent=ua,
            reason="Authenticated",
        )
    )
    log_audit(
        db,
        action="login_success",
        entity_type="user",
        entity_id=str(user.id),
        user=user,
        details={"role": user.role},
        ip_address=ip,
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(str(user.id), user.role, {"email": user.email})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": serialize_user(user, db),
    }


@router.post("/logout")
def logout(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    log_audit(db, action="logout", entity_type="user", entity_id=str(current_user.id), user=current_user, request=request)
    db.commit()
    return {"message": "Signed out successfully."}


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return serialize_user(current_user, db)


@router.put("/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None and payload.full_name.strip():
        current_user.full_name = payload.full_name.strip()
        parts = [p for p in current_user.full_name.split() if p]
        current_user.avatar_initials = "".join(p[0].upper() for p in parts[:2]) or "AQ"
    if payload.phone is not None:
        current_user.phone = payload.phone.strip()
    if payload.theme_preference in ("light", "dark", "system"):
        current_user.theme_preference = payload.theme_preference
    if payload.accent_color in ("blue", "indigo", "violet", "emerald", "teal"):
        current_user.accent_color = payload.accent_color

    if current_user.role == "customer":
        cust = db.query(Customer).filter(Customer.user_id == current_user.id).first()
        if cust:
            for field in ("pan_number", "city", "state", "address", "pincode", "employer_name", "preferred_regime", "taxpayer_type"):
                val = getattr(payload, field, None)
                if val is not None:
                    setattr(cust, field, val.upper() if field == "pan_number" else val)

    log_audit(db, action="profile_updated", entity_type="user", entity_id=str(current_user.id), user=current_user)
    db.commit()
    db.refresh(current_user)
    return serialize_user(current_user, db)


@router.get("/login-history")
def get_login_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(LoginHistory)
        .filter(LoginHistory.user_id == current_user.id)
        .order_by(LoginHistory.created_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": r.id,
            "email": r.email,
            "status": r.status,
            "ip_address": r.ip_address,
            "reason": r.reason,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/otp/send")
def send_otp(payload: OtpSendRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    code = generate_otp_code()
    db.add(
        OtpToken(
            email=email,
            purpose=payload.purpose,
            code_hash=hash_password(code),
            expires_at=utcnow() + timedelta(minutes=10),
        )
    )
    db.commit()
    resp = {
        "message": (
            "Development OTP generated locally. No SMS/email was sent because no external provider is configured."
            if settings.OTP_SIMULATION_MODE
            else "OTP queued for delivery."
        ),
        "simulation_mode": settings.OTP_SIMULATION_MODE,
        "expires_in_minutes": 10,
    }
    if settings.OTP_SIMULATION_MODE:
        resp["dev_otp_code"] = code
    return resp


@router.post("/otp/verify")
def verify_otp(payload: OtpVerifyRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    tok = (
        db.query(OtpToken)
        .filter(
            OtpToken.email == email,
            OtpToken.purpose == payload.purpose,
            OtpToken.is_used == False,  # noqa: E712
        )
        .order_by(OtpToken.created_at.desc())
        .first()
    )
    if not tok or tok.expires_at < utcnow() or not verify_password(payload.code, tok.code_hash):
        raise HTTPException(status_code=400, detail="Invalid or expired OTP code.")
    tok.is_used = True
    user = db.query(User).filter(User.email == email).first()
    if user and payload.purpose == "verify_email":
        user.email_verified = True
    db.commit()
    return {"verified": True, "message": "OTP verified successfully."}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    code = generate_otp_code()
    if user:
        db.add(
            OtpToken(
                email=email,
                purpose="reset_password",
                code_hash=hash_password(code),
                expires_at=utcnow() + timedelta(minutes=15),
            )
        )
        db.commit()
    resp = {
        "message": "If an account exists for this email, a password reset code has been prepared.",
        "simulation_mode": settings.OTP_SIMULATION_MODE,
    }
    if settings.OTP_SIMULATION_MODE and user:
        resp["dev_reset_code"] = code
    return resp


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    tok = (
        db.query(OtpToken)
        .filter(
            OtpToken.email == email,
            OtpToken.purpose == "reset_password",
            OtpToken.is_used == False,  # noqa: E712
        )
        .order_by(OtpToken.created_at.desc())
        .first()
    )
    if not tok or tok.expires_at < utcnow() or not verify_password(payload.code, tok.code_hash):
        raise HTTPException(status_code=400, detail="Invalid or expired reset code.")
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="Account not found.")
    user.password_hash = hash_password(payload.new_password)
    tok.is_used = True
    log_audit(db, action="password_reset", entity_type="user", entity_id=str(user.id), user=user)
    db.commit()
    return {"message": "Password reset successfully. You may now sign in."}


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    if payload.new_password == payload.current_password:
        raise HTTPException(status_code=400, detail="New password must be different from current password.")
    current_user.password_hash = hash_password(payload.new_password)
    log_audit(db, action="password_changed", entity_type="user", entity_id=str(current_user.id), user=current_user)
    db.commit()
    return {"message": "Password changed successfully."}


@router.post("/avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ext = Path(file.filename or "avatar.png").suffix.lower()
    if ext not in (".png", ".jpg", ".jpeg", ".webp"):
        raise HTTPException(status_code=400, detail="Avatar must be PNG, JPG, JPEG, or WEBP.")
    avatar_dir = settings.UPLOAD_DIR / "avatars"
    avatar_dir.mkdir(parents=True, exist_ok=True)
    # Remove any old avatar for this user
    for existing in avatar_dir.glob(f"user_{current_user.id}.*"):
        existing.unlink(missing_ok=True)
    dest = avatar_dir / f"user_{current_user.id}{ext}"
    size = 0
    with open(dest, "wb") as out:
        while chunk := await file.read(65536):
            size += len(chunk)
            if size > 3 * 1024 * 1024:
                out.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail="Avatar image must be under 3 MB.")
            out.write(chunk)
    log_audit(db, action="avatar_uploaded", entity_type="user", entity_id=str(current_user.id), user=current_user, details={"size_bytes": size})
    db.commit()
    return {"message": "Profile image updated.", "avatar_url": f"/api/auth/avatar/{current_user.id}"}


@router.get("/avatar/{user_id}")
def get_avatar(user_id: int):
    avatar_dir = settings.UPLOAD_DIR / "avatars"
    if not avatar_dir.exists():
        raise HTTPException(status_code=404, detail="No avatar found.")
    for candidate in avatar_dir.glob(f"user_{user_id}.*"):
        ext = candidate.suffix.lower()
        media = "image/png" if ext == ".png" else "image/webp" if ext == ".webp" else "image/jpeg"
        return FileResponse(path=str(candidate), media_type=media)
    raise HTTPException(status_code=404, detail="No avatar found.")
