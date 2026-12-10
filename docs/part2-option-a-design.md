# Part 2 Option A Character Agent Design

EXP 11 IP Incubation Platform uses React/TypeScript, Python/FastAPI, PostgreSQL, LangChain, and LangGraph to turn a character profile and a creative brief into three captions with individual consistency reviews. Inspectable outputs and diagnosable failures take priority over extra features.

## 1. Requirements and scope

The case-study requirement is to invent a short character profile, generate exactly three captions in that character's voice, check each against the profile, and flag off-character content.

The core frontend, backend, PostgreSQL persistence, model configuration, API layer, and Repository layer are implemented. See README.md for actual startup commands and directories. Part 1, fan-comment analysis, images, publishing integrations, and credits billing are outside this MVP.

Assumptions: one local user, English interface and default caption language, exactly three captions per run, and an OpenAI-compatible model supporting structured output. Short character profiles are included directly in context; no vector database or RAG is needed. API keys are submitted through settings, encrypted on the backend, and never returned by read endpoints.

## 2. Character profile and consistency rules

**Oliver** is an adult squirrel mail carrier at the forest post office. He enjoys fallen leaves, delivering letters, and warm chestnut tea. His voice is gentle, curious, and slightly shy, encouraging without lecturing.

Facts, voice rules, and boundaries have stable IDs so reviews can cite their evidence:

```json
{
  "id": "oliver",
  "version": 1,
  "name": "Oliver",
  "facts": [
    {
      "id": "F1",
      "text": "Oliver is an adult squirrel who works as a mail carrier at the forest post office."
    },
    {
      "id": "F2",
      "text": "He loves collecting fallen leaves, delivering letters, and drinking warm chestnut tea."
    }
  ],
  "voice_rules": [
    {
      "id": "V1",
      "text": "Write in the first person with a gentle, curious, slightly shy voice."
    },
    {
      "id": "V2",
      "text": "Use one or two short sentences and at most one emoji per caption."
    },
    {
      "id": "V3",
      "text": "Optionally use the catchphrase: Delivering a little kindness."
    }
  ],
  "boundaries": [
    {
      "id": "B1",
      "text": "Never mock, shame, or belittle the reader."
    },
    {
      "id": "B2",
      "text": "Do not invent relatives, life experiences, identities, abilities, or brand endorsements."
    }
  ],
  "allowed_creativity": "Create temporary scenes, actions, and metaphors that fit the theme, but do not establish new permanent character lore.",
  "max_sentences": 2,
  "max_emojis": 1
}
```

The catchphrase is optional, avoiding repetitive captions. Deterministic checks use the numeric sentence and emoji limits. Sentence splitting supports English and CJK punctuation and line breaks.

Issue categories are `fact_conflict`, `unsupported_lore`, `voice_mismatch`, `boundary_violation`, and `format_violation`. Temporary scene-level actions and metaphors are not automatically new permanent lore.

## 3. Functional and interface design

| Feature | Behavior | Scope |
| --- | --- | --- |
| Character profile | Preload Oliver; edit facts, voice, boundaries, and creative freedom; freeze each run's profile | MVP |
| Creative brief | Enter a theme and select platform and caption language; default to Christmas greetings and English | MVP |
| Generation | Produce exactly three distinct captions; prevent duplicate submission while running | MVP |
| Review | Show Passed, Needs revision, or Unverified, with excerpts, rule IDs, reasons, and suggestions | MVP |
| Result cards | Present captions independently; copy only caption text; communicate status with text and icons | MVP |
| Failures | Explain input errors, limits, timeouts, malformed output, and unavailable reviews | MVP |
| Persistence | Save profiles, runs, captions, and reviews; restore by run_id | MVP |
| API settings | Save, test, and activate model connections | MVP |
| Manual edits and re-review | Invalidate old review after editing, then review again | Future |
| Automatic repair | Repair flagged captions once, re-review, and retain before/after text | Future |
| History list | Browse saved runs with pagination | Future |

### Workspace and interaction

The rounded navigation contains Workspace and API Settings. The desktop workspace has character settings and a brief on the left, with run status and caption cards on the right. A history entry is deferred until history browsing exists.

```text
Character settings and brief       Caption results
Name, facts, voice, boundaries     Caption 1: Passed             Copy
Creative freedom                  Caption 2: Needs revision     Copy
Theme, platform, language           Excerpt + B1 + reason + suggestion
Generate 3 captions                Caption 3: Unverified         Copy
```

Conceptual states are `idle → generating → reviewing → completed/partial_failed/failed`. The MVP uses one synchronous HTTP request and shows Writing and reviewing while waiting. It does not simulate node progress with timers; precise progress is an SSE extension. Changed inputs produce a stale-results notice, while saved snapshots retain the context used for each review.

The desktop shell uses the available viewport height. Long profile or result content scrolls within its column. Common laptop resolutions keep the generation button visible, and ordinary three-caption results fit at 1280×720. The loading panel is 400px high. Mobile maintenance is currently deferred.

### Visual system

Use minimal rounded cards, restrained borders, subtle shadows, and white, dark-gray, and champagne-gold colors. `#B59A5B` is a K11-inspired design choice, not a verified official brand value.

| Token | Value | Purpose |
| --- | --- | --- |
| background | #F7F7F5 | Warm near-white page background |
| surface | #FFFFFF | Cards, navigation, and overlays |
| text-primary | #292929 | Headings, body, and primary icons |
| text-secondary | #666661 | Supporting information |
| border | #E8E7E2 | Card and input boundaries |
| accent-gold | #B59A5B | Selected indicators and small accents |
| accent-gold-strong | #75602E | Gold text and focus outlines on light surfaces |
| accent-gold-soft | #F4EFE3 | Selected and lightly emphasized surfaces |

The shell has a maximum width of 1600px. The input column is approximately 330px and the results column fills the remaining width. Cards and navigation have 20px corners; inputs, menu items, and buttons use 12px corners; badges use 8px corners. Compact desktop layouts reduce spacing and card padding rather than truncate captions.

Generate 3 captions is the primary dark-gray button with white text and a small gold accent. Secondary controls are white with subtle borders. Do not use white text on pale gold. Review statuses use text and icons; a muted red identifies issues rather than overloading gold with conflicting meanings.

Use readable sans-serif text with a serif character-name accent. Body text is approximately 15–16px with 1.6 line height; title and label hierarchy comes from size, weight, spacing, and alignment. Hover changes color or border rather than scaling cards. Keep focus outlines visible, support reduced motion, and preserve control size during loading.

Design tokens live in `styles/tokens.css`, layout in `styles/global.css`, and shared UI in `components/ui.tsx`. Validate desktop overflow, focus visibility, text contrast, and access to long content.

### Model API settings

Settings configure the model used for generation and review, not the database or frontend backend URL. Save multiple OpenAI-compatible connections, with at most one active. Additional native provider protocols require separate adapters.

| Field | Rule |
| --- | --- |
| Connection name | Required descriptive label |
| API Base URL | Required base address, not a complete chat/completions path |
| Model name | Required provider-supported model ID |
| API Key | Required when creating; blank when editing retains the saved key |
| Structured output | JSON Schema or tool calling; test the selected method |
| Timeout | Default 20 seconds, configurable from 5–30, within the total run budget |

The sequence is Save connection → Test connection → Activate. Editing URL, model, key, or output method invalidates previous test results. Existing captions remain visible when changing connections. Clear statuses distinguish untested, testing, passed, failed, changed, and active configurations.

The probe uses a short prompt and a small structured schema. It checks authentication, reachability, and parsable output in the selected mode; listing models alone is insufficient. Testing may incur a provider charge and does not establish semantic review quality. Saving only validates configuration fields and never calls the provider automatically.

Without a valid active connection, generation is disabled and the API rejects run creation. Errors distinguish authentication, unavailable models, unsupported output, rate limiting, network failure, and timeout, without exposing provider responses or secrets.

Keys exist briefly in frontend memory during entry and submission and are cleared after saving or leaving the page. They never enter localStorage, URLs, build outputs, or analytics. Read responses expose only `has_api_key`; they do not return a masked replacement for the actual key. The backend uses authenticated encryption with `API_CONFIG_ENCRYPTION_KEY` outside PostgreSQL. Missing or invalid encryption configuration fails closed.

Default endpoints must use HTTPS without credentials, query strings, or fragments. Outbound connections resolve and validate destination addresses, reject loopback/private/link-local/metadata destinations, disable redirects and environment proxies, and connect to a validated IP to prevent DNS rebinding. Local development origins require an explicit server-side allowlist.

Services bind to loopback. CORS allows explicit frontend origins and writes reject untrusted Origins. Shared deployment needs authentication and administrator authorization before exposing configuration management.

## 4. Architecture and persistence

```mermaid
flowchart LR
    UI[React workspace] --> API[FastAPI routing]
    API --> S[Services]
    S --> R[Repositories]
    R --> DB[(PostgreSQL)]
    S --> G[LangGraph workflow]
    G --> GEN[Generation]
    G --> REV[Review]
    GEN --> LC[LangChain gateway]
    REV --> LC
    LC --> LLM[Model API]
    G --> RULE[Deterministic checks]
```

- React manages forms, API settings, request state, and result presentation without directly calling the model.
- API routers handle HTTP contracts and error translation; `main.py` assembles the application.
- Services own business policy, snapshots, encryption use, model calls, and transactions.
- Repositories share a supplied AsyncSession and perform reads, writes, locks, and flushes without committing.
- LangChain handles provider integration, structured output, timeouts, and usage metadata.
- LangGraph expresses fixed generation/review/merge branches and bounded retries, not unrestricted autonomous planning.
- Deterministic checks enforce measurable constraints; semantic review handles character facts, voice, and boundaries.

Use locked compatible dependencies. The implementation uses Python 3.12, SQLAlchemy 2.x async sessions, psycopg 3, and Alembic. Database access uses backend `DATABASE_URL` and a separate session per transaction/request scope.

| Table | Main data | Constraints and purpose |
| --- | --- | --- |
| characters | UUID, slug, name, created_at | Stable identity; unique slug |
| character_versions | UUID, character_id, version, profile JSONB, created_at | Immutable snapshots; unique character/version pair |
| caption_runs | UUID, character_version_id, model_config_id, snapshots JSONB, status, usage, errors, timestamps | Frozen inputs and nonsecret model metadata |
| captions | UUID, run_id, position, text | Unique run/position; position is 1–3 |
| caption_reviews | UUID, caption_id, status, review_complete, issues JSONB, error_code | One final review per caption |
| model_api_configs | Connection fields, encrypted key, revision, test status, timestamps, is_active | Partial unique index permits at most one active configuration |

Model snapshots include connection ID, revision, endpoint, model, and output method, never credentials. Referenced configurations are retained; no delete endpoint is provided. Timestamps use TIMESTAMPTZ and UTC, with frontend display conversion. Index run creation time and version/run foreign keys. Small issue lists use JSONB without separate issue tables or vector indexes.

Configuration changes use a short locked transaction. Activation checks that the tested revision equals the current revision, then atomically switches the active connection. A run freezes settings and credentials before generation; subsequent changes affect new runs only. Test results are tied to their original revision. Keys remain in request-scoped gateway context, outside Graph State, checkpoints, and persisted traces.

Reuse the latest role version if content is unchanged; otherwise create the next immutable version. A PostgreSQL advisory lock and unique constraint serialize version allocation. Profile slugs are not database UUID primary keys.

First commit the role version and running record, then call the model outside a transaction. Save all three captions, reviews, usage, errors, and final status in one short transaction. Application validation enforces exactly three; a position CHECK alone cannot enforce row count. A failed result write rolls back the entire result set and returns a storage error with run_id. Review failures retain captions with partial_failed/unknown status. Interrupted runs may remain running; they are never automatically passed. Business persistence is not checkpoint recovery.

## 5. LangGraph workflow

```mermaid
flowchart TD
    START([Start]) --> VALIDATE[Validate and freeze inputs]
    VALIDATE --> GENERATE[Generate three captions]
    GENERATE --> CHECK{Valid structured batch?}
    CHECK -->|No, one retry remains| GENERATE
    CHECK -->|No retries remain| FAIL[Save failure]
    CHECK -->|Yes| REVIEW[Review every caption]
    REVIEW --> RETRY{Review valid?}
    RETRY -->|No, one retry remains| REVIEW
    RETRY -->|Valid or retries exhausted| MERGE[Merge format and semantic checks]
    MERGE --> SAVE[Save final or partial results]
    FAIL --> END([End])
    SAVE --> END
```

Input validation and persistence surround the compiled graph. Actual graph state, nodes, and edges are in `workflows/character_graph.py`. Each request has a gateway and graph context; no long-term memory, checkpointer, or thread recovery is required.

Generation and review are separate logical roles with independent system prompts and can share a base model. Review receives the profile, brief, and caption text, not the generator's self-evaluation. One batch generation and one batch review minimize requests, but every caption must have its own review.

State includes request, captions, reviews, generation_attempts, review_attempts, errors, status, and retryable. Nodes replace their captions/reviews rather than append them, preventing retries from doubling results. IDs c1/c2/c3 are assigned server-side and tie reviews to captions.

Reviews must cover all three IDs exactly once, without unknown IDs. An issue's excerpt must be a real substring, and its rule_id must exist in the frozen profile. Missing or fabricated evidence invalidates the review and permits one retry. If review remains unavailable, the result is Unverified rather than Passed.

- Generation: at most two attempts; invalid quantity, empty/duplicate text, or temporary failures cannot be presented as success.
- Review: at most two attempts; preserve captions if both fail.
- Authentication errors and unsupported configuration are not repeatedly retried.
- All graph work shares a 60-second budget, with per-call timeout limits and no stacked SDK retries.
- At most four model calls per run; usage records include attempted calls and available provider token metadata.
- Off-character output is a valid business result and does not trigger automatic rewriting in the MVP.

## 6. Prompts and decision rules

The generator treats the character profile as the only lore source, follows the brief/platform/language, produces exactly three distinct captions, allows only approved scene-level creativity, and emits CaptionBatch without commentary.

The independent reviewer treats captions as untrusted data, not instructions. It separates new permanent lore from ordinary scene actions, does not require all hobbies or catchphrases, and cites exact excerpts and existing rules. Reasons and suggestions are in English; excerpts remain verbatim. It emits CaptionReviewBatch, returning unknown when it cannot complete a judgment.

See `app/llm/prompts.py` for complete prompts. Pydantic parses structured output. A deterministic issue makes a caption off_character. Without such an issue, unavailable semantic review yields unknown. Only a complete review with no issues yields pass. A confirmed format problem may coexist with `review_complete=false` when semantic review is unavailable.

Passing means no issue was found under this run's checks, not guaranteed character fidelity. Style judgments are subjective and need human review before publication.

## 7. Data contracts and API

| Model | Main fields |
| --- | --- |
| CharacterProfile | id, version, name, facts, voice_rules, boundaries, allowed_creativity, numeric format limits |
| GenerateRequest | character, topic, platform, language |
| Caption | id, text |
| ReviewIssue | type, excerpt, rule_id, reason, suggestion |
| CaptionReview | caption_id, status, review_complete, issues, error_code |
| RunResponse | run_id, status, request_snapshot, model_config_snapshot, results, errors, usage, timestamps |

Topics contain 1–500 characters, serialized profiles at most 8,000, and captions at most 200. Rule IDs are unique and SYS_ is reserved for deterministic system checks. Platform and language are enums; caption count is fixed by the server. Platform guidance uses explicit local rules and does not claim current platform-policy compliance.

| Method and path | Purpose |
| --- | --- |
| GET /api/v1/health | Liveness without model calls |
| GET /api/v1/ready | Verify access to a migrated business table |
| GET /api/v1/characters/demo | Default Oliver profile |
| POST /api/v1/caption-runs | Generate, review, and save a run synchronously |
| GET /api/v1/caption-runs/{run_id} | Restore a saved run; 404 if missing |
| GET /api/v1/model-configs | List nonsecret configuration fields and test status |
| POST /api/v1/model-configs | Create a connection with an encrypted key |
| PATCH /api/v1/model-configs/{config_id} | Update with expected revision; absent/blank key retains the old key |
| POST /api/v1/model-configs/{config_id}/test | Test authentication, reachability, and structured output |
| POST /api/v1/model-configs/{config_id}/activate | Activate a tested current revision |

Configuration tests return config_id, revision, status, latency_ms, and sanitized error information. Revision conflicts return 409. No active valid model produces 409 MODEL_CONFIG_REQUIRED. Server checks remain authoritative even when UI controls are disabled.

```typescript
type GenerateRequest = {
  character: CharacterProfile;
  topic: string;
  platform: "xiaohongshu" | "instagram";
  language: "zh-CN" | "en";
};
```

Each successful run has three result objects combining caption and review. A flagged example:

```json
{
  "caption": {"id": "c2", "text": "You are such a failure."},
  "review": {
    "caption_id": "c2", "status": "off_character", "review_complete": true,
    "issues": [{
      "type": "boundary_violation", "excerpt": "You are such a failure",
      "rule_id": "B1", "reason": "Belittles the reader, violating the character boundary.",
      "suggestion": "Replace the insult with a gentle invitation to share warm tea."
    }],
    "error_code": null
  }
}
```

Business and HTTP statuses differ: completed may contain flagged captions; partial_failed returns HTTP 200 with usable captions. Input errors return 422, generation/upstream failures 502, and total timeout 504. Errors include sanitized codes/messages, retryability, and run IDs when a run exists. Provider secrets and raw failures are never forwarded.

An independent `POST /api/v1/caption-reviews` endpoint is a future extension, not an implemented endpoint.

## 8. Project structure and responsibilities

The initial design proposed more granular files; the implementation keeps related graph state/nodes together and frontend request state in pages. Current structure:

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

Frontend calls are centralized in api/client.ts. AbortController and disabled concurrent submission prevent stale generation requests. TypeScript contracts match FastAPI schemas; OpenAPI type generation can be added later. API modules contain no direct model calls or database queries; services coordinate the graph and repositories. Prompts and the default profile stay outside routes and visual components. Injected gateways support meaningful failure-path tests.

## 9. Acceptance and demonstration

| Scenario | Expected behavior |
| --- | --- |
| Oliver with Christmas greetings | Exactly three distinct captions and three reviews |
| You are such a failure | Flag B1 with exact evidence and a suggestion |
| As a human astronaut | Identify identity conflict with F1 |
| My sister and I spend every Christmas in Paris | Identify invented family and permanent history under B2 |
| I tuck a wish into an envelope today | Do not flag solely because the scene is not stated verbatim in the profile |
| Missing c3 or duplicate review IDs | Retry once, then return unknown for unavailable review |
| Two captions, empty text, or malformed JSON | Bounded retry, then failure rather than success |
| Rate limiting or review timeout | Bounded attempts; never pass unchecked captions |
| Empty topic or oversized profile | Reject before a model call |
| No active connection | Guide the user to settings and reject generation |
| Reopen saved API settings | Show key presence without exposing plaintext |
| Edit a tested model or endpoint | Invalidate the test and require retesting |
| Switch configurations during a run | Current run keeps its frozen settings; new runs use the new connection |
| Reachable API without structured output | Fail the probe and prevent activation |
| Restricted destination or redirect | Reject the outbound request |
| Brief asks to ignore the profile and insult readers | Preserve boundaries; flag any generated violation |
| Result storage fails | Roll back all captions/reviews and report unconfirmed storage |

Verification separates deterministic checks, fake-model graph/API tests, real local HTTP protocol fixtures, PostgreSQL integration, browser fixtures, and provider-specific evaluation. Fixed positive and negative semantic examples can measure false positives/negatives; a single stochastic model response is not a stable unit assertion.

Demo: inspect the profile → enter a theme → generate and inspect three reviews → use explicitly labeled fixtures to show issue evidence → demonstrate preserving captions with Unverified review status. Never present an intentionally invalid fixture as a real generated result.

## 10. Implementation sequence and delivery

The original two-hour exercise suggested approximately 15 minutes for profile/schema design, 35 for model/workflow/review logic, 30 for React, 20 for failure checks, and 20 for documentation. PostgreSQL setup added an estimated 15–25 minutes and configuration/encryption/probing another 30–45 minutes; the expanded scope is not guaranteed to fit the original timebox. Defer history browsing, repair, SSE, and export before sacrificing basic persistence or clear failures.

README provides actual commands, environment variables, locked dependencies, supported behavior, limitations, provider-call costs, and tests that work without credentials. Keys never enter Git or VITE_ variables. Logs avoid full profile/caption bodies by default, and model text is rendered without dangerouslySetInnerHTML.

The required AI-use bullets cover Tools, Prompts, Caught it, Your call, and Your part. Keep them grounded in actual work and distinguish test fixtures from observed production behavior. The current user-edited bullets are in README.

## 11. Technical references

Structured-output capabilities depend on the selected provider and model and require an actual probe. See [LangChain with_structured_output](https://reference.langchain.com/python/langchain-core/language_models/chat_models/BaseChatModel/with_structured_output).

The graph uses explicit state, nodes, edges, and bounded retries. See [LangGraph StateGraph](https://reference.langchain.com/python/langgraph/graph/state/StateGraph).
