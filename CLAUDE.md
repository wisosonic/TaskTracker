# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A learning project: a REST API (FastAPI) + a vanilla-JS Kanban frontend for
tracking tasks. No database (JSON-file persistence), no auth, no frontend
build tooling — deliberately kept minimal.

## Commands

All backend commands run from `backend/` with the venv active:

```bash
cd backend
python3 -m venv venv && source venv/bin/activate   # first time only
pip install -r requirements.txt

uvicorn app.main:app --reload --host=0.0.0.0 --port 8000   # run the API
python -m pytest tests/ -v                                  # run all tests
python -m pytest tests/test_tasks.py -v                     # single test file
python -m pytest tests/test_tasks.py::test_name -v          # single test
```

Frontend is a static file, served (not opened via `file://`, which breaks `fetch()`):

```bash
cd frontend
python3 -m http.server 5500   # then open http://localhost:5500/index.html
```

`./runner.sh` from the repo root does both (venv setup, backend in background, frontend server).

Health check: `curl -i http://localhost:8000/health`. Swagger UI at `http://localhost:8000/docs`.

Tests run against an isolated temp JSON file (`tests/conftest.py` monkeypatches
`storage.DATA_FILE` to a `tmp_path`), so the suite never touches real data in
`backend/app/data/tasks.json`.

## Architecture

Backend layering (`backend/app/`), each module with one job:

- `main.py` — FastAPI app and every route. Routes stay thin: validate via
  the payload model, call `storage`, call `business_rules.to_task_out`,
  return. A global `Exception` handler logs and returns a generic 500 for
  anything unexpected — `HTTPException` (404) and Pydantic validation (422)
  are resolved by more specific handlers first and are unaffected by it.
- `models.py` — Pydantic models. `TaskCreate`/`TaskUpdate` are request
  models with `extra="forbid"`; `TaskResponse` is what's actually persisted;
  `TaskOut(TaskResponse)` is response-only, adding computed fields
  (`overdue`, `comments_count`) that are never written to disk.
- `business_rules.py` — the only place with domain logic: status-transition
  validation (`ToDo -> InProgress -> Done`, no skipping, no leaving `Done`)
  and `compute_overdue()` (past due_date AND not Done). `compute_overdue` is
  called from both the `?overdue=` filter (storage.py) and response
  serialization (`to_task_out`) — one function, so the two can't drift.
- `storage.py` — persistence. In-memory dict (`_tasks`) is the source of
  truth during a process's lifetime; every mutation calls `_save_tasks()`
  to flush the whole dict to `app/data/tasks.json`. No partial writes, no
  migrations — the file is just a serialized dump of the dict.
- `config.py` — `PORT`/`APP_ENV` from `.env` via `python-dotenv`.

Key invariant: **required fields reject explicit `null` on `PATCH`.**
`TaskUpdate`'s field validators raise on `None` for `title`/`description`/
`status`/`priority` (422), rather than letting `None` flow into
`storage.update_task`'s `model_copy(update=...)`, which does not re-validate
and would silently corrupt the persisted task. `assignee`/`due_date` are
genuinely optional and nulling them is fine. See
`docs/midcourse/mini-adr.md` for the incident that motivated this and why a
broad `try/except` was rejected in favor of fixing validation at the
boundary.

Comments (`Comment`/`CommentCreate`) are managed through dedicated
`POST/DELETE /tasks/{id}/comments[/{comment_id}]` endpoints, not through
`PATCH /tasks/{id}` — `TaskUpdate` intentionally has no `comments` field.
Comment ids are integers scoped per-task (`max(existing, default=0) + 1`),
not globally unique.

The frontend (`frontend/index.html`) is a single self-contained file
(HTML/CSS/JS, no framework) that talks to the API directly via `fetch()`.
Backend CORS allows all origins, so it works regardless of what port serves it.

## Business rules that must not be violated
- valid transactions: ToDo -> InProgress -> InProgress -> Done. No skipping, no leaving Done.
- Invalid transactions: ToDo -> Done, InProgress -> ToDo, Done -> InProgress, Done -> ToDo
- Invalid transactions return 422
- Title is required, trimmed and non empty
- frontend must keep loading, empty, error and populated states
- frontend status values must stay ToDo, InProgress, Done

## Do not:
- Do not add authentication
- Do not introduce a database without asking
- Do not change public response shapes without explicit approval
- Do not remove test to make CI pass
- Do not run destructuve shell commands without explicit confirmation
- Do not use always allow for board shell permissions

## Docs worth knowing about

`docs/midcourse/` has project-specific history and decisions:
- `mini-adr.md` — architectural decisions and rejected alternatives for the
  overdue filter, comments, and the null-field validation fix.
- `user-stories.md`, `reflection.md`, `verification.md`, `prompt-log.md` —
  requirements and process history for this course project.


@README.md