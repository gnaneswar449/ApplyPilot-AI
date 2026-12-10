<div align="center">

# ApplyPilot AI

### A clearer, more focused way to move your job search forward.

Discover relevant opportunities, keep your career profile organized, and bring your application workflow into one workspace.

[**Get started**](#-quick-start) · [**See what works today**](#-product-status) · [**Explore the roadmap**](#-roadmap) · [**Open the project plan**](./PROJECT_PLAN.md)

<br />

[![Next.js](https://img.shields.io/badge/Next.js-14-111827?logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/Data-PostgreSQL-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Dev-Docker-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)

</div>

---

## On this page

<p align="center">
  <a href="#-product-status">Product status</a> ·
  <a href="#-how-it-fits-together">Architecture</a> ·
  <a href="#-quick-start">Quick start</a> ·
  <a href="#-developer-workflow">Developer workflow</a> ·
  <a href="#-roadmap">Roadmap</a> ·
  <a href="#-security-and-privacy">Security</a>
</p>

## ✨ Product status

ApplyPilot AI is under active, milestone-based development. **Goals 5–11 are implemented in code; live database integration and provider setup still need to be completed in an environment with PostgreSQL and configured credentials.** Goal 12 covers deployment and end-to-end readiness.

| Capability | Status | What you can do |
| --- | :---: | --- |
| Account and career profile | ✅ Ready | Register and sign in; profile and preference APIs are available |
| Master resume intake | ✅ Ready | Upload a PDF or DOCX and extract text and basic skills |
| Remote OK discovery | ✅ Ready | Sync public remote roles, optionally filtered by tags |
| Opportunity inbox | ✅ MVP | Search, filter, sort, and page through collected jobs |
| Freshness and duplicate handling | ✅ Ready | See when a job was last verified; duplicates are hidden by default |
| Explainable job matching | ✅ MVP | Profile-based scores and reasons; confirm requirements on the original listing |
| Resume Studio | ✅ MVP | Analyze a job description, tailor a source-preserving resume version, review ATS guidance, and export TXT |
| Application packets and tracker | ✅ MVP | Prepare, edit, explicitly approve, then manually track the application and outcomes |
| Job alert email import | ✅ Ready to configure | Connect Gmail or Outlook with read-only OAuth and review matches before import |
| Public job sources | ✅ Ready | Sync Remote OK, We Work Remotely, and Jobicy with original listing attribution |
| Notifications and daily digest | ✅ Implemented | Review in-app deadline reminders and digests; optional email needs SMTP and a daily scheduler |
| Career Intelligence | ✅ MVP | Compare role requirements with profile/resume evidence, prioritize skills, and practice generated interview prompts |

> **Source and match transparency:** Public sources remain attributed and listings link back to their original pages. Match scores use only available profile and listing data; they do not guarantee hiring eligibility. Email providers are accessed only after user authorization, and imported matches require user review.

## 🧭 How it fits together

```mermaid
flowchart LR
    Person[Job seeker] --> Web[ApplyPilot web app]
    Web -->|Authenticated API requests| API[FastAPI]
    API --> DB[(PostgreSQL)]
    API --> Files[Private resume files]
    API -->|Attributed public feeds| Sources[Remote OK · WWR · Jobicy]
    Sources -->|Normalized listings| API
    Scheduler[Daily task runner] --> API
    API --> Notify[In-app and optional SMTP digest]
    API -->|Per-user inbox and sync history| Web
```

### Built with

| Area | Tools |
| --- | --- |
| Web app | Next.js 14 App Router, React, TypeScript, Tailwind CSS |
| API | Python 3.11+, FastAPI, Pydantic |
| Data | PostgreSQL, SQLAlchemy async, Alembic migrations |
| Identity | JWT access and refresh tokens, bcrypt password hashing |
| Resume files | Local development storage, organized by user |
| Local services | Docker Compose, PostgreSQL, Redis |

## 🚀 Quick start

### Option A — Docker Compose

**Requirements:** Docker Desktop with Compose enabled.

<details>
<summary><strong>Show setup steps</strong></summary>

1. Clone the repository and enter it:

   ```bash
   git clone https://github.com/gnaneswar449/ApplyPilot-AI.git
   cd ApplyPilot-AI
   ```

2. Create your local environment file:

   ```bash
   cp .env.example .env
   ```

   In `.env`, set a strong `SECRET_KEY` and update `POSTGRES_PASSWORD`. For Docker Compose, set the database host to the Compose service name:

   ```dotenv
   DATABASE_URL=postgresql+asyncpg://applypilot:your-password@postgres:5432/applypilot
   POSTGRES_PASSWORD=your-password
   ```

3. Build and start the services:

   ```bash
   docker compose up --build
   ```

4. Open the app and API:

   | Service | Address |
   | --- | --- |
   | ApplyPilot | [http://localhost:3000](http://localhost:3000) |
   | API documentation | [http://localhost:8000/docs](http://localhost:8000/docs) |
   | Health check | [http://localhost:8000/health](http://localhost:8000/health) |

</details>

### Option B — Run services locally

**Requirements:** Python 3.11+, Node.js 18+, npm, and a running PostgreSQL instance. Redis is included in the stack for future background work; the current connector sync is request-driven.

<details>
<summary><strong>Show backend and frontend setup</strong></summary>

#### Backend

```bash
cd backend
python -m venv .venv
```

Activate the environment and copy the example environment file into `backend/`:

```bash
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
Copy-Item ..\.env.example .env

# macOS / Linux
source .venv/bin/activate
cp ../.env.example .env
```

Edit `backend/.env` with your local PostgreSQL credentials, then install dependencies and start the API:

```bash
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

Set `DATABASE_URL` in `backend/.env` to the connection string for your local PostgreSQL instance.

#### Frontend

In a second terminal:

```bash
cd frontend
npm ci
```

Create `frontend/.env.local` with the API address, then start Next.js:

```dotenv
NEXT_PUBLIC_API_URL=http://localhost:8000
```

```bash
npm run dev
```

</details>

### Optional Gmail and Outlook job-alert import

Email connections are disabled until explicitly configured. To enable them:

1. Register OAuth web-app credentials with [Google](https://developers.google.com/identity/protocols/oauth2/web-server) and enable the Gmail API. Register `http://localhost:8000/api/v1/integrations/email/gmail/callback` as an allowed redirect URI.
2. Register a Microsoft Entra web app with delegated `Mail.Read` and `User.Read` permissions. Register `http://localhost:8000/api/v1/integrations/email/outlook/callback` as a web redirect URI. See the [authorization-code flow](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-auth-code-flow) and [message list API](https://learn.microsoft.com/en-us/graph/api/user-list-messages?view=graph-rest-1.0).
3. Set the provider client ID and secret in `backend/.env`, set the matching redirect URI, and enable `ENABLE_EMAIL_INTEGRATION=true`. Keep provider secrets out of Git.
4. Start the backend and PostgreSQL, then apply migrations with `alembic upgrade head`. Connect the mailbox from **Integrations**.

ApplyPilot requests read-only mailbox access. It reviews recent email-alert messages, extracts possible listings, and waits for the user to approve each import. OAuth uses one-time state and PKCE; stored provider tokens are encrypted using `EMAIL_TOKEN_ENCRYPTION_KEY` or a key derived from `SECRET_KEY`. Changing `SECRET_KEY` invalidates stored encrypted tokens, so reconnect mailboxes afterward. The [Gmail message list API](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/list) is used only with the `gmail.readonly` scope.

## 🧪 Try the current workflow

1. Create an account and sign in.
2. Upload a PDF or DOCX from **Resume Studio** and confirm its parsing status.
3. Open **Opportunity Inbox** and sync Remote OK, Jobicy, or We Work Remotely. You can narrow Remote OK by tags, Jobicy by search, and We Work Remotely by category.
4. Add skills and job preferences to your profile, then sort by match score or filter by score and eligibility state.
5. Search, filter, or page through the imported listings. Use **Source** to open a job's original listing or **Prepare** to start an application packet.
6. In the application packet, review the drafted cover letter, add verified form answers, select a resume version, and explicitly approve it. Open the employer's site yourself, then mark the packet submitted and track outcomes from **Applications**.

Open **Resume Studio → Review extracted data** to analyze a job description, create a source-preserving role version, edit it, review ATS guidance, browse saved versions, and export a plain-text file. Tailoring and packet drafting are deterministic: they use facts detected in your profile and source resume and leave out missing information. Review every generated version before applying. The Remote OK sync endpoint requires an authenticated user. Each user's imported listings and sync history are stored separately.

Remote sources keep their original listing links and source labels. [We Work Remotely's public RSS feed](https://weworkremotely.com/remote-job-rss-feed) asks users to attribute its links. [Jobicy's API guidance](https://jobicy.com/jobs-rss-feed) permits job-discovery products with source credit, original listing URLs, and cached hourly syncs; ApplyPilot follows those requirements.

## 🧑‍💻 Developer workflow

The backend and frontend can be checked independently:

```bash
# Backend (from backend/ with the virtual environment active)
python -m pytest tests -q
ruff check app tests
```

```bash
# Frontend (from frontend/)
npm run type-check
npm run build
```

For migrations, run `alembic upgrade head` from `backend/` after configuring the database. The API schema is available at `/docs` while the backend is running.

### Daily notification digest

The API does not start a hidden scheduler. Run the idempotent daily task from `backend/` once per day; it creates deadline reminders and a digest for active users. SMTP delivery is enabled when `SMTP_HOST` and `SMTP_FROM` are configured, while in-app digests work without SMTP.

```bash
python -m app.tasks.daily_digest
```

For production, schedule this command with the platform's scheduler (for example, a daily cron job or Windows Task Scheduler action), using the same environment and database configuration as the API. In Docker deployments, run it as a scheduled one-shot container using the backend image.

## 🗺️ Roadmap

| Goal | Focus | State |
| --- | --- | :---: |
| 0–2 | Repository foundation, authentication, and master resume | ✅ Complete |
| 3 | Connector framework and first working source | ✅ Complete |
| 4 | Searchable, filterable opportunity inbox | ✅ Implemented; database migration pending |
| 5 | Relevance scoring and eligibility explanations | ✅ Implemented |
| 6 | ATS resume studio | ✅ Implemented |
| 7 | Application packet, approval, and tracking | ✅ Implemented |
| 8 | Email job-alert import | ✅ Implemented; OAuth setup required |
| 9 | Additional opportunity sources | ✅ Implemented |
| 10 | Notifications and application tracker | ✅ Implemented; schedule daily task for digests |
| 11 | Career intelligence | ✅ Implemented; deterministic analysis from saved evidence |
| 12 | Agent workflow, final quality, and deployment | 🔜 Next |

See [the full project plan](./PROJECT_PLAN.md) for milestone acceptance criteria and connector feasibility notes.

## 🔐 Security and privacy

- Secrets belong in local environment files. **Never commit `.env` or production credentials.**
- API routes that expose personal data require authentication and scope data to the signed-in user.
- Resume uploads are validated by file type and size, then stored in the local development storage directory.
- Keep `SECRET_KEY` and database credentials unique and strong outside local development.
- External job listings remain attributed to their source and link to the original listing.

## 📁 Repository map

```text
.
├── backend/
│   ├── app/api/          # FastAPI routes
│   ├── app/models/       # SQLAlchemy data models
│   ├── app/services/     # Resume parsing and source connectors
│   ├── app/db/alembic/   # Database migrations
│   └── tests/            # Backend tests
├── frontend/
│   ├── app/              # Next.js pages
│   ├── components/       # Shared UI and layout
│   └── lib/              # API client and authentication helpers
├── docker-compose.yml
├── PROJECT_PLAN.md
└── README.md
```

## 📄 License

Private / internal use. No license is granted by this repository.

<div align="center">

<sub>Built to make the job search feel a little more manageable.</sub>

<br />

<a href="#applypilot-ai">Back to top ↑</a>

</div>
