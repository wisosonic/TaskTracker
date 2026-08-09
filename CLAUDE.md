# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A learning project (Module 4 Task Tracker): a REST API (FastAPI) + a vanilla-JS Kanban frontend for
tracking tasks. No database (JSON-file persistence), no auth, no frontend
build tooling — deliberately kept minimal.

## 1. Tech stack

- Python 3.11 (verified: `venv` reports 3.11.2)
- FastAPI 0.115.6
- Pydantic v2 (2.10.4)
- Uvicorn 0.34.0 (`uvicorn[standard]`)
- pytest 8.3.4
- httpx 0.28.1 (used via FastAPI's `TestClient` in tests)
- python-dotenv 1.0.1 (`.env` config, see `config.py`)
- Frontend: vanilla JavaScript, single static file (`frontend/index.html`),
  no framework, no build step

## 2. Run command

```bash
source venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

Verified: `runner.sh` actually runs this with an added `--host=0.0.0.0`
(`uvicorn app.main:app --reload --host=0.0.0.0 --port 8000`) so the API is
reachable from other devices on the network. `README.md` documents the same
flag as an optional addition, not its default command. Add that flag if
you need network access; the shorter form above is host-local only.

## 3. Test command

```bash
source venv/bin/activate
pytest -v
```

Verified: `README.md` documents the same `pytest -v` command, with
`python -m pytest tests/ -v` (module invocation with an explicit `tests/`
path) noted as a fallback if `pytest` isn't on `PATH`. Both run the same
suite from the repository root with the venv active.

## 4. Architecture summary

Backend (`app/`):
- `main.py` — FastAPI app instance and every route (`/health`, `/tasks`
  CRUD, `/tasks/{id}/comments` sub-resource). Routes stay thin: validate via
  the payload model, call `storage`, call `business_rules.to_task_out`,
  return. A global `Exception` handler returns a generic 500 for anything
  unexpected.
- `models.py` — Pydantic models. `TaskCreate`/`TaskUpdate` (`extra="forbid"`)
  are request models; `TaskResponse` is what's persisted; `TaskOut(TaskResponse)`
  adds response-only computed fields (`overdue`, `comments_count`).
  `Comment`/`CommentCreate` model task comments.
- `business_rules.py` — **task rules live here**: `VALID_TRANSITIONS` (the
  status-transition whitelist) and `compute_overdue()`. The only module with
  domain logic.
- `storage.py` — JSON-file persistence. An in-memory dict is the source of
  truth for a process's lifetime; every mutation flushes the whole dict to
  `app/data/tasks.json`.
- `config.py` — `PORT`/`APP_ENV` from `.env`.

Frontend:
- `frontend/index.html` — single self-contained file (HTML/CSS/JS), no
  framework, no build step. Talks to the API directly via `fetch()`.

Tests (`tests/`):
- `conftest.py` — fixtures; monkeypatches `storage.DATA_FILE` to a
  `tmp_path` so tests never touch real data.
- `test_tasks.py` — CRUD routes, status-transition validation, null-field
  validation.
- `test_overdue.py` — due-date / overdue-filter behavior.
- `test_comments.py` — comment endpoints.

## 5. Business rules (as implemented in `business_rules.py`)

Status values (`models.py::TaskStatus`): `ToDo`, `InProgress`, `Done`.

Valid transitions (`business_rules.py::VALID_TRANSITIONS`) — exactly these
two, nothing else:
- `ToDo -> InProgress`
- `InProgress -> Done`

Confirmed by `test_patch_same_status_returns_422` and
`test_patch_invalid_transition_done_to_inprogress_returns_422`:
- No skipping (`ToDo -> Done` is rejected)
- No re-entering the same status (`InProgress -> InProgress` is rejected —
  not treated as a no-op)
- No leaving `Done` (`Done -> InProgress`, `Done -> ToDo` rejected)
- Every invalid transition returns `422`

Note: an earlier version of this file described the sequence as
"ToDo -> InProgress -> InProgress -> Done", which reads as though staying in
`InProgress` were itself a valid transition. `VALID_TRANSITIONS` and
`test_patch_same_status_returns_422` confirm that's not the case — corrected
above.

Title: required, trimmed, non-empty (`models.py::_validate_title`), max 200
characters.

`PATCH` null-field rule: `title`/`description`/`status`/`priority` reject an
explicit `null` (422) via field validators on `TaskUpdate`; `assignee`/
`due_date` are genuinely optional and can be nulled. See
`docs/final/mini-adr.md` for the incident that motivated this.

## 6. UI states and CORS

Frontend board states (`frontend/index.html`, `setBoardStatus()`):
`loading`, `error`, `empty`, and populated/`ready`. All four must be kept —
do not collapse or remove any of them.

CORS (`main.py`): `allow_origins=["*"]`, methods
`GET`/`POST`/`PATCH`/`DELETE`, header `Content-Type` — all origins are
allowed, so the frontend works regardless of which port serves it.

## 7. Do not

- Do not add authentication.
- Do not introduce a database without asking.
- Do not add or change deployment steps without asking.
- Do not make major UI changes without asking.
- Do not change public response shapes without explicit approval.
- Do not remove tests to make CI pass.
- Do not run destructive shell commands without explicit confirmation.
- Do not use "always allow" for shell permissions.

## 8. Docker

`Dockerfile` and `.dockerignore` live at the **repo root** (not
in a nested backend directory); the build context is the repo root, and the Dockerfile
copies `requirements.txt` and `app` explicitly — nothing
else in the repo reaches the image. Verified: the image was actually built
and run (`docker build . && docker run ...`), not just inspected, and
confirmed the process runs as a non-root `app` user and `GET /health`
returns `200`.

- Multi-stage build: a `builder` stage (`python:3.11-slim`) installs
  dependencies into a venv; the runtime stage (also `python:3.11-slim`,
  never `latest`) copies only that venv plus `app/` — no test deps,
  `requirements.txt`, tests, docs, or frontend files ship in the image.
  `pytest`/`httpx` from `requirements.txt` are test-only and do
  end up in the image today since there's a single requirements file;
  see `docs/final/mini-adr.md` for the trade-off.
- Runs as a non-root system user named `app` (`USER app` set immediately
  before `CMD`); `chown -R app:app /app` happens before that switch so the
  app can still write `app/data/tasks.json` at runtime.
- `.dockerignore` patterns use `**/` prefixes (e.g. `**/__pycache__/`, not
  bare `__pycache__/`) — confirmed empirically that a bare pattern only
  matches at the build-context root, not nested paths like
  `app/__pycache__/`.
- Task data written inside a running container
  (`/app/app/data/tasks.json`) is **not** persisted outside it; no volume
  is mounted by default.
- No CI step builds, tests, or publishes this image — `ci.yml` only runs
  `pytest`. See `README.md` section 5 for the actual build/run/verify
  commands and section 9 for how this fits the project's
  no-deployment-pipeline stance.

## Docs worth knowing about

Top of `docs/` — required final-project evidence/guide docs:
- `release-evidence.md` — baseline, CI evidence, Docker evidence, and a
  documentation claim-vs-reality log, all checked live.
- `final-ai-review.md` — AGENTS.md guardrail check, AI code review and
  security mini-logs, a manual check, a rejected AI output, and an
  ownership statement.
- `ai-playbook.md` — personal rules for working with AI after the course.

`docs/final/` has per-checkpoint project-specific history and decisions:
- `mini-adr.md` — architectural decisions and rejected alternatives for the
  overdue filter, comments, the null-field validation fix, and the Docker
  containerization design.
- `security-review.md` — a static security pass, re-graded in
  `docs/final-ai-review.md`.
- `user-stories.md`, `reflection.md`, `verification.md`, `prompt-log.md` —
  requirements and process history for this course project.

@README.md
