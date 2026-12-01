# OsintX 3.0 — development preview

Privacy-first workspace for organizing your own or explicitly authorized reviews.

[Español](README.es.md)

## Phase 1

This is the first development phase of 3.0 (`3.0.0-dev.1`), not a finished replacement for 2.2.

- Responsive HUD interface with navigation, review cards and accessible status messages.
- Local format classification for domains, IPv4/IPv6, URLs, email-format strings, aliases and GitHub repository URLs. It does not verify identities or contact the Internet.
- Six manual review categories for authorized assets and personal account security.
- SQLite review history with a maximum of 100 records, deletion, JSON and Markdown export.
- Only category, outcome and timestamp are retained. The classifier input stays in the browser and is cleared after submission.
- Local-only service, same-origin mutation checks, browser security headers and non-caching API responses.

The original connectors and database files are preserved. Legacy endpoints are **not registered** in this phase: the old history has no access isolation, some connectors return unnecessary personal information, and the legacy breach endpoint may return credentials. No automatic searches, external AI requests or legacy cache access are performed by this preview. The new history uses a separate `backend/osintx_v3.db` database and does not read or migrate `osintx.db`.

## Installation on Windows (PowerShell)

Requirements: Python 3.12 or later and Git. Run these commands in PowerShell:

```powershell
git clone https://github.com/splxcy/OsintX.git
cd OsintX
git switch feature/osintx-v3
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

If Python 3.12 is not installed but a later version is available, use that version with `py`. Open `http://127.0.0.1:8000/` in your browser. No API keys or `.env` configuration are required for the preview. Stop the server with Ctrl+C. Do not bind to a public address or expose the workspace through a reverse proxy: this version is single-user and intended for the local computer.

When reviewing the pre-merge branch locally, use your existing checkout rather than cloning it again.

## Tests

From the repository root, after installation:

```powershell
cd backend
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Tests use a temporary SQLite database; they do not read real accounts, external services or existing history.

Optional JavaScript classifier tests (Node.js 20+): `node --test tests/test_classifier.cjs` from `backend`.

## Architecture

| Component | Responsibility |
|---|---|
| `backend/main.py` | FastAPI app factory, lifespan, local access controls, static UI |
| `backend/review_store.py` | SQLAlchemy model for review metadata |
| `backend/routers/reviews.py` | Validated, bounded history and report exports |
| `backend/static/` | Responsive HTML, CSS and vanilla JavaScript |
| `backend/tests/` | Offline API and privacy regression tests |
| `backend/routers/`, `backend/services/` | Original 2.2 connector source, retained but inactive |

The UI uses Space Grotesk and JetBrains Mono if installed locally, with system font fallbacks to avoid remote font requests.

## Local API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/status` | Version and local-mode status |
| GET | `/api/reviews` | List non-sensitive review metadata |
| POST | `/api/reviews` | Record a category and outcome |
| DELETE | `/api/reviews/{id}` | Delete one record |
| GET | `/api/reviews/export?fmt=json` | Export history as JSON (`md` is also supported) |

Only predefined category and outcome values are accepted; arbitrary fields are rejected.

## Responsible use and roadmap

Use OsintX only on assets and accounts you own or have explicit permission to review. Do not collect leaked passwords, individual identifiers or other people's sensitive information, and do not put secrets in reports.

Further phases should prioritize account and authorization design, explicit evidence scope, privacy-preserving data retention, reliability and accessibility before any external integration is reconsidered. See [phase 1 review notes](docs/phase-1.md).
