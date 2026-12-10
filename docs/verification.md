# Implementation verification record

## Backend and PostgreSQL

- `uv run ruff check app tests migrations run.py`: passed.
- `uv run python ../scripts/test_backend.py`: 26 tests passed against an isolated PostgreSQL 17.7 test database.
- `uv run alembic upgrade head`: application and test database migrations passed.
- `uv run alembic check`: no differences between ORM metadata and the migrated schema.
- `uv lock --check`: passed.

Coverage includes both structured-output HTTP modes, review evidence and rule references, exactly three captions, bounded retries, authentication failures without retry, preserving captions after review failure, profile-version isolation, frozen configuration snapshots, encryption and redaction, restricted destinations and DNS checks, and atomic result rollback.

Models in these checks are local HTTP fixtures or fake workflow gateways. No code coverage percentage or real-model review accuracy is claimed.

## Frontend

- TypeScript checking and Vite production build: passed.
- Prettier formatting check: passed.
- Earlier complete Playwright run: four tests passed across desktop and mobile.
- After desktop layout changes: two desktop tests passed; mobile maintenance is deferred.
- The recorded `npm audit --audit-level=high` run reported zero known vulnerabilities. This covers npm dependencies, not a backend dependency vulnerability audit.

UI tests use API fixtures and cover saving, testing, and activating connections; clearing submitted keys; captions and issue presentation; restoring saved runs; stale-input notices; backend errors; and horizontal overflow. Desktop layouts were inspected at 1280×720, 1366×768, 1440×900, and 1920×1080. Ordinary three-caption results fit at 1280×720; long content remains scrollable. The loading panel was subsequently set to 400px at the user's request.

## Live service smoke checks

React, FastAPI, and PostgreSQL were started together. Browser checks verified the default profile, disabled generation without an active configuration, settings navigation, and clearing an unsaved key on navigation. No browser script errors were observed. `GET /api/v1/ready` returned ready. Model credentials and fabricated run records are not bundled with the application.

Windows start and stop scripts were executed. Local ports are 5173 for the frontend, 8000 for the backend, and 55432 for the optional PostgreSQL instance. Services bind to loopback.

## Repository refactor

All 26 backend tests passed after introducing CharacterRepository, ModelConfigRepository, and RunRepository. Ruff passed and Alembic found no schema differences. Services retain transaction ownership; rollback, version-isolation, and configuration-switching checks still pass.

## API-layer refactor

All 26 backend tests passed after extracting routers, middleware, and HTTP error handlers. Ruff passed and Alembic found no schema differences. Before/after OpenAPI comparison preserved all nine paths, methods, operation IDs, parameters, request bodies, response definitions, and component schemas; only grouping tags changed.

## English-only project content

README, design documentation, verification notes, task records, and backend test fixtures were translated into English. The five user-edited AI-use bullets were preserved. The project-owned text scan found no Han characters or CJK punctuation. Sentence-splitting support for CJK punctuation remains expressed through Unicode escapes.

After translation, all 26 backend tests and two desktop browser tests passed. Ruff, frontend build, Prettier, and Alembic schema checks passed. Existing local credentials and historical database snapshots are not part of the source translation.

## Provider-specific validation

Enter your base URL, model ID, and key in API Settings, test the connection, and activate it before generating. Billing behavior, provider-specific compatibility, and semantic review quality require evaluation with that provider. Fixtures are never used as a runtime fallback.
