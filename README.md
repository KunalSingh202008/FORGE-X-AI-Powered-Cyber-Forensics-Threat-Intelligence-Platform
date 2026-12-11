# FORGE-X

FORGE-X is a local-first, research-oriented cyber-forensics and threat-intelligence platform for authorized investigators. It preserves a strict distinction between observations, ML predictions, and investigator conclusions.

## Phase 1 status

Implemented: FastAPI application and health endpoint, environment configuration, SQLite-ready SQLAlchemy session layer, persisted case create/list/read/update/archive APIs, evidence-root bootstrap, React/Vite dark forensic shell, Docker entry point, and automated API tests. The dashboard uses the real API health endpoint and intentionally displays meaningful empty states until cases and evidence exist.

## Local development (PowerShell)

```powershell
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
uvicorn app.main:app --app-dir backend --reload
```

In another terminal:

```powershell
Set-Location apps/web
npm install
npm run dev
```

Run backend tests with `python -m pytest`. Build the web client with `npm run build` from `apps/web`. Use Python 3.11 or 3.12; Python 3.14 has not been qualified.

## Safety and limitations

No evidence acquisition, parsing, authentication, ML inference, or reports are implemented in Phase 1. The service never executes uploads; that invariant will remain in subsequent phases. Do not place case evidence or research datasets in Git.

See [architecture](docs/ARCHITECTURE.md), [installation](docs/INSTALLATION.md), and [roadmap](docs/ROADMAP.md).
