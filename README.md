# EXP 11 IP Incubation Platform

A working Part 2 Option A character-caption prototype built with React, TypeScript, Python, FastAPI, LangChain, LangGraph, and PostgreSQL. The interface, default character profile, and default captions are in English. A Simplified Chinese caption-language option remains available. The design uses rounded cards with white, dark-gray, and champagne-gold colors.

## How I Used AI

- **Tools:** Codex + GPT-6.1 Sol.
- **Prompts:** “Design Part 2 Option A with React/TypeScript, Python/FastAPI, LangChain, LangGraph, and PostgreSQL. Produce a Markdown plan covering user flows, feature scope, API contracts, database relationships, workflow states, and project structure. Explain module responsibilities, data flow, and key design trade-offs.” “Design EXP 11 IP Incubation Platform with a minimal, card-based layout, rounded cards and navigation, and a white, dark-gray, and gold palette. Use white surfaces, dark-gray text, restrained gold accents, subtle borders, and consistent spacing. Arrange character settings and the creative brief on the left, with caption and review cards on the right, using clear typography and visual hierarchy.”
- **Caught it:** The initial API configuration could not connect successfully. I proposed changes to the connection flow, which led to a dedicated Test Connection feature that checks connectivity and structured-output support before activation. This made configuration failures easier to diagnose and improved system robustness.
- **Your call:** The initial AI design kept routes in main.py and database access inside services, coupling responsibilities and making independent testing and future changes harder. I requested dedicated API and Repository layers to establish a clear API → Service → Repository structure. This made the project's architecture clearer and its responsibilities easier to understand.
- **Your part:** I wrote the requirements and review instructions, chose the stack, and directed architecture and layout revisions. Codex implemented the source code; my contribution was turning constraints and review findings into specific changes.

## Features

- An editable Oliver profile with facts, voice rules, boundaries, and creative freedom.
- Exactly three captions per request, individually reviewed against the profile. Results show Passed, Needs revision, or Unverified, with excerpts, rule IDs, and suggestions.
- Separate generation and review prompts, structured output parsing, evidence validation, format checks, bounded retries, and a 60-second workflow budget.
- Multiple OpenAI-compatible API configurations, with connection and structured-output testing before activation.
- Fernet-authenticated encryption for API keys stored in PostgreSQL. Read endpoints never return saved keys, and the browser does not persist them.
- Persistent character versions, request snapshots, captions, reviews, model configuration metadata, and usage. Restore results using the URL's `run_id`.
- Alembic migrations, Docker Compose, an optional Windows PostgreSQL helper, and backend and browser tests.
- Dedicated API, Service, and Repository layers with Service-owned transactions.

## Quick start

Requirements: Node.js 22+ and uv. uv prepares Python 3.12 using `backend/.python-version`. Exact dependencies are recorded in `frontend/package-lock.json` and `backend/uv.lock`.

Install dependencies from the project root:

```powershell
uv sync --project backend --frozen
npm ci --prefix frontend
```

### Option 1: Windows without Docker

```powershell
backend/.venv/Scripts/python.exe scripts/local_postgres.py start
powershell -ExecutionPolicy Bypass -File scripts/start-dev.ps1
```

The first run downloads isolated PostgreSQL 17.7 binaries, initializes development and test databases, generates a random database password and encryption master key, and stores them in Git-ignored `.runtime/` and `backend/.env` files. PostgreSQL listens only on `127.0.0.1:55432` and requires password authentication. An existing `backend/.env` is never overwritten; use your configured database or Option 2 in that case.

In this development environment, uv is available at `.tools/bin/uv.exe`. Use that path instead of `uv` if it is not on PATH.

For subsequent starts:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/start-dev.ps1 -LocalPostgres
```

Stop the application and local database:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/stop-dev.ps1 -LocalPostgres
```

### Option 2: Docker or an existing PostgreSQL server

1. Copy the root `.env.example` to `.env`, set `POSTGRES_PASSWORD`, and run `docker compose up -d db`. With an existing PostgreSQL server, create the application database yourself.
2. Copy `backend/.env.example` to `backend/.env` and set `DATABASE_URL`. Docker exposes PostgreSQL on `127.0.0.1:5432`. URL-encode special characters in credentials.
3. Generate an encryption master key once, and place the output in `API_CONFIG_ENCRYPTION_KEY` in `backend/.env`:

```powershell
cd backend
uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
uv run alembic upgrade head
uv run python run.py
```

Start the frontend in another terminal:

```powershell
cd frontend
npm run dev
```

Keep and back up the encryption master key. Replacing it makes existing API keys unreadable. Do not commit `.env`, `.runtime/`, or database files.

### Open and configure

- Workspace: <http://127.0.0.1:5173>
- API documentation: <http://127.0.0.1:8000/docs>
- Database readiness: `GET /api/v1/ready`

Open **API Settings**, enter a connection name, base URL, actual model ID, and API key, then choose **Save connection → Test connection → Activate**. Testing makes one real model request. A normal run usually makes two requests, with at most four including retries. Passing the test verifies basic connectivity and the selected output method, not universal provider compatibility or semantic review quality.

Enter a base URL such as `https://api.openai.com/v1`, not the full `/chat/completions` path. The model must support JSON Schema or tool-calling structured output. Try the other output method and retest if necessary. Without a valid active connection, generation is disabled; the application never fabricates model results.

Local model endpoints are denied by default. If needed, configure an exact origin allowlist in the **backend** `.env` and restart the backend:

```dotenv
MODEL_ENDPOINT_ALLOWLIST=["http://127.0.0.1:1234"]
```

Vite proxies `/api` to the backend. No model keys belong in frontend configuration. This prototype is for a single local user; shared deployment requires authentication, administrator authorization, and gateway protection.

## Project structure

This tree follows the tracked project files. `api/` and `repositories/` are intentionally collapsed, and Python package `__init__.py` files are omitted. Local secrets, runtime data, dependencies, and build outputs are excluded by `.gitignore`.

```text
backend/                                        # Python/FastAPI backend
  app/
    api/                                        # HTTP routing, middleware, and errors (collapsed)
    checks/                                     # Format and review-evidence validation
      rules.py
    core/                                       # Settings, encryption, errors, outbound policy
      config.py
      endpoint_policy.py
      errors.py
      secrets.py
    data/
      oliver.json
    db/                                         # PostgreSQL models and sessions
      models.py
      session.py
    llm/                                        # Model gateway and prompts
      model.py
      prompts.py
    repositories/                               # Database access (collapsed)
    schemas/                                    # Request and response contracts
      caption.py
      character.py
      model_config.py
      run.py
    services/                                   # Business logic and transaction ownership
      character_service.py
      health_service.py
      model_config_service.py
      run_service.py
    workflows/                                  # LangGraph workflow
      character_graph.py
    main.py                                     # Application assembly and lifecycle
  migrations/                                   # Alembic migrations
    versions/
      d22934ee9b3d_initial_character_agent_schema.py
    env.py
    script.py.mako
  tests/                                        # Backend and PostgreSQL integration tests
    conftest.py
    test_api.py
    test_graph.py
    test_model_config.py
    test_persistence.py
    test_rules.py
  .env.example
  .python-version
  alembic.ini
  pyproject.toml
  run.py                                        # Backend startup with Windows event-loop support
  uv.lock                                       # Locked Python dependencies
docs/                                           # Design and verification records
  part2-option-a-design.md
  verification.md
frontend/                                       # React/TypeScript frontend
  src/
    api/                                        # HTTP client (collapsed)
    components/                                 # Profile editor, result cards, shared UI
      CaptionCard.tsx
      CharacterProfileForm.tsx
      ui.tsx
    pages/
      ApiSettings.tsx                           # Model API settings
    styles/                                     # Design tokens and layout
      global.css
      tokens.css
    types/                                      # API types
      api.ts
    App.tsx                                     # Workspace and result restoration
    main.tsx
    vite-env.d.ts
  tests/                                        # Browser interaction tests
    studio.spec.ts
  .env.example
  index.html
  package-lock.json                             # Locked frontend dependencies
  package.json
  playwright.config.ts
  tsconfig.json
  vite.config.ts
scripts/                                        # Local database, application lifecycle, and test helpers
  local_postgres.py
  start-dev.ps1
  stop-dev.ps1
  test_backend.py
.env.example
.gitignore
compose.yaml                                    # Docker PostgreSQL configuration
notes.md                                        # Project notes
README.md
task_plan.md                                    # Implementation progress
```

The backend follows **API → Service → Repository → SQLAlchemy/PostgreSQL**. API modules handle HTTP routing, validation boundaries, and error translation. Services own business decisions, model calls, and transactions. Repositories share the supplied `AsyncSession`, execute queries and writes, and flush without opening sessions or committing transactions.

Repositories can participate in one transaction, preserving atomic character-version/run creation, configuration activation, and caption/review storage. Model requests run outside database transactions. Each run freezes its model configuration; later configuration changes affect only new runs. API keys stay out of Graph State.

The desktop layout uses the available viewport height with scrolling inside content regions. Mobile maintenance is currently deferred. The generation-in-progress panel is 400px high.

## Verification

Run logic, protocol, and request-validation tests without a database; persistence tests explicitly skip when `TEST_DATABASE_URL` is absent:

```powershell
cd backend
uv run pytest -q
uv run ruff check app tests migrations run.py
uv run alembic check
```

`alembic check` requires a migrated PostgreSQL database. Full integration tests require a disposable database whose name ends in `_test`; fixtures clear its business tables. Never point tests at data you need to keep.

The Windows helper creates `oliver_test`. Run the full backend suite from the project root:

```powershell
backend/.venv/Scripts/python.exe scripts/test_backend.py
```

For another PostgreSQL server, create a separate test database and set `TEST_DATABASE_URL` before running the same helper.

```powershell
cd frontend
npm run build
npm run format:check
npx playwright install chromium
npm run test:e2e -- --project=desktop
```

Tests cover fake-model workflow behavior, real HTTP OpenAI-compatible protocol handling with local response fixtures, PostgreSQL integration, and Playwright UI interactions with API fixtures. Earlier browser runs covered desktop and mobile; current maintenance targets desktop. Screenshots are stored under Git-ignored `.runtime/screenshots/`. Fixtures do not establish real-model accuracy; evaluate semantic behavior after connecting your own provider.

## Current limitations

- No model credentials are bundled. The recorded automated checks do not establish paid-provider semantic quality.
- History browsing, automatic rewriting, manual-edit re-review, SSE, accounts, credits, image generation, and social publishing are not implemented.
- Interrupted synchronous runs may leave `running` records. The UI reports that completion is unconfirmed; there is no checkpoint recovery or automatic pass.
- Profile changes are versioned when a run starts. Unsaved profile edits are lost on refresh.
- Voice judgments are subjective. A passed review does not replace human approval before publishing. Token usage comes from provider metadata; missing usage is not estimated.
- Outbound requests disable environment proxies and redirects and validate actual destination IPs. The adapter uses isolated httpx/httpcore internal pool interfaces; rerun protocol tests when upgrading dependencies.
- Only Part 2 Option A is implemented. Part 1 answers and the complete interview submission package are outside this implementation scope.
