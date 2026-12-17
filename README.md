# GovScheme AI — Full-stack minor project (v2)

A working, database-backed application for discovering Indian public-benefit schemes. It is designed around the project's research architecture: information retrieval, explicit eligibility-condition handling, and source-linked explanations. The app does **not** claim to be an official government portal or make official eligibility decisions.

## What is implemented

- React + Vite responsive app interface with dashboard, directory, scheme detail pages, profile-based discovery, saved schemes and account screens.
- FastAPI backend with REST endpoints, registration/login, JWT sessions, password hashing, user-specific saved schemes and admin scheme creation/deactivation.
- SQLAlchemy persistence. SQLite is the zero-configuration local default; PostgreSQL is supported through `DATABASE_URL` and is used in Docker Compose.
- Search baseline over the curated corpus, category/state filters, and a condition checklist that deliberately reports `information_required` rather than pretending free-text policy clauses are machine-verified rules.
- Importer for a published 2,066-record MyScheme-derived dataset (527 Central + 1,539 State/UT), with 16 source attributes mapped into the application database. Run the import command below; the CSV is downloaded at import time. This is a third-party processed extract, not a live official feed or the complete current portal catalogue.
- API Setu/myScheme integration status endpoint and environment placeholders. Actual API integration requires registration and authorised credentials.

## Run locally (Mac/Linux)

Requirements: Python 3.11+ and Node.js 20+.

Terminal 1 — backend:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Terminal 2 — frontend:

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**. API docs: **http://localhost:8000/docs**. Health: **http://localhost:8000/api/health**.

SQLite database is created at `backend/govscheme.db` on first backend start. No database server is required for the local demo.

## Load 2,066 scheme records (required first step)

After installing backend requirements, run:

```bash
cd backend
python import_myscheme_catalogue.py
```

This downloads the published CSV and imports/updates its records into the configured SQLite or PostgreSQL database. The importer stops if fewer than 1,500 rows are received. Restart the backend after import. See `DATASET_IMPORT.md` for provenance and caveats.

## Create an administrator

Set these before starting the backend (or put them in your shell environment):

```bash
export ADMIN_EMAIL=admin@govscheme.local
export ADMIN_PASSWORD='Use-A-Strong-Unique-Password'
export SECRET_KEY='replace-with-a-long-random-secret'
```

On first startup the admin is created if those variables are set and the account does not already exist. For normal class demonstration, register a citizen account from the app. Do not use the example credentials in a public deployment.

## PostgreSQL with Docker Compose

```bash
cp .env.example .env
# Edit .env and set a strong SECRET_KEY, POSTGRES_PASSWORD and ADMIN_PASSWORD.
docker compose up --build
```

Compose starts PostgreSQL, FastAPI on port 8000 and the Vite development server on port 5173. The compose environment uses PostgreSQL. Local non-Docker startup uses SQLite by default.

## Key API routes

- `GET /api/health`
- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`
- `GET /api/schemes`, `GET /api/schemes/{slug}`, `GET /api/meta`
- `POST /api/eligibility/check`
- `GET /api/saved`, `POST /api/saved/{scheme_id}`, `DELETE /api/saved/{scheme_id}`
- `POST /api/admin/schemes`, `PATCH /api/admin/schemes/{scheme_id}/active`
- `GET /api/integrations/myscheme/status`

## Scheme-data provenance and important limitation

The included import pipeline targets a published 2,066-record third-party extract derived from myScheme (527 Central + 1,539 State/UT). The dataset is not an official live API feed and is not the complete current portal catalogue. The live myScheme dashboard reports 5,150+ schemes. Records can be incomplete or stale; verify current eligibility, benefits, documents and application links with the linked official source.

The myScheme platform reports a catalogue of more than 5,150 schemes. myScheme's published terms prohibit unauthorised automated scraping/copying. Its official support material describes integration through the myScheme API on API Setu, subject to registration and authorised access. Therefore this project intentionally does not scrape the portal or falsely claim the complete catalogue has been imported. See `docs/DATA_AND_INTEGRATION.md`.

## Security and production notes

- Replace `SECRET_KEY`; use HTTPS; configure exact `CORS_ORIGINS`; use managed PostgreSQL and backups.
- Add email verification, rate limiting, CSRF strategy if cookie auth is adopted, audit logging and security review before public launch.
- Do not collect Aadhaar numbers, OTPs, bank credentials or unnecessary sensitive profile data. Aadhaar authentication requires authorised integration and is not implemented.
- The app is a decision-support prototype; no government approval, application submission or benefit tracking integration is claimed.

## Research architecture status

| Research component | Current implementation status |
|---|---|
| Full-stack interface/API/database | Implemented |
| MyScheme-derived 2,066-record import pipeline | Included; run importer to populate DB |
| Keyword relevance baseline | Implemented |
| Semantic embeddings/vector search | Not yet integrated |
| Deterministic machine-readable policy rules | Not yet populated/verified; condition checklist only |
| LLM RAG explanation | Not yet integrated |
| Official myScheme API | Pending authorised API Setu access |
| Full current 5,150+ portal catalogue | Not imported; requires authorised/current source access |

These boundaries are stated explicitly so the academic demonstration is honest and reproducible.

## Reliability fixes in this build (v2.1)

- Scheme directory is paginated (24 records per page in the UI; API supports 1–100 records with `limit` and `offset`). The API returns `total`, `has_more`, `limit` and `offset`; it no longer caps the directory at 250 records.
- State and UT filters use a canonical 36-entry list, normalize common aliases (for example Orissa → Odisha), reject unknown names with HTTP 422, and apply Central schemes nationally while matching state schemes against normalized jurisdiction values.
- Eligibility screening uses conservative, explainable tri-state results (`satisfied`, `not_satisfied`, `unknown`) for clearly expressed age, income and state conditions. It deliberately leaves unparseable or missing criteria as `unknown`; it must not be described as a complete legal eligibility decision engine.
- Importer checks that the source CSV has at least 1,500 rows before touching the database, maps known state names, upserts by slug, and prints inserted/updated/active totals. Run it and verify the reported active count before the demo.
- Authentication validates inputs, normalizes email, uses hashed passwords and 12-hour JWTs; admin routes require an admin role. Configure a unique long `SECRET_KEY` and admin credentials before deployment. The default secret is for local development only.
- Saved scheme rows have a database uniqueness constraint to prevent duplicate saves.

## Verification status and important limits

Python source compilation was checked for this package. A full live integration test could not be run in the build environment because required Python packages and Node dependencies could not be downloaded (network access was unavailable). Run the install/start steps above on your Mac, then verify `/api/health`, register/login, scheme search and pagination, state filters, saved schemes, and admin operations before presenting. No software can honestly be guaranteed bug-free without executing it in the target environment.

The importer downloads a third-party processed MyScheme-derived CSV; it is not a live official government feed. It does not prove that every record is current or eligible. Validate each scheme's source link, rules and date with the relevant official authority. The API's rule parser is intentionally conservative; conditions it cannot interpret remain `unknown`.
