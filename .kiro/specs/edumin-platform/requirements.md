# Edumin Platform — Requirements

## Overview
Edumin is an adaptive educational intelligence platform — an infrastructure product (API + dashboard) for coaching institutes, schools, and edtech developers to evaluate conceptual understanding and automatically adapt curriculum when students struggle.

## Functional Requirements

### REQ-1: Multi-Tenant Foundation
- The system shall support multiple tenants (schools, coaching institutes, developers) with complete data isolation
- Each tenant shall have a unique API key stored as a bcrypt hash
- Users shall authenticate via JWT tokens with refresh token support
- All endpoints except /health and /auth/token shall require authentication

### REQ-2: File Upload & Processing
- The system shall accept syllabus file uploads (PDF, DOCX, TXT)
- Uploaded files shall be stored in MinIO (S3-compatible object storage)
- File processing shall be queued as Celery background tasks
- Upload status shall be trackable via API

### REQ-3: Curriculum Engine
- The system shall extract topics, subtopics, and learning objectives from uploaded content using LLM (Claude/GPT-4o)
- The system shall identify prerequisite relationships between topics with no circular dependencies
- Topics shall be stored with vector embeddings (384-dimensional) for semantic search
- The system shall build a directed acyclic graph of topic prerequisites

### REQ-4: Evaluation Engine
- The system shall evaluate student explanations using the Feynman technique (explain in simple terms)
- The system shall compute semantic similarity between student explanations and reference concepts
- The system shall detect learning friction from interaction signals (retries, pauses, backspaces, revision count, time on topic)
- The system shall compute a composite confidence score: semantic×0.40 + test×0.30 + consistency×0.20 + (1-friction)×0.10
- Every evaluation result shall include a human-readable reasoning field

### REQ-5: Adaptation Engine
- The system shall simplify curriculum content through exactly 4 controlled stages in strict order
- Stage 1: Easier language + relatable examples
- Stage 2: Child-friendly, analogy-driven explanation
- Stage 3: Decompose into subtopics; explain prerequisites first
- Stage 4: Rebuild original concept from smaller parts
- The system shall reuse previously approved simplifications when cosine similarity > 0.85
- Tenants with approval_required=True shall require subject expert approval before content is marked reusable
- Every simplification version shall store a diff_from_original for audit trail

### REQ-6: Developer Platform
- The system shall expose all functionality via a versioned REST API (/api/v1/)
- The system shall enforce rate limiting per API key
- The system shall track usage (requests/day per endpoint per tenant)
- The system shall log every AI decision with: input, output, model used, timestamp
- The system shall support webhooks for events: friction_detected, simplification_approved

### REQ-7: Observability
- The system shall expose a /health endpoint returning service + DB + Redis status
- All endpoints shall emit OpenTelemetry traces and metrics
- Errors shall be tracked via Sentry

## Non-Functional Requirements

### NFR-1: Performance
- API responses shall complete within 500ms for non-AI endpoints
- AI-powered endpoints shall respond within 30 seconds (async via Celery for long operations)

### NFR-2: Security
- No PII (emails, student answers) shall be logged in plaintext
- Student data shall be isolated per tenant — cross-tenant queries are forbidden
- API keys shall be stored as bcrypt hashes, never in plaintext

### NFR-3: Data Integrity
- All tables shall use UUID v4 primary keys
- All tables shall support soft deletes via deleted_at column
- All foreign keys shall specify explicit ondelete behavior

### NFR-4: Modularity
- Each engine (curriculum, evaluation, adaptation) shall be independently instantiable and testable
- No engine shall import from another engine
- Services shall mediate between engines

### NFR-5: Code Quality
- Backend: 80%+ test coverage on all services
- Frontend: 80%+ test coverage
- All Python code formatted with Black (line-length=100) and checked with ruff + mypy strict
- All TypeScript code follows Airbnb style guide with ESLint + Prettier
