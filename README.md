# ApplyPilot AI

Automated Job Discovery, Resume Intelligence & Application Agent.

## Vision

**Find the right opportunities. Filter the noise. Tailor your resume. Apply with confidence.**

ApplyPilot AI helps students, freshers, and professionals discover relevant job opportunities, create customized ATS-friendly resumes, and manage their applications from one centralized workspace.

## Status

Milestone-based development in progress. See [PROJECT_PLAN.md](./PROJECT_PLAN.md) for goals, acceptance criteria, and the connector feasibility matrix.

## Technology Stack

- **Frontend:** Next.js 14 (App Router), TypeScript, Tailwind CSS, shadcn/ui
- **Backend:** Python FastAPI, SQLAlchemy (async), Alembic
- **Database:** PostgreSQL
- **Auth:** JWT + bcrypt
- **AI:** OpenAI-compatible LLM API
- **Container:** Docker + docker-compose

## Quick Start

### Prerequisites

- Docker & docker-compose
- Node.js 18+ (for local frontend dev)
- Python 3.11+ (for local backend dev)

### Using Docker (recommended)

```bash
# 1. Clone / open this folder
cd applypilot-ai

# 2. Copy environment config and edit values
cp .env.example .env
# Edit .env with your API keys, DB credentials, OAuth secrets, etc.

# 3. Start all services
docker-compose up --build

# 4. Access the application
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# API docs: http://localhost:8000/docs
```

### Local Development (without Docker)

#### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate      # Windows
# or
source venv/bin/activate   # macOS/Linux

cp ../.env.example .env
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

#### Frontend

```bash
cd frontend
cp ../.env.example .env.local  # adjust as needed
npm install
npm run dev
```

## Project Structure

```
backend/   # FastAPI application
frontend/  # Next.js application
docs/      # Connector feasibility matrix, setup guides
```

## Key Features (Planned / In Progress)

1. User authentication & career profile
2. Master resume upload & parsing (PDF/DOCX)
3. Automated opportunity discovery (connectors)
4. Unified opportunity inbox with search & filters
5. Intelligent relevance filtering & explainable matching
6. ATS resume studio (tailoring, preview, export)
7. Application agent (packet prep, approval, submission)
8. Email job-alert integration (OAuth)
9. Application tracker & notifications
10. Career intelligence (skill gaps, interview prep)

## Security

- All secrets via environment variables (`.env`, never committed)
- User data isolated per account
- OAuth tokens encrypted at rest
- Least-privilege email scopes

## Testing

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

## License

Private / Internal use.
