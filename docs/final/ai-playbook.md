# AI Development Playbook — Module 4 Task Tracker

> Migrated from `docs/final/ci-workflow-design-note.md` (primary source
> for the CI-related conventions and workflow sections below), broadened
> into a full AI development guide using `CLAUDE.md`, `README.md`, and
> the actual code as supplementary sources — per the migration request.
> `CLAUDE.md` itself remains the authoritative, machine-loaded guidance
> file for Claude Code; this playbook is a broader, human-readable
> companion covering the same ground plus conventions CLAUDE.md doesn't
> spell out explicitly. See the migration report at the bottom.

## Project overview

A learning project (Module 4 Task Tracker): a REST API (FastAPI) + a
vanilla-JS Kanban frontend for tracking tasks. No database (JSON-file
persistence), no auth, no frontend build tooling, no deployment
pipeline — deliberately kept minimal. A `Dockerfile` (repo root)
provides an optional containerized run path, and
`.github/workflows/ci.yml` runs the backend test suite on every push
and pull request to `main`.

## Technology stack

- Python 3.11 (verified: `backend/venv` reports `3.11.2`)
- FastAPI 0.115.6
- Pydantic v2 (2.10.4)
- Uvicorn 0.34.0 (`uvicorn[standard]`)
- pytest 8.3.4
- httpx 0.28.1 (used via FastAPI's `TestClient` in tests only)
- python-dotenv 1.0.1 (`.env` config, see `config.py`)
- Frontend: vanilla JavaScript, single static file (`frontend/index.html`),
  no framework, no build step
- Docker: multi-stage build on `python:3.11-slim` (repo root `Dockerfile`)
- CI: GitHub Actions (`.github/workflows/ci.yml`)

## Folder structure

```
Dockerfile                    multi-stage image build (repo root)
.dockerignore                 build-context exclusions for the Dockerfile
backend/
  app/
    main.py            FastAPI app + all routes
    models.py           Pydantic request/response models
    business_rules.py   status-transition rules + overdue computation
    storage.py           JSON-file-backed persistence
    config.py             PORT / APP_ENV via .env
    data/
      tasks.json          generated at runtime, not committed
  tests/
    conftest.py           pytest fixtures (isolated temp storage)
    test_tasks.py          route tests (CRUD, status transitions, validation)
    test_overdue.py        due date + overdue filter tests
    test_comments.py       task comment tests
  requirements.txt
frontend/
  index.html               Kanban board (fetches the API directly)
docs/                        release evidence, AI review, this playbook,
                              and per-checkpoint history (final/, midcourse/)
.github/
  workflows/
    ci.yml                   pytest on push / pull_request to main
CLAUDE.md                     machine-loaded guidance for Claude Code
```

## Architecture rules

- Routes (`main.py`) stay thin: validate via the payload model, call
  `storage`, call `business_rules.to_task_out`, return. Do not put
  domain logic in a route handler.
- `business_rules.py` is the **only** module allowed to hold domain
  logic (the status-transition whitelist, `compute_overdue()`). If a
  rule about task behavior needs to live somewhere, it lives here, not
  scattered across routes or storage.
- `storage.py` is the only module that touches the JSON file or the
  in-memory `_tasks` dict directly. Routes and business rules never read
  or write `tasks.json` themselves.
- `models.py` separates request shapes from persisted/response shapes:
  `TaskCreate`/`TaskUpdate` (`extra="forbid"`) are request-only;
  `TaskResponse` is what's persisted; `TaskOut(TaskResponse)` adds
  response-only computed fields (`overdue`, `comments_count`) that are
  never written to disk.

## Coding conventions

- Google-style docstrings on every public function and route handler:
  summary line, `Args`, `Returns`, `Raises` where applicable, plus a
  `Route:`/`Example:` block for FastAPI handlers.
- Reject bad input at the validation boundary (Pydantic field
  validators raising `ValueError`), not with broad `try/except` around
  route bodies — this project has a real incident (see `mini-adr.md`)
  where a validation gap, not a missing try/except, caused a crash, and
  the fix was closing the gap, not adding a catch-all.
- A single global `Exception` handler (`main.py`) exists as a safety net
  for genuinely unexpected bugs only — it must never be relied on to
  paper over a known validation gap.
- No comments explaining *what* code does; only comments explaining a
  non-obvious *why* (a constraint, a workaround, a subtlety).

## Naming conventions

- Route handler functions are named after the HTTP verb + resource
  (`create_task`, `list_tasks`, `get_task`, `update_task`, `delete_task`,
  `add_comment`, `delete_comment`).
- Pydantic models follow a `<Noun><Verb/Role>` pattern:
  `TaskCreate`/`TaskUpdate` (requests), `TaskResponse` (persisted),
  `TaskOut` (API response, extends `TaskResponse`).
- Enums (`TaskStatus`, `TaskPriority`) use `PascalCase` member values
  matching the wire format exactly (`"ToDo"`, `"InProgress"`, `"Done"`)
  — not Python-idiomatic `SCREAMING_SNAKE` string values.
- Private helpers are prefixed with `_` (`_validate_title`, `_load_tasks`,
  `_save_tasks`, `_reset`) and are not part of any module's public
  surface for docstring/documentation purposes.

## Design principles

- No auth, no database, no deployment pipeline — unless explicitly
  asked for. This project is deliberately minimal by design, not by
  omission.
- Reject invalid input at the boundary rather than defending against it
  deeper in the call stack.
- Compute derived values (like `overdue`) fresh on every response rather
  than persisting them — avoids drift between stored and displayed
  state.
- Prefer one dedicated code path per concern over two ways to do the
  same mutation (e.g. comments are managed only through their own
  endpoints, never through a bulk field on `PATCH /tasks/{id}`) — see
  `mini-adr.md`'s comments decision for the reasoning.
- Verify, don't just assert. Across this project's history, claims about
  behavior (CI failures, Docker's non-root user, `.dockerignore`
  patterns, an internal FastAPI exception-handler precedence claim) were
  checked by actually running something, not just by reading code or
  writing a docstring. Treat this as the standard, not the exception.

## Testing requirements

- Every route/behavior change needs a corresponding test in
  `backend/tests/`; `conftest.py`'s `_reset_storage` autouse fixture
  guarantees isolation (a fresh temp JSON file, in-memory store reset
  before and after each test).
- When a bug is found and fixed, add a regression test that reproduces
  the original failure before the fix (see the null-field `PATCH` crash
  and its four field-level regression tests).
- When documentation or a docstring claims a specific behavior, confirm
  it has a test — or write one. A documentation audit on this project
  found a real, real test gap this way (`storage.update_task`'s
  empty-body no-op behavior had no test until the audit caught it).
- Manual/browser verification is acceptable and expected for anything a
  unit test can't reach (drag-and-drop, modal dismissal, loading/error
  UI states) — but should be written down (see `verification.md`), not
  just performed and forgotten.

## Documentation requirements

- `docs/final/` (and, after this migration, the top-level `docs/`
  files) is the single canonical documentation target — do not let
  `docs/midcourse/` (or any other historical snapshot) silently drift
  out of sync by editing only one copy. This already caused two real
  `CLAUDE.md` inaccuracies in this project's history.
- Mark genuinely uncertain claims with `[VERIFY]` rather than guessing —
  and resolve them by actually checking (running a command, reading an
  API response, asking the human when the answer is outside what can be
  checked), not by quietly deleting the tag.
- Keep `CLAUDE.md` and `README.md` in sync with each other and with the
  actual code — when one is rewritten, check whether the other still
  describes it accurately.

## Pull request expectations

**Not fully available** — this repo has no `CONTRIBUTING.md` or PR
template. What is confirmed:
- CI (`python -m pytest tests/ -v`) must pass.
- `main` has a required-status-check rule configured on GitHub, so a
  failing CI run does block a merge in practice.
- Beyond that, no formal PR checklist exists in the project's current
  documentation.

## Definition of Done

Inferred from the actual, demonstrated practice across this project's
history, not a separately-written policy:
- The change works when actually run, not just when it looks correct —
  demonstrated repeatedly (Docker built and curled, not just written;
  CI failure reproduced locally, not just read from a log).
- Tests exist for the new/changed behavior and pass.
- Documentation claims about the change are checked against the code
  they describe, not assumed accurate because they were just written.
- Anything genuinely uncertain is flagged (`[VERIFY]`) rather than
  silently guessed.

## Instructions for AI agents

- Read the relevant file(s) before editing them; read `CLAUDE.md` and
  `README.md` before making claims about how the project runs, tests,
  or is structured.
- Prefer verifying a claim (run the command, hit the endpoint, check
  the file) over asserting it from memory or pattern-matching on how a
  similar project usually works.
- When a task is ambiguous or the answer depends on information only
  the human has (course requirements, intended file layout, whether a
  feature is in scope), ask — don't guess and proceed on a large or
  hard-to-reverse change.
- Show diffs before applying non-trivial changes when asked to, and
  don't invent inaccuracies to fill a required section — mark it "Not
  available" instead.

## Things AI must never do

*(Direct reuse of `CLAUDE.md`'s "Do not" list.)*

- Do not add authentication.
- Do not introduce a database without asking.
- Do not add or change deployment steps without asking.
- Do not make major UI changes without asking.
- Do not change public response shapes without explicit approval.
- Do not remove tests to make CI pass.
- Do not run destructive shell commands without explicit confirmation.
- Do not use "always allow" for shell permissions.

## Preferred development workflow

*(Reused and lightly generalized from `ci-workflow-design-note.md`'s
Decision/Alternatives sections.)*

- Push triggers CI on every branch; pull requests targeting `main`
  additionally require that check to pass before merge (branch
  protection confirmed configured).
- Run the backend test suite via `python -m pytest tests/ -v` from
  `backend/` — this is the form CI actually relies on; bare `pytest -v`
  works locally when `pytest` is on `PATH` inside an activated venv, but
  is not guaranteed to resolve the `app` package in every environment
  (it failed exactly this way in CI once — see `release-evidence.md`).
- No build, lint, coverage, or deploy step currently runs in CI —
  keep it that way unless a change is explicitly requested; don't grow
  CI's scope unprompted.
- For Docker changes: verify by actually building and running the
  image (not just reading the Dockerfile), checking the container's
  user, and confirming `/health` responds through the port mapping.
