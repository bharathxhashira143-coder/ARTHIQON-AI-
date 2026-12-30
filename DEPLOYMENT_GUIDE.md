# ARTHIQON AI — Deployment Guide

This guide covers local development, Docker Compose deployment, and production hardening considerations without assuming any specific cloud free tier or exposing credentials.

---

## 1. Environment Configuration

Copy `.env.example` to `.env` inside the project root (or `backend/.env`) and set strong secrets:

```bash
SECRET_KEY=<generate-64-byte-random-hex>
APP_ENV=production
DEBUG=false
ALLOWED_ORIGINS=https://app.yourdomain.com
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/arthiqon_ai
```

### External Service Modes (Explicitly Opt-In)
- **LLM Provider:** `AI_PROVIDER=ollama` (`OLLAMA_BASE_URL`, `OLLAMA_MODEL`) or `AI_PROVIDER=openai` (`OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL`). Leave unconfigured to run verified deterministic extraction and analysis.
- **OTP:** Set `OTP_SIMULATION_MODE=false` once a live SMS/email provider is wired.
- **Email:** Set `EMAIL_PROVIDER` with Gmail API or Microsoft Graph credentials.
- **Payments:** Set `PAYMENT_MODE=live` only after configuring verified gateway keys and webhook signature validation.
- **OCR:** Install Tesseract OCR (`tesseract`) on the backend host and configure `TESSERACT_CMD`.

---

## 2. Local Development Startup

### Backend (FastAPI + SQLAlchemy)
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### Frontend (React + Vite + TypeScript)
```powershell
cd frontend
npm install
npm run dev
```

Or use the included helper script `.\start-dev.ps1`.

---

## 3. Production Build & Verification

```powershell
# Backend tests
cd backend
.\.venv\Scripts\pytest.exe -v tests\test_api.py -p no:cacheprovider

# Frontend unit tests & production build
cd frontend
npm test
npm run build
```

---

## 4. Docker Compose Deployment

```bash
cp .env.example .env
# Edit .env with production secrets before running
docker compose up -d --build
```

Services defined in `docker-compose.yml`:
- `backend`: FastAPI API server (`8000`)
- `frontend`: Production static build served via Nginx (`8080`)
- `postgres`: PostgreSQL database
- `redis`: Redis broker (for optional background worker scaling)
- `ollama`: Local LLM inference runtime (optional)

---

## 5. Production Security Checklist

1. Replace default `SECRET_KEY` and rotate seeded demo passwords (or disable seeding in production).
2. Terminate HTTPS/TLS at your reverse proxy (Nginx, Caddy, Cloudflare, or cloud load balancer).
3. Move private document uploads (`backend/uploads/`) to encrypted private object storage (S3/GCS/Azure Blob with IAM policies).
4. Enable antivirus scanning (e.g., ClamAV) on the upload hook before marking uploaded documents clean.
5. Schedule automated PostgreSQL backups (`pg_dump`) and retain encrypted off-site snapshots.
6. Restrict `ALLOWED_ORIGINS` strictly to trusted frontend origins.
