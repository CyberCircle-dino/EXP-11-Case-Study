# Project notes

## Requirements and decisions

- Source: AI Engineer Intern — Case Study.docx, Part 2 Option A. Define a character, generate exactly three social captions, and review each against the profile with off-character flags.
- The original exercise prefers a working prototype and requests a README with five AI-use bullets. Part 1 is outside the implementation scope.
- Selected stack: React/TypeScript, Python/FastAPI, LangChain, LangGraph, and PostgreSQL.
- Default character: Oliver, an adult squirrel mail carrier with a gentle, curious, slightly shy voice.
- Branding: EXP 11 IP Incubation Platform. The interface, profile, default brief, errors, and review guidance are English; default caption language is en.
- Visual direction: rounded cards and navigation; white, dark gray, and K11-inspired champagne gold (#B59A5B is a design choice, not an authenticated official brand value).
- API configuration includes base URL, model, key, output method, timeout, testing, activation, revision checks, encryption, and per-run configuration freezing.

## Implementation

- Six PostgreSQL business tables and explicit Alembic migrations.
- API → Service → Repository layers. Services own transactions; repositories share an AsyncSession and flush without committing.
- API routers are grouped into health, characters, model configurations, and caption runs. HTTP middleware and exception translation are separate modules.
- PostgreSQL and application credentials remain in ignored local files. No source files contain actual provider keys.
- Desktop shell fits the viewport and scrolls within long content regions. The generation button is visible at common laptop sizes, and three ordinary captions fit at 1280×720. Mobile maintenance is deferred.
- Loading panel height: 400px. Loading icon: 52px.

## Verification history

- 26 backend tests passed, including actual PostgreSQL transactions and local HTTP protocol fixtures.
- Four earlier browser checks covered desktop and mobile; two desktop checks passed after compact-layout work.
- Frontend build, formatting, migration consistency, and live-service smoke checks passed.
- The Repository and API refactors preserved rollback, version isolation, configuration freezing, and HTTP contracts. OpenAPI has nine paths; only API grouping tags changed.
- Tests do not establish real-model semantic accuracy. See docs/verification.md for limits.

## English-only source update

Translate project-owned documentation, test data, and messages. Preserve protocol identifiers, user-owned runtime data, secrets, dependency packages, and historical database snapshots. The five user-edited AI-use bullets in README are preserved.
