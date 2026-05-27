# Edumin Platform — Design

## Architecture Overview

Edumin follows a layered architecture:
- **API Layer** (FastAPI endpoints) — validates input, delegates to services
- **Service Layer** — business logic, orchestrates engines and data access
- **Engine Layer** — AI/ML logic (curriculum, evaluation, adaptation)
- **Data Layer** — PostgreSQL (pgvector), Redis, MinIO, OpenSearch

## Repository Structure

```
edumin/
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/   # FastAPI route handlers
│   │   ├── core/               # Config, DB, Auth, Observability
│   │   ├── models/             # SQLAlchemy ORM models
│   │   ├── schemas/            # Pydantic request/response schemas
│   │   ├── services/           # Business logic layer
│   │   ├── engines/            # AI/ML engines
│   │   │   ├── curriculum/
│   │   │   ├── evaluation/
│   │   │   └── adaptation/
│   │   ├── workers/            # Celery tasks
│   │   └── main.py
│   ├── migrations/             # Alembic migrations
│   └── tests/
├── frontend/
│   └── src/
│       ├── components/         # React components by domain
│       ├── pages/              # Page-level components
│       ├── hooks/              # Custom React hooks
│       ├── store/              # Zustand global state
│       ├── api/                # Axios API client layer
│       └── types/              # TypeScript interfaces
└── infra/
    ├── docker/                 # Dockerfiles + docker-compose
    └── github/workflows/       # CI/CD pipelines
```

## Database Schema

### Group 1 — Curriculum Data
- **tenants**: id (UUID PK), name, type, api_key_hash, approval_required, created_at, deleted_at
- **users**: id, tenant_id (FK→tenants), email, hashed_password, role, created_at, deleted_at
- **syllabi**: id, tenant_id, title, subject, grade_level, status, created_at, deleted_at
- **topics**: id, syllabus_id, parent_id (self-ref), title, difficulty_level, learning_objectives (JSONB), embedding (vector(384)), created_at, deleted_at
- **topic_prerequisites**: topic_id, prerequisite_id (composite PK)

### Group 2 — Content Data
- **content_files**: id, syllabus_id, tenant_id, original_filename, storage_key, content_type, processing_status, created_at, deleted_at
- **content_chunks**: id, file_id, topic_id, chunk_text, chunk_index, embedding (vector(384)), created_at

### Group 3 — Student Data
- **students**: id, tenant_id, external_id, created_at, deleted_at
- **evaluation_sessions**: id, student_id, topic_id, feynman_response, interaction_signals (JSONB), status, created_at, deleted_at
  - interaction_signals: `{ retries, pauses_ms[], backspace_count, revision_count, time_on_topic_seconds }`

### Group 4 — Evaluation Data
- **confidence_scores**: id, session_id, topic_id, student_id, semantic_score, test_score, consistency_score, friction_score, composite_score, reasoning, created_at
- **friction_events**: id, session_id, topic_id, student_id, friction_score, affected_subtopics (JSONB), reasoning, recommended_stage, created_at

### Group 5 — Adaptation Data
- **simplification_versions**: id, topic_id, stage (1–4), simplified_content, generated_by, approval_status, approved_by, is_reusable, reuse_count, diff_from_original (JSONB), created_at, deleted_at

## API Design

### Authentication
- `POST /api/v1/auth/token` — login, returns JWT access + refresh tokens
- `POST /api/v1/auth/refresh` — refresh access token

### Tenants
- `POST /api/v1/tenants/` — create tenant
- `GET /api/v1/tenants/{id}` — get tenant
- `PATCH /api/v1/tenants/{id}` — update tenant

### Upload
- `POST /api/v1/upload/` — upload syllabus file
- `GET /api/v1/upload/{file_id}/status` — check processing status

### Curriculum
- `GET /api/v1/curriculum/syllabi/` — list syllabi
- `GET /api/v1/curriculum/syllabi/{id}/topics` — get topic graph
- `GET /api/v1/curriculum/topics/{id}` — get topic detail

### Evaluation
- `POST /api/v1/evaluation/sessions/` — create evaluation session
- `POST /api/v1/evaluation/sessions/{id}/evaluate` — submit Feynman response
- `GET /api/v1/evaluation/sessions/{id}/results` — get evaluation results

### Adaptation
- `POST /api/v1/adaptation/simplify` — trigger simplification for a topic
- `GET /api/v1/adaptation/versions/{topic_id}` — list simplification versions
- `POST /api/v1/adaptation/versions/{id}/approve` — approve a version
- `POST /api/v1/adaptation/versions/{id}/reject` — reject a version

## Engine Design

### Curriculum Engine
1. **TopicExtractor**: LLM call → structured topic list with deduplication
2. **PrerequisiteMapper**: LLM call → prerequisite graph with cycle detection
3. **GraphBuilder**: Stores topics + embeddings in PostgreSQL/pgvector

### Evaluation Engine
1. **SemanticScorer**: sentence-transformers cosine similarity → 0.0–1.0
2. **FeynmanEvaluator**: LLM assessment → understands_core, missing_points, friction_indicators
3. **FrictionDetector**: LLM + interaction signals → friction_score, affected_subtopics, reasoning, recommended_stage
4. **ConfidenceCalculator**: Weighted composite score with breakdown

### Adaptation Engine (LangGraph)
```
State: AdaptationState (typed dataclass)
Graph: stage_1 → stage_2 → stage_3 → stage_4
Each node: generates simplified content, stores SimplificationVersion
```

## Frontend Architecture

### State Management
- **React Query**: All server state (API data fetching/mutations)
- **Zustand**: Global client state (auth token, tenant info)
- **useState**: Local UI state (modals, form state)

### Component Hierarchy
```
App
├── LoginPage
└── AuthenticatedLayout (Sidebar + Header)
    ├── DashboardPage
    ├── CurriculumPage
    │   ├── SyllabusUploadCard
    │   ├── TopicGraph (react-force-graph)
    │   └── TopicDetailPanel
    ├── EvaluationPage
    │   ├── FeynmanInputPanel
    │   ├── ConfidenceGauge
    │   └── FrictionReport
    ├── AdaptationPage
    │   ├── StageTimeline
    │   ├── SimplificationViewer
    │   └── ApprovalPanel
    └── SettingsPage
```

## Infrastructure

### Docker Compose Services
- **postgres** (ankane/pgvector): port 5432
- **redis** (redis:7-alpine): port 6379
- **opensearch**: port 9200
- **minio**: ports 9000 (API), 9001 (console)
- **flower**: port 5555 (Celery monitor)

### CI/CD (GitHub Actions)
- **backend-ci**: lint → typecheck → test (≥80% coverage) → docker build
- **frontend-ci**: lint → format check → typecheck → test (≥80% coverage) → vite build
