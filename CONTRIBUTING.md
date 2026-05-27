# Contributing to Edumin

Thanks for taking the time to contribute. This guide covers everything you need to get a pull request merged.

---

## Branch Naming

All branches must follow this convention:

| Type | Pattern | Example |
|---|---|---|
| Feature | `feature/EDU-XX-short-slug` | `feature/EDU-42-feynman-scorer` |
| Bug fix | `fix/EDU-XX-short-slug` | `fix/EDU-17-token-refresh-loop` |
| Chore / maintenance | `chore/short-slug` | `chore/update-dependencies` |

- `EDU-XX` is the Jira/Linear ticket ID.
- Use lowercase kebab-case for the slug.
- Keep slugs short and descriptive (3–5 words).

---

## Commit Messages

We follow [Conventional Commits](https://www.conventionalcommits.org/). Every commit message must have the form:

```
<type>(<scope>): <short description>

[optional body]

[optional footer: BREAKING CHANGE or ticket reference]
```

### Allowed types

| Type | When to use |
|---|---|
| `feat` | A new feature |
| `fix` | A bug fix |
| `chore` | Build process, dependency updates, tooling |
| `test` | Adding or updating tests |
| `docs` | Documentation only changes |
| `refactor` | Code change that neither fixes a bug nor adds a feature |
| `perf` | Performance improvement |
| `ci` | CI/CD pipeline changes |

### Examples

```
feat(evaluation): add friction score to composite confidence calculation

fix(auth): prevent token refresh loop on 401 responses

chore: upgrade sentence-transformers to 2.7.0

test(curriculum): add property tests for prerequisite cycle detection

docs: update API endpoint reference for /adaptation/simplify
```

---

## Pull Request Process

1. **Target branch**: all PRs must target `develop`, never `main` directly.
2. **Ticket reference**: include the ticket ID in the PR title, e.g. `[EDU-42] Add Feynman scorer`.
3. **Description**: fill in the PR template — summary of changes, how it was tested, and any follow-up work.
4. **CI must pass**: all checks (lint, typecheck, tests, build) must be green before requesting review.
5. **Review**: at least one approval from a code owner is required to merge.
6. **Squash merge**: PRs are merged with squash-and-merge to keep the history clean.

---

## Code Standards

### Python (backend)

All Python code must pass the following checks before a PR can merge:

```bash
# Format
black --line-length 100 .

# Lint
ruff check .

# Type check
mypy --strict .
```

- Line length: **100 characters** (Black default is overridden).
- Type annotations are required on all public functions and methods.
- No `# type: ignore` comments without an accompanying explanation.

### TypeScript (frontend)

All TypeScript code must pass:

```bash
# Lint
npm run lint        # ESLint (Airbnb config)

# Format check
npm run format:check  # Prettier

# Type check
npm run typecheck   # tsc --noEmit
```

- No `any` types without justification.
- Prefer named exports over default exports for components.
- Co-locate component tests with the component file (`Component.test.tsx`).

---

## Test Requirements

- **Minimum coverage: 80%** on all services and components.
- New features must ship with both unit tests and, where applicable, property-based tests.
- Bug fixes must include a regression test that would have caught the bug.
- Do not use mocks to inflate coverage — tests must validate real behavior.

Run coverage locally:

```bash
# Backend
pytest --cov=app --cov-report=term-missing --cov-fail-under=80

# Frontend
npm run test -- --coverage
```

---

## Setting Up Your Environment

See the [Development Setup](README.md#development-setup) section in the README for instructions on getting the backend and frontend running locally.

If you run into any issues, open a discussion or reach out in the project's communication channel.
