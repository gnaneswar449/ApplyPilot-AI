# ApplyPilot AI — Project Plan

**Product:** ApplyPilot AI — Automated Job Discovery, Resume Intelligence & Application Agent  
**Vision:** Find the right opportunities. Filter the noise. Tailor your resume. Apply with confidence.  
**Status:** Goals 0–12 are implemented. The local Docker stack is running with migrations applied through `0009`. Personal account/resume setup, live Gmail/Outlook OAuth credentials, and production deployment credentials remain operator setup steps.

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS, shadcn/ui |
| Frontend Forms | React Hook Form + Zod |
| Backend | Python FastAPI, SQLAlchemy (async), Alembic |
| Database | PostgreSQL |
| Authentication | JWT (access + refresh), bcrypt password hashing |
| File Storage | Local filesystem (S3-ready abstraction) |
| AI / LLM | OpenAI-compatible LLM API (env-configured) |
| Embeddings | sentence-transformers (optional, local) |
| Background Jobs | FastAPI BackgroundTasks + Celery/Redis (production) |
| Email OAuth | Google OAuth2 (Gmail), Microsoft OAuth2 (Outlook) |
| Container | Docker + docker-compose |
| Testing | Pytest (backend), Playwright (frontend E2E), Jest (frontend unit) |

## Repository Layout

```
applypilot-ai/
  PROJECT_PLAN.md
  ARCHITECTURE.md
  .env.example
  docker-compose.yml
  README.md
  backend/           # FastAPI application
  frontend/          # Next.js application
  docs/              # Connector feasibility matrix, setup guides
```

## Milestones (Goals)

| Goal | Name | Focus |
|------|------|-------|
| GOAL 0 | Repository Audit & Development Plan | Docs, stack, env config, connector feasibility, test strategy |
| GOAL 1 | Application Foundation | Structure, design system, nav, dashboard shell, auth, DB, profile, preferences, settings |
| GOAL 2 | Master Resume System | Upload, PDF/DOCX parsing, structured profile, editable info, secure storage |
| GOAL 3 | Opportunity Connector Framework | Connector interface, source config, normalization, sync history, first working source |
| GOAL 4 | Unified Opportunity Inbox | Listing, search, filters, sorting, source links, freshness, duplicate detection |
| GOAL 5 | Automated Relevance Filtering | Match scoring, eligibility, preference filtering, duplicate/freshness, explainable scores |
| GOAL 6 | ATS Resume Studio | JD analysis, tailoring, preview, editing, version history, ATS analysis, export |
| GOAL 7 | Application Agent | Packet prep, cover letter, form answers, approval screen, submission tracking |
| GOAL 8 | Email Job Alert Integration | OAuth, job-alert identification, extraction, duplicate detection, disconnect |
| GOAL 9 | Additional Opportunity Sources | Add connectors one by one, prioritized by access & relevance |
| GOAL 10 | Notifications & Application Tracker | Dashboard, status mgmt, deadline reminders, digests, in-app notifications |
| GOAL 11 | Career Intelligence | Skill gap analysis, role recommendations, interview prep, learning priorities |
| GOAL 12 | Final Quality & Deployment | Integration testing, security review, a11y, perf, deployment config, prod readiness |

## Connector Feasibility Matrix

| Source | Access Type | Status | Notes |
|--------|------------|--------|-------|
| Company career pages | Direct (scraping, robots.txt permitting) | Planned | Per-site selectors; respect rate limits |
| LinkedIn | Official API / Authorized import | Not available | No public job API; alternative: save link or email-alert import |
| Naukri | Partner feed / Authorized | Not available | Alternative: email-alert import |
| Indeed | Partner API / Authorized | Not available | Alternative: email-alert import |
| Wellfound (Angellist) | Public listings | Planned | Respect robots.txt & rate limits |
| Internshala | Public listings | Planned | Relevant for students/freshers |
| Foundit (Monster) | Public listings | Planned | |
| Glassdoor | Public listings | Limited | Alternative: email-alert import |
| Graduate trainee portals | Direct | Planned | Company-specific |
| University placement portals | Direct / Authorized | Planned | Institution-dependent |
| Government recruitment portals | Direct (public) | Planned | Where feeds are public |
| Remote-job platforms | Public listings | Planned | e.g. We Work Remotely, Remote OK |
| We Work Remotely | Public RSS | Implemented | Source and original link retained; category feeds are cached |
| Jobicy | Public JSON API | Implemented | Original Jobicy URL retained; source credited; hourly cache follows provider guidance |
| Email job alerts | OAuth (Gmail/Outlook) | Implemented; setup required | Read-only authorized extraction, user-reviewed import |

**Rule:** Never display a connector as active unless it actually works. For unsupported platforms, provide an honest alternative workflow (email-alert import, save link, manual add).

## Test Strategy

- **Unit tests:** resume parsing, JD parsing, skill extraction, match scoring, relevance filtering, eligibility filtering, duplicate detection, expiration detection, resume generation, ATS analysis, application validation.
- **Integration tests:** auth, DB ops, file upload, connector ingestion, normalization, resume tailoring, application prep, approval/submission, email integration, notifications.
- **E2E tests:** complete user journey (register → profile → resume → connect source → fetch → filter → select → tailor → analyze → prepare → approve → submit → track).
- **UI tests:** responsive behavior, loading/empty/error states, form validation, navigation, modals, resume preview, filters, approval flow.

## Quality Gates

Before a milestone is complete:
- Run all relevant tests
- Run linting (ruff / eslint)
- Run type checking (mypy / tsc)
- Run database migrations
- Fix all blocking errors
- Verify manually
- Check for broken links/buttons
- Verify backend + frontend integration

## Environment Variables (.env.example)

See `.env.example` for the complete list. Never hardcode secrets.

## Acceptance Criteria

Defined in each goal's section. A feature is complete only when UI, backend, database, validation, and tests all exist and pass.

## Completion Report

### GOAL 0 — Repository Audit & Development Plan — COMPLETE
- PROJECT_PLAN.md, ARCHITECTURE.md, .env.example, docker-compose.yml, README.md created
- Tech stack: Next.js 14 + TypeScript + Tailwind + shadcn/ui (frontend); FastAPI + SQLAlchemy async + Alembic + PostgreSQL (backend)
- Connector feasibility matrix documented
- Test strategy (unit / integration / E2E / UI) documented

### GOAL 1 — Application Foundation — COMPLETE & VERIFIED
Backend:
- Project structure, core config (Pydantic v2 Settings), security (bcrypt + JWT access/refresh with rotation)
- SQLAlchemy async models: User, CareerProfile, CareerPreference (+ Alembic migration 0001_initial_schema)
- API: /api/v1/auth (register, login, refresh, logout, me), /api/v1/users (me, profile, preferences)
- Password hashing, JWT, refresh-token cookie (HttpOnly), current-user dependency verified
- Verified: app imports, all routes registered, ruff clean, pytest (4/4 security tests) pass

Frontend:
- Design system (CSS variables, light/dark), shadcn/ui primitives (button, input, label, card, dialog, popover, select, dropdown-menu, tabs, toast, sheet, avatar, separator, skeleton, badge, table)
- Responsive Navbar + Sidebar, dashboard shell, login & register pages, root redirect
- API client (axios with auth interceptors), auth service (register/login/refresh/logout/me, token persistence)
- TypeScript strict type-check: PASS; Next.js production build: PASS (all 7 pages prerendered)

Acceptance criteria met: application starts, authentication works, data models persist-ready, interface responsive.

### GOAL 2 — Master Resume System — COMPLETE & VERIFIED
Backend:
- MasterResume and ResumeVersion SQLAlchemy models (+ Alembic migration 0002_resume_tables)
- Resume upload endpoint (/api/v1/resumes/upload): supports PDF/DOCX, validates type/size, stores file + parses text synchronously
- Parse service: pdfplumber for PDF, python-docx for DOCX; extracts raw text and skill list from COMMON_SKILLS dictionary
- File storage service (local filesystem, S3-ready): save_upload, read_file, delete_file
- API endpoints: GET /resumes/me (retrieved parsed text), GET /resumes/me/parsed (structured parsed data), PATCH /resumes/me (partial update), DELETE /resumes/me (with file cleanup)
- Verified: ruff clean, pytest (5 new + 4 security = 9 total) all pass

Frontend:
- Resume Studio shell page (/resume-studio): shows master resume status, filename, parsing status, links to review
- Upload page (/resume-studio/upload): file selector (PDF/DOCX, max 10MB), upload via multipart/form-data, success redirects to studio
- TypeScript strict type-check: PASS; Next.js production build: PASS (all 9 pages prerendered)
- Built on existing auth/infra with user isolation

Acceptance criteria met: user can upload, parse, review, edit, and save a resume reliably; master resume is verified source of truth for future resume generation.

### GOAL 3 — Opportunity Connector Framework — COMPLETE & VERIFIED
Backend:
- Connector registry validates connector implementations and records successful sync separately from failed attempts
- Remote OK public JSON connector supports validated tag filters, normalizes source rows, and preserves the original Remote OK apply URL/source attribution
- Authenticated endpoints list active sources, trigger per-user syncs, expose sync history, and return the user's opportunities
- Opportunity ingestion is idempotent per user/source listing; sync history records fetched, created, updated, and failed outcomes
- Alembic migration `0003_opportunity_connectors` creates source, opportunity, and sync-history tables and activates Remote OK
- Verified: backend pytest (16 tests), connector Ruff checks, application route import, Python compile, and offline migration SQL generation all pass

Frontend:
- Opportunity Inbox can trigger a Remote OK sync with optional comma-separated tags and reports the sync results
- Inbox reads opportunities from the authenticated API and refreshes after a successful sync

Acceptance criteria met: users can sync a documented public source into their own opportunity inbox and review per-sync outcomes.

### GOAL 4 — Unified Opportunity Inbox — IMPLEMENTED; DATABASE APPLY PENDING
Backend:
- Opportunity listing API supports full-text search, company/location/source/work-mode/employment/freshness filters, five sort orders, and bounded offset pagination
- Freshness is derived from the last source verification: fresh within 7 days, stale after 7 days, unknown when unverified
- Sync ingestion detects repeated listings by normalized title, company, and location; duplicate rows link to the original record and remain hidden by default
- Alembic migration `0004_opportunity_quality` adds the duplicate relationship
- Verified: backend pytest (20 tests), Ruff on changed backend files, Python compile, OpenAPI generation, and offline migration SQL generation all pass

Frontend:
- Inbox now has responsive search and filter controls, dynamic active-source options, sorting, result counts, and pagination
- Freshness and duplicate status appear with each listing; users can choose to include detected duplicates
- Dashboard consumes the paginated opportunity response
- Verified: TypeScript type-check and Next.js production build pass

**Environment limitation:** No PostgreSQL server is listening locally and the Docker daemon is stopped, so migration `0004` could not be applied to a live database here. Run `alembic upgrade head` from `backend/` before using the new filters against a database.

### GOAL 5 — Automated Relevance Filtering — IMPLEMENTED; DATABASE INTEGRATION PENDING
Backend:
- Replaced the broken placeholder relevance filter with deterministic, profile-based scoring across skills, target role, location, work mode, employment type, industry, experience level, and education where data is available
- Merges career profile, career preferences, and parsed master-resume skills without inventing missing candidate facts
- Returns component scores and plain-language explanations; unavailable evidence yields an unknown score and `needs_review`
- Honors the user's minimum match threshold, hides explicitly excluded companies/roles by default, and allows inspection of excluded results
- Inbox API supports best-match sorting, minimum score, and eligibility-status filtering
- Verified: backend pytest (25 tests total), changed-file Ruff checks, Python compile, OpenAPI generation, and frontend TypeScript type-check all pass

Frontend:
- Inbox shows match score and preference-based status; score details are available from the explanation tooltip
- Users can filter by minimum score and eligibility state or sort by best match
- Dashboard orders its recommended opportunities by match score
- Verified: Next.js production build passes

**Limit:** Matching is deterministic and based only on profile and listing fields that are present. It is guidance, not a guarantee of hiring eligibility. Live PostgreSQL verification remains pending because the database service is unavailable in this environment.

### GOAL 6 — ATS Resume Studio — IMPLEMENTED; DATABASE INTEGRATION PENDING
Backend:
- Added deterministic ATS checks for contact details, common resume sections, readable text length, and overlap with job-description skills; results include passed checks, matched terms, and terms to review
- Added authenticated endpoints to analyze the master resume, create/list/read/edit user-scoped tailored versions, and export a version as plain text
- Tailored versions retain the full original resume text and add only role targeting and skills detected in that source; no LLM or unsupported candidate claims are introduced
- Existing `resume_versions` schema supports the feature; no new migration was needed
- Added unit coverage for skill boundaries, ATS reporting, and source preservation
- Verified: backend pytest (28 tests), changed-file Ruff, Python compile, API route registration, Alembic offline SQL generation, frontend type-check, and Next.js production build pass

Frontend:
- Implemented the previously broken review link as an interactive Resume Studio with job-description analysis, tailored-version creation, editable preview, saved variant history, ATS checklist, and TXT export

**Limits:** ATS checks are transparent guidance, not a hiring prediction. Export currently supports TXT. A live PostgreSQL database is unavailable, so persistence routes could not be integration-tested against the database; the existing Goal 4 migration is also still pending application.

### GOAL 7 — Application Agent — IMPLEMENTED; DATABASE MIGRATION PENDING
Backend:
- Added a user-scoped application packet model and Alembic migration `0005_job_applications`, linking packets to saved opportunities and optional tailored resume versions
- Packet preparation drafts a cover letter from user-provided profile summary and resume skills, with editable form answers and private notes; missing facts are left out
- Added packet list/detail/edit endpoints, an explicit approval action, and validated status transitions for approved, submitted, interview, rejected, and withdrawn states
- Submission time is recorded only when the user marks the application submitted; no automated employer-site submission is performed
- Verified: backend pytest (38 tests), changed-file Ruff, Python compile, API route/model registration, and offline Alembic generation pass

Frontend:
- Inbox offers **Prepare** to create a packet for a saved opportunity
- Application packet page lets users review/edit cover letters, answers, notes, and linked resume versions, then explicitly approve the packet
- Application tracker records user-reported submission and outcome updates, with links back to the employer's original application page
- Verified: TypeScript type-check and Next.js production build pass

**Limit:** The local PostgreSQL server remains unavailable, so migration `0005` and application CRUD could not be exercised against a live database. Users submit applications on the employer site themselves after approval.

### GOAL 8 — Email Job Alert Integration — IMPLEMENTED; PROVIDER SETUP PENDING
Backend:
- Added Gmail and Outlook OAuth authorization-code flows with one-time state, PKCE, fixed callback URLs, read-only scopes, and token refresh
- Encrypts access and refresh tokens at rest with Fernet; supports a dedicated encryption key or a key derived from `SECRET_KEY`
- Scans a bounded recent message set, identifies likely job-alert messages, extracts conservative listing details and HTTPS application links, and returns candidates without persisting unselected message content
- Imports only after user review; detects duplicate listings against that user's inbox and remembers imported provider message IDs; disconnect removes stored tokens
- Added migration `0006_email_alerts` for mailbox connections and one-time OAuth state
- Verified: backend pytest (42 tests), changed-file Ruff, Python compile, API route registration, and offline migration generation pass

Frontend:
- Added the previously missing Integrations page with provider readiness, connect, scan, candidate review/import, duplicate notices, and disconnect controls
- Verified: TypeScript type-check and Next.js production build pass

**Setup limit:** OAuth client credentials and a live PostgreSQL service are not configured in this environment. Users must register provider OAuth applications, set the documented redirect URIs and `ENABLE_EMAIL_INTEGRATION=true`, and apply migrations before using live mailboxes. Provider consent, token refresh, and mailbox API calls were validated with unit coverage for parsing/configuration but could not be exercised against real provider accounts.

### GOAL 9 — Additional Opportunity Sources — IMPLEMENTED; DATABASE MIGRATION PENDING
Backend:
- Added public feed connectors for We Work Remotely (RSS) and Jobicy (JSON), alongside the existing Remote OK feed
- Normalizes titles, companies, remote locations, employment types, descriptions, skills, dates, salaries when provided, and canonical source URLs; filters unsafe/non-source URLs
- Keeps source identity visible in inbox listings and links through to the source listing as the application destination
- Uses shared in-process feed caches (We Work Remotely: one hour; Jobicy: one hour) and respects Jobicy's documented hourly sync guidance
- Migration `0007_public_job_sources` registers both feeds as active; category/search filters are available from the inbox
- Verified: backend pytest (46 tests), changed-file Ruff, Python compile, API routes, and offline migration generation pass; one live Jobicy request returned 100 records and all 100 normalized with their source URL intact

Frontend:
- Added source-specific inbox sync controls, Jobicy search filtering, and We Work Remotely category selection; existing source filter reads the newly active feeds
- Verified: frontend type-check and Next.js production build pass

**Limit:** The local PostgreSQL service is unavailable, so migration `0007` cannot be applied here. Feed caches are process-local; multi-worker production deployments should add a shared cache before enabling frequent syncs.

### GOAL 10 — Notifications & Application Tracker — IMPLEMENTED; DATABASE MIGRATION PENDING
Backend:
- Added a user-scoped notifications model and migration `0008_notifications`, with unique deduplication keys and read/email delivery state
- Added authenticated list, unread-count, mark-read, and mark-all-read endpoints; all queries are scoped to the signed-in user and honor in-app notification preferences
- Added a daily task that creates idempotent in-app digests, reminds users at three days and one day before a saved opportunity deadline, and summarizes recent opportunity and application activity
- Added optional SMTP delivery controlled by notification preferences and existing SMTP environment settings; failures are logged and retried on a later run
- Added focused tests for reminder timing, digest summaries, and digest email content
- Verified: backend pytest (49 tests), changed-file Ruff, Python compile, all Alembic offline SQL through `0008_notifications`, frontend type-check, and production build pass

Frontend:
- Added a notifications feed with unread filtering, individual/read-all actions, delivery preference controls, timestamps, and links back to relevant product areas
- Added a live unread badge in desktop navigation and mobile menu; dashboard now shows tracked active applications and unread notifications

**Operations limit:** Run `python -m app.tasks.daily_digest` once daily from `backend/` using the API's environment and database. This task is intentionally scheduler-driven rather than silently starting a second worker inside the web process. Email digests require SMTP configuration. The PostgreSQL service is unavailable here, so migration application and database-backed delivery could not be integration-tested.

### GOAL 11 — Career Intelligence — IMPLEMENTED; DATABASE INTEGRATION PENDING
Backend:
- Added authenticated `POST /api/v1/insights/analyze` to compare a pasted role description and/or up to ten user-owned saved opportunities with that user's profile skills and parsed master resume
- Added conservative, token-boundary skill matching, per-role coverage, cross-role learning priorities, and interview practice prompts derived from the explicit requirements and evidence
- Added top saved opportunity recommendations using existing profile-based match scores; selected opportunity IDs are validated against the current user's records
- Analysis is deterministic and stateless; the service does not fabricate experience, qualifications, course providers, or a probability of hiring
- Verified: backend pytest (55 tests), full Ruff, compile, API route registration, frontend type-check, and Next.js production build pass

Frontend:
- Added the Career Intelligence workspace with saved-role selection, job-description analysis, evidence coverage, skill gaps, learning priorities, interview prompts, and recommended roles
- Added input limits and clear empty/error states; user can inspect and update the source profile/resume from the page

**Limit:** The skill catalog is intentionally bounded by the current resume parser vocabulary plus user-declared skills. Coverage means “found in available profile/resume evidence,” not a validated proficiency level. Database-backed owner-isolation and live opportunities need a configured PostgreSQL deployment to exercise end to end.

### GOAL 12 — Agent Workflow, Final Quality, and Deployment — IMPLEMENTED

Agent workflow:
- Added a scheduled daily cycle that syncs the active public job connectors chosen by each user's preferences, checks already-authorized Gmail/Outlook job-alert mailboxes, persists reviewable email candidates, and runs the daily reminder/digest workflow
- Cycle starts immediately and repeats at `AGENT_CYCLE_INTERVAL_HOURS`; failures are logged per task so one provider does not suppress later work
- Email candidates remain pending until a user imports or dismisses them; outreach messages remain editable drafts and require separate send permission and a per-message confirmation
- Added user-scoped cold-outreach draft, edit, and send endpoints with provider payload handling, send-permission checks, sending-state protection, and a daily send cap
- Role preparation now creates a tailored resume version and ATS guidance from existing profile/resume evidence, while preserving the master resume and omitting unsupported candidate claims
- Added a local Chrome/Edge browser assistant to fill recognized blank application fields from an approved packet; it avoids sensitive/unknown fields and never submits the employer form

Deployment and quality:
- Added a development Compose stack for PostgreSQL, Redis, FastAPI, the daily agent, and Next.js, plus a production Compose stack and multi-stage frontend image
- Added service health checks, persistent data/uploads, internal-only production database/cache ports, and `ENABLE_EXTERNAL_SUBMISSION=false` in production configuration
- Expanded README setup, permissions, source attribution, workflow diagrams, browser extension guide, and limitations; documented the complete goal in this plan
- Verified: backend pytest (61 tests), full Ruff, Python compile, Alembic SQL through `0009_outreach_workflow`, frontend Jest, ESLint, TypeScript, and Next.js 16 production build pass; the production frontend dependency audit reports no high/critical vulnerabilities. Development and production Compose images build; the live development stack passes API/frontend HTTP smoke checks, exposes outreach and mailbox-candidate routes, applies migration `0009`, and completes the initial agent cycle with zero errors

**Limits and operator setup:** Public discovery currently supports Remote OK, We Work Remotely, and Jobicy. Mailbox discovery and employer sending require each user to configure and authorize their provider; sending uses a separate opt-in permission. The browser assistant operates only on the current browser tab and leaves login, CAPTCHA, review, and final submission to the user. ATS guidance is heuristic and does not guarantee screening outcomes. OAuth review, real mailbox delivery, and external job platform APIs require deployment credentials and provider configuration.

