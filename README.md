<div align="center">

# ApplyPilot AI

### A clearer, more focused way to move your job search forward.

Discover relevant opportunities, keep your career profile organized, and bring your application workflow into one workspace.

[**Get started**](#-quick-start) · [**See what works today**](#-product-status) · [**Deploy on Vercel**](#-deploy-on-vercel) · [**Explore the roadmap**](#-roadmap) · [**Open the project plan**](./PROJECT_PLAN.md)

<br />

[![Next.js](https://img.shields.io/badge/Next.js-16-111827?logo=nextdotjs&logoColor=white)](https://nextjs.org/)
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
  <a href="#-deploy-on-vercel">Vercel deployment</a> ·
  <a href="#-developer-workflow">Developer workflow</a> ·
  <a href="#-roadmap">Roadmap</a> ·
  <a href="#-security-and-privacy">Security</a>
</p>

## ✨ Product status

ApplyPilot AI's core job-search workflow has been exercised locally and in production with isolated synthetic accounts. Current checks cover scanned and text PDF parsing, DOCX upload, resume tailoring, role-based career analysis, profile navigation and save, job feed sync, application preparation, and the browser form assistant. The latest backend suite passes 99 tests; frontend type-check, lint, Jest, optimized build, Docker image, and browser smoke checks pass. The web app and API are deployed on Vercel with Neon PostgreSQL and private Vercel Blob storage. Live Gmail/Outlook workflows still require OAuth credentials and each user's consent; additional job-board coverage depends on a documented, permitted connector.

| Capability | Status | What you can do |
| --- | :---: | --- |
| Account and career profile | ✅ Ready | Register and sign in; profile and preference APIs are available |
| Master resume intake | ✅ Ready | Upload a PDF or DOCX; OCR reads scanned pages before extracting skills and experience |
| Production hosting | ✅ Live | Vercel web and API use Neon and private Blob; resume-to-opportunity-to-draft flow passed in production |
| Remote OK discovery | ✅ Ready | Sync public remote roles, optionally filtered by tags |
| Opportunity inbox | ✅ MVP | Search, filter, sort, and page through collected jobs |
| Freshness and duplicate handling | ✅ Ready | See when a job was last verified; duplicates are hidden by default |
| Explainable job matching | ✅ MVP | Profile-based scores and reasons; confirm requirements on the original listing |
| Resume Studio | ✅ MVP | Analyze a job description, tailor a source-preserving resume version, review ATS guidance, and export TXT |
| Application packets and tracker | ✅ MVP | Tailor a resume, inspect ATS guidance, edit materials, then explicitly approve the packet |
| Job alert email import | ✅ Ready to configure | Connect Gmail or Outlook with read-only consent and review matches before import |
| Public job sources | ✅ Ready | Sync Remote OK, We Work Remotely, and Jobicy with original listing attribution |
| Daily discovery agent | ✅ Implemented | Docker's agent service syncs all active public sources and authorized mailbox alerts once per day |
| Employer outreach | ✅ Implemented | Draft personalized email; separate Gmail/Outlook send consent and explicit confirmation are required |
| Browser form assistant | ✅ Implemented | Local Chrome/Edge extension fills recognized blank application fields; user reviews and submits |
| Notifications and daily digest | ✅ Implemented | Review deadline reminders, new listings, application updates, and saved email alerts |
| Career Intelligence | ✅ MVP | Start with a target role or add a job post for role-specific skill evidence, concise practice tasks, and interview prompts |

> **Source and match transparency:** The agent checks the public connectors enabled in the deployment (Remote OK, We Work Remotely, and Jobicy by default) and mailboxes users authorize. Platforms without an available, permitted integration are not silently scraped. Listings retain their source and original links. Match scores use available profile/listing data and do not guarantee hiring eligibility.

## 🧭 How it fits together

```mermaid
flowchart LR
    Person[Job seeker] --> Web[ApplyPilot web app]
    Web -->|Authenticated API requests| API[FastAPI]
    API --> DB[(PostgreSQL)]
    API --> Files[Private resume files]
    API -->|Attributed public feeds| Sources[Remote OK · WWR · Jobicy]
    Sources -->|Normalized listings| API
    Scheduler[Daily discovery agent] -->|Active sources and authorized mail| DB
    API --> Notify[In-app and optional SMTP digest]
    Browser[Local browser assistant] -->|User-reviewed packet| Employer[Employer application page]
    API -->|Per-user inbox and sync history| Web
```

### Built with

| Area | Tools |
| --- | --- |
| Web app | Next.js 16 App Router, React 19, TypeScript, Tailwind CSS |
| API | Python 3.11+, FastAPI, Pydantic |
| Data | PostgreSQL, SQLAlchemy async, Alembic migrations |
| Identity | JWT access and refresh tokens, bcrypt password hashing |
| Resume files | User-scoped local files in development; private Vercel Blob in production |
| Hosting | Vercel Next.js frontend and FastAPI function; Vercel Cron for the daily cycle |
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

   In `.env`, set a strong `SECRET_KEY` and update `POSTGRES_PASSWORD`. Compose builds the internal database URL with the `postgres` service name; keep your password URL-safe or URL-encode reserved characters.

   ```dotenv
   POSTGRES_PASSWORD=your-password
   ```

3. Build and start the services, including the daily discovery agent:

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

For a production-mode Compose build, set production secrets/origins in `.env`, then run:

```bash
docker compose -f docker-compose.prod.yml up --build -d
```

Put the production services behind a TLS-terminating reverse proxy and set `BACKEND_URL`, `FRONTEND_URL`, and OAuth callback URLs to your deployed origins. The Compose production file disables external submission and does not publish PostgreSQL or Redis ports.

### ☁️ Deploy on Vercel

The repository is prepared for a split Vercel deployment. Create two Vercel projects from the same GitHub repository:

| Project | Root directory | Framework |
| --- | --- | --- |
| `applypilot-web` | `frontend` | Next.js |
| `applypilot-api` | `backend` | FastAPI / Python |

#### Recommended data and domain layout

- **Neon PostgreSQL:** user accounts, preferences, parsed resume text, opportunities, matches, application packets, and encrypted OAuth tokens. Connect it through Vercel's Neon integration. Use the pooled URL for API traffic and the direct URL for migrations.
- **Private Vercel Blob:** original PDF/DOCX files only. The private store is connected to the web project, which authorizes direct uploads and serves a small authenticated API bridge for bounded reads and deletes. The API never receives Blob credentials. Never put resume files in Git or a public bucket.
- **`www.<your-domain>`:** public product site. If there is no separate marketing site, redirect this hostname to the app. Configure the apex domain to redirect to the chosen canonical web hostname.
- **`app.<your-domain>`:** authenticated ApplyPilot interface.
- **`api.<your-domain>`:** FastAPI backend and OAuth callback receiver.

If you do not own a domain yet, use the stable Vercel production hostnames first and attach custom domains later. Keep preview deployments on separate database branches and do not register preview URLs as production OAuth callbacks.

Create a **Neon PostgreSQL** database and a **private Vercel Blob** store. Attach the Blob store to the web project: the web app issues authenticated direct-upload tokens and provides a shared-secret API bridge for user-scoped metadata, 4 MiB file ranges, and deletion. Keep `BLOB_PROXY_SECRET` identical in the web and API projects and mark it sensitive. The API has no Blob access token. Vercel's [FastAPI runtime](https://vercel.com/docs/frameworks/backend/fastapi) detects the app entry point; [`backend/vercel.json`](./backend/vercel.json) configures the protected daily agent cycle. The backend runs Alembic migrations on a production build only when `RUN_MIGRATIONS=true`. Resume uploads use Vercel's [authenticated direct-upload flow](https://vercel.com/docs/vercel-blob/client-upload) with a [private Blob store](https://vercel.com/docs/vercel-blob/private-storage).

Set these environment variables in the Vercel project settings:

| Project | Variable | Value |
| --- | --- | --- |
| `applypilot-web` | `NEXT_PUBLIC_API_URL` | The deployed API origin, for example `https://applypilot-api.vercel.app` (set for Preview and Production) |
| `applypilot-web` | `NEXT_PUBLIC_RESUME_UPLOAD_MODE` | `vercel_blob` (set for Preview and Production) |
| `applypilot-web` | `BLOB_READ_WRITE_TOKEN` | Automatically added when the private Blob store is connected |
| `applypilot-web` | `BLOB_PROXY_SECRET` | Shared sensitive secret used to authenticate API bridge requests |
| `applypilot-api` | `APP_ENV` | `production` |
| `applypilot-api` | `APP_DEBUG` | `false` |
| `applypilot-api` | `DATABASE_URL` | Neon pooled PostgreSQL URL for API runtime connections |
| `applypilot-api` | `DATABASE_URL_UNPOOLED` | Neon direct PostgreSQL URL for production Alembic migrations |
| `applypilot-api` | `SECRET_KEY` | Unique random secret of at least 32 characters |
| `applypilot-api` | `CRON_SECRET` | Unique random secret of at least 32 characters |
| `applypilot-api` | `FRONTEND_URL` | The deployed web app's HTTPS origin |
| `applypilot-api` | `CORS_ORIGIN_REGEX` | Optional regex restricted to the web project's preview hostnames |
| `applypilot-api` | `STORAGE_BACKEND` | `vercel_blob` |
| `applypilot-api` | `BLOB_PROXY_SECRET` | The same shared sensitive secret configured on the web project |
| `applypilot-api` | `MAX_UPLOAD_SIZE_MB` | `10` |
| `applypilot-api` | `RUN_MIGRATIONS` | `true` for production builds |
| `applypilot-api` | `ENABLE_EMAIL_INTEGRATION` | `false` until Gmail and Microsoft OAuth are configured |

Keep database URLs and signing secrets private; never add them to Git. Set `NEXT_PUBLIC_API_URL=https://api.<your-domain>` on the web project, and set `FRONTEND_URL=https://app.<your-domain>` plus the exact CORS origin on the API project. Register these exact production OAuth callback URLs with the providers:

| Provider | Callback URL |
| --- | --- |
| Gmail | `https://api.<your-domain>/api/v1/integrations/email/gmail/callback` |
| Microsoft Outlook | `https://api.<your-domain>/api/v1/integrations/email/outlook/callback` |

The callbacks return the user to `https://app.<your-domain>/integrations`. OAuth providers require the callback URL to match the registered URI exactly; keep localhost callbacks in a separate development OAuth app. To enable mailbox discovery, configure the provider's client ID and secret, then set `ENABLE_EMAIL_INTEGRATION=true`. Gmail and Microsoft can be configured independently; an optional `EMAIL_TOKEN_ENCRYPTION_KEY` overrides the key derived from `SECRET_KEY`. Add a narrowly scoped preview-origin regex only if preview deployments need API access. Deploy the API first, then set its origin on the web project and deploy the frontend. Vercel registers the [daily cron job](https://vercel.com/docs/cron-jobs) from the backend project's configuration. Verify `/health`, account creation, and a synthetic PDF or DOCX upload before inviting users. A Vercel deployment does not include a database or Blob store until those resources are attached.

### Option B — Run services locally

**Requirements:** Python 3.11+, Node.js 20.9+, npm, and a running PostgreSQL instance. Run the discovery cycle yourself with `python -m app.tasks.agent_cycle`; the Compose setup starts its own scheduler service.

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
npm run lint
npm test -- --runInBand
npm run build
```

For migrations, run `alembic upgrade head` from `backend/` after configuring the database. The API schema is available at `/docs` while the backend is running.

### Agent cycle and schedule

The Compose `agent` service runs the idempotent cycle immediately at startup and at the interval in `AGENT_CYCLE_INTERVAL_HOURS` (24 hours by default). It syncs all active public connectors selected by each user's source preferences, scans already-authorized Gmail/Outlook accounts when enabled, stores new mail alerts for review, then generates deadline reminders and digests. It never imports an email candidate or sends an employer email automatically. SMTP delivery of digests is optional.

```bash
python -m app.tasks.agent_cycle
```

For non-Docker deployments, schedule the same command with the platform scheduler, using the API's environment and database configuration.

### Browser-assisted application

After reviewing and approving a packet, use **Copy browser assistant packet**, open the employer application, and use the local extension in [`browser-extension/`](./browser-extension/README.md). The extension uses the active tab only, fills recognized blank fields from the copied packet, skips sensitive/unknown fields, and never submits the form. The user completes CAPTCHA/login and submits on the employer's site.

### Gmail and Outlook permissions

Mailbox discovery starts with read access. Sending permission is a separate opt-in in **Integrations** and is requested only when the user enables employer outreach. Each message is editable and sent only after explicit confirmation; the app enforces a 10-message daily limit. Google may require OAuth verification for the requested Gmail scopes; configure the callback URLs and required APIs in the provider consoles before enabling the feature.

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
| 12 | Agent workflow, final quality, and deployment | 🟡 Core workflow deployed and smoke tested; mailbox OAuth and external submission integrations still need their provider credentials and user consent |

See [the full project plan](./PROJECT_PLAN.md) for milestone acceptance criteria and connector feasibility notes.

## 🔐 Security and privacy

- Secrets belong in local environment files. **Never commit `.env` or production credentials.**
- API routes that expose personal data require authentication and scope data to the signed-in user.
- Resume uploads are validated by file type and size. Local development uses user-scoped local storage; production uses private, user-scoped Vercel Blob storage.
- Production requires unique `SECRET_KEY` and `CRON_SECRET` values, HTTPS origins, and a managed database. Keep provider credentials in Vercel's environment settings.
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
