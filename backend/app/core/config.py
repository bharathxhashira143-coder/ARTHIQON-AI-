from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "ARTHIQON AI")
    APP_TAGLINE: str = "Think Smarter. Process Faster. Operate Better."
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = os.getenv("APP_ENV", "development")
    DEBUG: bool = os.getenv("DEBUG", "true").lower() in ("true", "1", "yes")

    SECRET_KEY: str = os.getenv(
        "SECRET_KEY", "arthiqon-dev-secret-change-in-production-9f8a7b6c5d4e3f2a1b"
    )
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "720")
    )

    ALLOWED_ORIGINS: List[str] = [
        o.strip()
        for o in os.getenv(
            "ALLOWED_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174,http://localhost:4173,http://127.0.0.1:4173,http://localhost:8080,http://localhost:3000",
        ).split(",")
        if o.strip()
    ]

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{(BASE_DIR / 'arthiqon_ai.db').as_posix()}"
    )

    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    AI_PROVIDER: str = os.getenv("AI_PROVIDER", "ollama")
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3.2")
    AI_REQUEST_TIMEOUT_SECONDS: int = int(
        os.getenv("AI_REQUEST_TIMEOUT_SECONDS", "30")
    )
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    UPLOAD_DIR: Path = Path(os.getenv("UPLOAD_DIR", str(BASE_DIR / "uploads")))
    BACKUP_DIR: Path = Path(os.getenv("BACKUP_DIR", str(BASE_DIR / "backups")))
    MAX_UPLOAD_MB: int = int(os.getenv("MAX_UPLOAD_MB", "15"))
    ENABLE_OCR: bool = os.getenv("ENABLE_OCR", "true").lower() in ("true", "1", "yes")
    TESSERACT_CMD: str = os.getenv("TESSERACT_CMD", "")

    OTP_SIMULATION_MODE: bool = os.getenv("OTP_SIMULATION_MODE", "true").lower() in (
        "true",
        "1",
        "yes",
    )
    EMAIL_PROVIDER: str = os.getenv("EMAIL_PROVIDER", "demo")
    SMS_PROVIDER: str = os.getenv("SMS_PROVIDER", "demo")
    PAYMENT_MODE: str = os.getenv("PAYMENT_MODE", "test")

    RATE_LIMIT_REQUESTS_PER_MINUTE: int = int(
        os.getenv("RATE_LIMIT_REQUESTS_PER_MINUTE", "240")
    )

    ALLOWED_UPLOAD_EXTENSIONS = {
        ".pdf",
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".doc",
        ".docx",
        ".csv",
        ".xlsx",
        ".xls",
        ".txt",
        ".json",
    }

    CURRENT_ASSESSMENT_YEAR: str = os.getenv("CURRENT_ASSESSMENT_YEAR", "AY 2026-27")


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    settings.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    return settings
