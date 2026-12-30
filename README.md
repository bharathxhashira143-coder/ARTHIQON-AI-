# ARTHIQON AI

**Think Smarter. Process Faster. Operate Better.**

ARTHIQON AI is a full-stack financial operations and CA-practice automation platform for Indian accounting and tax workflows. It includes role-based workspaces, case management, a document vault, financial analysis, an AI chat assistant, and an eight-agent orchestration workflow.

## Stack

- Frontend: React 18, TypeScript, Vite, Tailwind CSS, Framer Motion, Recharts
- Backend: FastAPI, SQLAlchemy, Pydantic
- Database: SQLite for local development; PostgreSQL supported for deployment
- AI: Ollama or an OpenAI-compatible chat API; transparent deterministic fallback when no model provider is online

## Quick start — Windows

1. Install **Python 3.11+** and **Node.js 22.22.2+** (or a current Node 24 release).
2. Extract this folder.
3. Double-click `setup-windows.bat` and wait for dependency installation to finish.
4. Double-click `start-windows.bat`.
5. Open the frontend at `http://127.0.0.1:5174` and API docs at `http://127.0.0.1:8008/docs`.

## Quick start — macOS / Linux

Install Python 3.11+ and Node.js 22.22.2+, then run:

```bash
chmod +x start-linux-macos.sh
./start-linux-macos.sh
```

Open `http://127.0.0.1:5174`. API docs: `http://127.0.0.1:8008/docs`.

## AI provider setup

The app can run without paid API credentials, but open-ended LLM answers require a live provider.

### Option A — Local Ollama

1. Install Ollama from https://ollama.com/download.
2. Run `ollama pull llama3.2`.
3. Start the Ollama service (`ollama serve`, if it is not already running).
4. Keep these values in the root `.env`:

```env
AI_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
```

### Option B — OpenAI API

Set the following in the root `.env` and restart the backend:

```env
AI_PROVIDER=openai
OPENAI_API_KEY=your_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini
```

Never commit `.env` or share API keys. The app reports provider status; when a live provider is unavailable, it uses its documented deterministic/database-backed workflows rather than pretending a model responded.

## Demo sign-in accounts

Development seed users are created on first backend startup. All demo accounts use the same development-only password shown below. Change or disable these accounts before any public deployment.

| Role | Email |
|---|---|
| Customer | `customer@arthiqon.ai` |
| Support | `support@arthiqon.ai` |
| Accountant | `accountant@arthiqon.ai` |
| Chartered Accountant | `ca@arthiqon.ai` |
| Admin | `admin@arthiqon.ai` |
| Super Admin | `superadmin@arthiqon.ai` |

**Development-only password:** `Arthiqon@2026`

## Docker

```bash
cp .env.example .env
docker compose up --build
```

Frontend: `http://localhost:8080`; backend docs: `http://localhost:8000/docs`. The frontend Nginx config proxies `/api/` requests to FastAPI.

## Tests

Backend:

```bash
cd backend
python -m pip install -r requirements.txt
python -m pytest -q
```

Frontend (Node 22.22.2+):

```bash
cd frontend
npm ci
npm test
npm run build
```

## Important integration boundaries

- The AI chat assistant and multi-agent workflows use the configured Ollama/OpenAI-compatible chat provider. Without one, database-grounded deterministic workflows remain available.
- PDF/text/spreadsheet processing is supported by the document pipeline. Scanned-image OCR requires the Tesseract executable to be installed and configured.
- OTP, email, SMS, and payments are in explicit development/demo or test modes until their provider credentials and production settings are configured.
- Image generation is **not included in this build**; it must be integrated with an image-generation provider before it can be offered as a working feature.
- This project is a development starter, not a production security/compliance certification. Review secrets, account provisioning, backups, retention, tax calculations, and legal workflows before real customer data is used.

## Documentation

- `API_DOCUMENTATION.md`
- `DATABASE_SCHEMA.md`
- `DEPLOYMENT_GUIDE.md`
- `DEVELOPMENT_PROGRESS.md`
- `TEST_REPORT.md`
