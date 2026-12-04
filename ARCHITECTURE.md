# ApplyPilot AI — Architecture

## System Overview

ApplyPilot AI is a full-stack SaaS platform with a clear separation of concerns:

- **Frontend (Next.js):** UI, client-side state, resume preview, forms, navigation
- **Backend (FastAPI):** Business logic, API, auth, matching, resume tailoring, connectors
- **Database (PostgreSQL):** Persistent storage with user isolation
- **File Storage:** Secure resume storage (local dev, S3-ready production)
- **AI Layer:** LLM for resume tailoring & explanations; deterministic scoring for matching

## Data Flow

1. User registers → JWT issued → profile & preferences created
2. User uploads master resume → text extracted → career profile populated → stored securely
3. User connects opportunity sources / email → connectors fetch → opportunities normalized & stored
4. Matching engine scores each opportunity vs. user profile → ranked in unified inbox
5. User selects opportunity → tailored resume generated → ATS analysis run
6. Application packet prepared → approval screen → submission (supported or external handoff)
7. Application recorded in tracker → notifications sent

## Security Model

- User isolation: every resource is scoped to `user_id`
- JWT access tokens (short-lived) + refresh tokens (longer-lived, rotatable)
- Passwords hashed with bcrypt
- OAuth tokens encrypted at rest
- Secrets via environment variables only
- File upload validation (type, size, virus-ready hook)
- Least-privilege email scopes (readonly, job-alert only)

## Directory Conventions

### Backend (`backend/app/`)
- `core/` — config, security, database session
- `api/v1/endpoints/` — route handlers (auth, users, profiles, resumes, opportunities, applications, connectors, email, notifications, insights)
- `models/` — SQLAlchemy models
- `schemas/` — Pydantic request/response schemas
- `services/` — business logic (matching, parsing, tailoring, connectors)
- `db/alembic/` — migrations
- `tests/` — unit & integration tests

### Frontend (`frontend/`)
- `app/` — Next.js App Router pages
- `components/ui/` — shadcn/ui primitives
- `components/` — feature components
- `lib/` — utilities, API client, auth helpers
- `hooks/` — React hooks
- `types/` — TypeScript types

## Authentication Flow

1. Register/Login → validate credentials → issue access + refresh JWT
2. Access token in Authorization header for API requests
3. Refresh token rotated on use; stored in HttpOnly cookie
4. Logout → revoke tokens, clear cookies

## Matching Pipeline (deterministic + LLM)

Stage 1: Basic validation (title, company, URL, expired, duplicate)
Stage 2: Career relevance (roles, skills, education, experience)
Stage 3: Eligibility (degree, experience, grad year, location, work auth) → "Needs Review" when ambiguous
Stage 4: Preferences (location, remote, employment type, salary, exclusions)
Stage 5: Authenticity & freshness (verified source, suspicious, expired)

Match score = weighted combination of skill coverage, experience, education, role, location, work mode, preference fit, freshness.

## Resume Tailoring Guardrails

- Reorder skills/projects, improve bullet clarity, align wording
- Add only keywords supported by real experience
- Never invent experience, projects, certifications, skills, dates, or achievements
- Missing required skills shown as gaps, never fabricated
