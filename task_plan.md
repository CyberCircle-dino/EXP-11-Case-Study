# Implementation plan

- [x] Inspect requirements and environment; no project AGENTS.md was found.
- [x] Implement FastAPI, PostgreSQL models, and explicit migrations.
- [x] Implement encrypted API settings and the LangGraph workflow.
- [x] Implement the React workspace and configuration page.
- [x] Lock dependencies and run backend, database, build, and browser checks.
- [x] Document startup, shutdown, limitations, and AI use.
- [x] Translate the interface and adopt EXP 11 branding.
- [x] Compact the desktop layout; defer mobile maintenance.
- [x] Introduce CharacterRepository, ModelConfigRepository, and RunRepository.
- [x] Extract API routing, error handlers, and request middleware.
- [x] Translate remaining project-owned Chinese text and test fixtures into English.
- [x] Verify English-only content, 26 backend tests, two desktop browser tests, and frontend build.

## Environment and fixes

- The host default was Python 3.8. Isolated uv and Python 3.12 were installed for this project.
- Docker and psql were absent from PATH; isolated PostgreSQL 17.7 binaries were used while retaining Compose support.
- The PostgreSQL npm package required an explicit binary-package version rather than a plain 17 tag.
- Model SDK compatibility was locked to OpenAI 2, langchain-openai 1.1, and httpx 0.28.
- pytest required an explicit project search path.
- Windows psycopg async access required a Selector event loop rather than Proactor.
- Playwright JSON imports and ambiguous locators were corrected. The language selector uses its combobox role.
- Windows PowerShell 5 readiness checking required UseBasicParsing.
- API refactoring preserved the nine-path HTTP contract; Repository refactoring preserved transaction behavior.

## Current status

The application has been implemented and started locally. See README.md and docs/verification.md. Provider-specific semantic evaluation is separate from fixture-based automated checks.
