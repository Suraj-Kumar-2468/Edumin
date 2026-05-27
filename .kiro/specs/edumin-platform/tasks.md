# Edumin Platform — Tasks

## Task List

- [x] 1. Project Scaffolding & Infrastructure
  - [x] 1.1 Create the full repository folder structure as specified
  - [x] 1.2 Create infra/docker/docker-compose.yml with all services (postgres/pgvector, redis, opensearch, minio, flower)
  - [x] 1.3 Create infra/docker/Dockerfile.backend and Dockerfile.frontend
  - [x] 1.4 Create .gitignore, README.md, and CONTRIBUTING.md
  - **Requires**: nothing

- [x] 2. Backend Foundation — Core Setup
  - [x] 2.1 Create backend/pyproject.toml with all dependencies and tool configs (black, isort, ruff, mypy)
  - [x] 2.2 Create backend/requirements.txt with all pinned dependencies
  - [x] 2.3 Create backend/app/core/config.py using pydantic-settings for all env vars
  - [x] 2.4 Create backend/app/core/database.py with async SQLAlchemy engine and session factory
  - [x] 2.5 Create backend/app/core/auth.py with JWT helpers and OAuth2PasswordBearer scheme
  - [x] 2.6 Create backend/app/core/observability.py with OpenTelemetry setup
  - [x] 2.7 Create backend/.env.example with all required environment variables
  - **Requires**: 1

- [x] 3. Database Models & Migrations
  - [x] 3.1 Create backend/app/models/models.py with all SQLAlchemy ORM models (all 5 data groups, UUID PKs, soft deletes)
  - [x] 3.2 Set up Alembic in backend/migrations/ and create initial migration
  - **Requires**: 2

- [x] 4. Pydantic Schemas
  - [x] 4.1 Create backend/app/schemas/auth.py (LoginRequest, TokenResponse, UserCreate, UserRead)
  - [x] 4.2 Create backend/app/schemas/tenant.py (TenantCreate, TenantRead, TenantUpdate)
  - [x] 4.3 Create backend/app/schemas/curriculum.py (SyllabusCreate, SyllabusRead, TopicRead, TopicGraphResponse)
  - [x] 4.4 Create backend/app/schemas/evaluation.py (SessionCreate, EvaluationRequest, ConfidenceScoreRead, FrictionEventRead)
  - [x] 4.5 Create backend/app/schemas/adaptation.py (SimplifyRequest, SimplificationVersionRead, ApprovalRequest)
  - **Requires**: 3

- [x] 5. Backend Services
  - [x] 5.1 Create backend/app/services/user_service.py (register, authenticate, get_by_id)
  - [x] 5.2 Create backend/app/services/tenant_service.py (create, get, update, generate_api_key)
  - [x] 5.3 Create backend/app/services/upload_service.py (upload to MinIO, create content_file record)
  - [x] 5.4 Create backend/app/services/curriculum_service.py (get syllabi, get topic graph, get topic detail)
  - [x] 5.5 Create backend/app/services/evaluation_service.py (create session, submit response, get results)
  - [x] 5.6 Create backend/app/services/adaptation_service.py (trigger simplification, list versions, approve/reject)
  - **Requires**: 4

- [x] 6. Celery Workers
  - [x] 6.1 Create backend/app/workers/celery_app.py with Celery configuration (Redis broker)
  - [x] 6.2 Create backend/app/workers/tasks.py with file processing task (parse → extract → map → store)
  - **Requires**: 5

- [ ] 7. API Endpoints
  - [x] 7.1 Create backend/app/api/v1/endpoints/auth.py (POST /token, POST /refresh)
  - [x] 7.2 Create backend/app/api/v1/endpoints/tenants.py (CRUD + API key generation)
  - [x] 7.3 Create backend/app/api/v1/endpoints/upload.py (POST /upload, GET /upload/{id}/status)
  - [x] 7.4 Create backend/app/api/v1/endpoints/curriculum.py (syllabi list, topic graph, topic detail)
  - [x] 7.5 Create backend/app/api/v1/endpoints/evaluation.py (session CRUD, evaluate, results)
  - [ ] 7.6 Create backend/app/api/v1/endpoints/adaptation.py (simplify, versions, approve/reject)
  - [~] 7.7 Create backend/app/api/v1/router.py aggregating all endpoint routers
  - [~] 7.8 Create backend/app/main.py with FastAPI app, middleware, /health endpoint, CORS, OTel
  - **Requires**: 6

- [ ] 8. Curriculum Engine
  - [~] 8.1 Create backend/app/engines/curriculum/topic_extractor.py (LLM-based topic extraction with chunking)
  - [~] 8.2 Create backend/app/engines/curriculum/prerequisite_mapper.py (LLM prerequisite mapping with cycle detection)
  - [~] 8.3 Create backend/app/engines/curriculum/graph_builder.py (store topics + embeddings in pgvector)
  - **Requires**: 5

- [ ] 9. Evaluation Engine
  - [~] 9.1 Create backend/app/engines/evaluation/semantic_scorer.py (sentence-transformers cosine similarity)
  - [~] 9.2 Create backend/app/engines/evaluation/feynman_evaluator.py (LLM Feynman assessment with fallback)
  - [~] 9.3 Create backend/app/engines/evaluation/friction_detector.py (LLM + interaction signals analysis)
  - [~] 9.4 Create backend/app/engines/evaluation/confidence_calculator.py (weighted composite score)
  - **Requires**: 5

- [ ] 10. Adaptation Engine
  - [~] 10.1 Create backend/app/engines/adaptation/simplifier.py (LangGraph 4-stage pipeline)
  - [~] 10.2 Create backend/app/engines/adaptation/reuse_store.py (cosine similarity reuse lookup)
  - [~] 10.3 Create backend/app/engines/adaptation/approval_router.py (tenant-based approval workflow)
  - **Requires**: 5

- [ ] 11. Backend Tests
  - [~] 11.1 Create backend/tests/unit/ tests for all services (≥80% coverage)
  - [~] 11.2 Create backend/tests/integration/ tests for key API endpoints
  - **Requires**: 7, 8, 9, 10

- [ ] 12. Frontend Foundation
  - [~] 12.1 Bootstrap Vite + React + TypeScript project in frontend/
  - [~] 12.2 Configure ESLint (.eslintrc.cjs) and Prettier (.prettierrc) as specified
  - [~] 12.3 Install and configure Tailwind CSS and shadcn/ui
  - [~] 12.4 Create frontend/src/types/index.ts with all shared TypeScript interfaces
  - [~] 12.5 Create frontend/src/api/client.ts (axios instance with auth interceptors)
  - [~] 12.6 Create frontend/src/store/authStore.ts and tenantStore.ts (Zustand)
  - [~] 12.7 Create frontend/.env.example
  - **Requires**: 1

- [ ] 13. Frontend API Layer
  - [~] 13.1 Create frontend/src/api/curriculum.ts (typed API functions for curriculum endpoints)
  - [~] 13.2 Create frontend/src/api/evaluation.ts (typed API functions for evaluation endpoints)
  - [~] 13.3 Create frontend/src/api/adaptation.ts (typed API functions for adaptation endpoints)
  - **Requires**: 12

- [ ] 14. Frontend Hooks
  - [~] 14.1 Create frontend/src/hooks/useAuth.ts (login, logout, token refresh)
  - [~] 14.2 Create frontend/src/hooks/useCurriculum.ts (React Query hooks for curriculum data)
  - [~] 14.3 Create frontend/src/hooks/useEvaluation.ts (React Query hooks for evaluation data)
  - [~] 14.4 Create frontend/src/hooks/useAdaptation.ts (React Query hooks for adaptation data)
  - **Requires**: 13

- [ ] 15. Frontend Layout Components
  - [~] 15.1 Create frontend/src/components/layout/Sidebar.tsx
  - [~] 15.2 Create frontend/src/components/layout/Header.tsx
  - [~] 15.3 Create frontend/src/components/layout/PageShell.tsx
  - **Requires**: 12

- [ ] 16. Frontend Pages — Auth & Dashboard
  - [~] 16.1 Create frontend/src/pages/LoginPage.tsx (JWT auth flow with react-hook-form)
  - [~] 16.2 Create frontend/src/pages/DashboardPage.tsx (overview stats and quick actions)
  - [~] 16.3 Create frontend/src/App.tsx with routing (react-router-dom) and auth guards
  - [~] 16.4 Create frontend/src/main.tsx entry point
  - **Requires**: 14, 15

- [ ] 17. Frontend Curriculum Module
  - [~] 17.1 Create frontend/src/components/curriculum/SyllabusUploadCard.tsx (file upload with progress)
  - [~] 17.2 Create frontend/src/components/curriculum/TopicGraph.tsx (react-force-graph prerequisite visualization)
  - [~] 17.3 Create frontend/src/components/curriculum/TopicDetailPanel.tsx (topic info, objectives, subtopics)
  - [~] 17.4 Create frontend/src/pages/CurriculumPage.tsx (compose curriculum components)
  - **Requires**: 14, 15

- [ ] 18. Frontend Evaluation Module
  - [~] 18.1 Create frontend/src/components/evaluation/FeynmanInputPanel.tsx (text area + interaction signal capture)
  - [~] 18.2 Create frontend/src/components/evaluation/ConfidenceGauge.tsx (visual score breakdown)
  - [~] 18.3 Create frontend/src/components/evaluation/FrictionReport.tsx (affected subtopics + reasoning)
  - [~] 18.4 Create frontend/src/pages/EvaluationPage.tsx (full evaluation flow per topic per student)
  - **Requires**: 14, 15

- [ ] 19. Frontend Adaptation Module
  - [~] 19.1 Create frontend/src/components/adaptation/StageTimeline.tsx (stages 1–4 with status badges)
  - [~] 19.2 Create frontend/src/components/adaptation/SimplificationViewer.tsx (side-by-side original vs simplified)
  - [~] 19.3 Create frontend/src/components/adaptation/ApprovalPanel.tsx (approve/reject with notes)
  - [~] 19.4 Create frontend/src/pages/AdaptationPage.tsx (per-topic per-student adaptation state)
  - **Requires**: 14, 15

- [ ] 20. Frontend Settings & Utilities
  - [~] 20.1 Create frontend/src/pages/SettingsPage.tsx (tenant settings, API key management)
  - [~] 20.2 Create frontend/src/utils/index.ts (shared utility functions)
  - **Requires**: 14, 15

- [ ] 21. CI/CD Pipelines
  - [~] 21.1 Create infra/github/workflows/backend-ci.yml (lint, typecheck, test, docker build)
  - [~] 21.2 Create infra/github/workflows/frontend-ci.yml (lint, format, typecheck, test, vite build)
  - **Requires**: 11, 16, 17, 18, 19, 20

- [ ] 22. Documentation
  - [~] 22.1 Create docs/adr/0001-use-pgvector-for-embeddings.md
  - [~] 22.2 Create docs/api/overview.md with API integration guide
  - **Requires**: 7
