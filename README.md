# Edumin

**Adaptive Educational Intelligence Platform**

Edumin is an infrastructure product — an API + dashboard — for coaching institutes, schools, and edtech developers to evaluate conceptual understanding and automatically adapt curriculum when students struggle. It uses the Feynman technique to assess learning and a four-stage simplification pipeline to respond when friction is detected.

---

## Architecture Overview

Edumin is organized into five modules:

| Module | Responsibility |
|---|---|
| **Foundation** | Multi-tenant auth, JWT, API key management, observability |
| **Curriculum Engine** | LLM-powered topic extraction, prerequisite graph, vector embeddings |
| **Evaluation Engine** | Feynman-technique scoring, friction detection, composite confidence score |
| **Adaptation Engine** | Four-stage content simplification via LangGraph, approval workflow |
| **Developer Platform** | Versioned REST API, rate limiting, usage tracking, webhooks |

The system follows a layered architecture: API → Service → Engine → Data.

```
edumin/
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/   # FastAPI route handlers
│   │   ├── core/               # Config, DB, Auth, Observability
│   │   ├── models/             # SQLAlchemy ORM models
│   │   ├── schemas/            # Pydantic request/response schemas
│   │   ├── services/           # Business logic layer
│   │   ├── engines/            # AI/ML engines (curriculum, evaluation, adaptation)
│   │   └── workers/            # Celery background tasks
│   ├── migrations/             # Alembic migrations
│   └── tests/
├── frontend/
│   └── src/
│       ├── components/         # React components by domain
│       ├── pages/
│       ├── hooks/
│       ├── store/              # Zustand global state
│       └── api/                # Axios API client
└── infra/
    ├── docker/
    └── github/workflows/
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Celery |
| **Frontend** | React 18, TypeScript, Vite, Zustand, React Query |
| **Databases** | PostgreSQL 16 + pgvector, Redis 7, MinIO (S3), OpenSearch |
| **AI / NLP** | Claude / GPT-4o (LLM), sentence-transformers (embeddings), LangGraph |
| **DevOps** | Docker Compose, GitHub Actions, OpenTelemetry, Sentry, Flower |

---

## Quick Start (Docker Compose)

**Prerequisites:** Docker 24+ and Docker Compose v2.

```bash
# 1. Clone the repository
git clone https://github.com/your-org/edumin.git
cd edumin

# 2. Copy environment template
cp .env.example .env
# Edit .env and fill in your API keys and secrets

# 3. Start all services
docker compose up -d

# 4. Run database migrations
docker compose exec backend alembic upgrade head

# 5. Verify the API is running
curl http://localhost:8000/health
```

Services started by Docker Compose:

| Service | URL |
|---|---|
| Backend API | http://localhost:8000 |
| Frontend | http://localhost:3000 |
| PostgreSQL | localhost:5432 |
| Redis | localhost:6379 |
| MinIO Console | http://localhost:9001 |
| OpenSearch | http://localhost:9200 |
| Flower (Celery) | http://localhost:5555 |

---

## Development Setup

### Backend

```bash
cd backend

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"

# Copy environment file
cp ../.env.example .env

# Run database migrations
alembic upgrade head

# Start the development server
uvicorn app.main:app --reload --port 8000
```

Run backend tests:

```bash
pytest --cov=app --cov-report=term-missing
```

### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start the development server
npm run dev
```

Run frontend tests:

```bash
npm run test
```

---

## API Documentation

Once the backend is running, interactive API docs are available at:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

The API is versioned under `/api/v1/`. Key endpoint groups:

- `POST /api/v1/auth/token` — obtain JWT tokens
- `POST /api/v1/upload/` — upload syllabus files
- `GET /api/v1/curriculum/syllabi/{id}/topics` — retrieve topic graph
- `POST /api/v1/evaluation/sessions/{id}/evaluate` — submit Feynman response
- `POST /api/v1/adaptation/simplify` — trigger content simplification

See [`docs/api/`](docs/api/) for full endpoint reference and schema definitions.

---

## Contributing

We welcome contributions. Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
