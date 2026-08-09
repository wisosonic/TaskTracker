# AGENTS.md — Task Tracker

## Project summary

Task Tracker is a learning project consisting of a FastAPI REST API and a
single-file vanilla-JavaScript Kanban frontend. It supports task CRUD,
comments, status and priority filtering, JSON-file persistence, and
server-computed overdue status.

The application is intentionally minimal and is not production-ready:
there is no authentication, database, deployment pipeline, or concurrent
writer protection. See `README.md`, `app/main.py`, and
`app/storage.py`.

## Technology stack

- Python 3.11 (documented prerequisite; not independently verified here).
- FastAPI 0.115.6, Pydantic 2.10.4, Uvicorn 0.34.0, pytest 8.3.4, and
  httpx 0.28.1; see `requirements.txt`.
- JSON-file persistence in `app/data/tasks.json`, created on first
  write; see `app/storage.py`.
- Static HTML/CSS/vanilla JavaScript frontend in `frontend/index.html`.
- Optional local Docker image based on `python:3.11-slim`; see `Dockerfile`.

## Supported commands

Run these from the repository root unless noted otherwise.

### Set up and run the backend

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Health check:

```bash
curl -i http://localhost:8000/health
```

### Run the frontend

With the backend running:

```bash
cd frontend
python3 -m http.server 5500
```

Open `http://localhost:5500/index.html`.

### Run tests

```bash
source venv/bin/activate
pytest -v
```

The documented equivalent is:

```bash
python -m pytest tests/ -v
```

Tests use a temporary JSON data file and do not use the normal local task
data file; see `tests/conftest.py`.

### Optional Docker commands

```bash
docker build -t task-tracker:dev .
docker run -d --name task-tracker -p 8000:8000 task-tracker:dev
```

Stopping/removing the container with `docker rm -f task-tracker` is
destructive to container-local task data; do not run it unless explicitly
requested.

Commands beyond those above are not confirmed.

### Continuous integration

`.github/workflows/ci.yml` runs `python -m pytest tests/ -v` on every push
(all branches) and on pull requests targeting `main`. It installs
dependencies from `requirements.txt` first; there is no build, lint, or
deploy step. `main` has a required-status-check rule configured, so a
failing run blocks a merge in practice.

## Visible business rules

### Tasks

- Task statuses are exactly `ToDo`, `InProgress`, and `Done`.
- Priorities are exactly `Low`, `Medium`, and `High`.
- New tasks default to `ToDo` and `Medium`.
- Titles are required, trimmed, must not be blank, and may be at most
  200 characters.
- Unknown request fields are rejected.
- `description` defaults to an empty string; `assignee` and `due_date` are
  optional.
- On `PATCH`, explicit `null` is rejected for `title`, `description`,
  `status`, and `priority`. `assignee` and `due_date` may be set to `null`
  to clear them.
- An empty `PATCH` is a no-op and does not update `updated_at`.
- Valid status transitions are only `ToDo -> InProgress` and
  `InProgress -> Done`; unchanged statuses, skipped stages, and transitions
  out of `Done` are rejected.
- A task is overdue only when its due date is earlier than today and its
  status is not `Done`. `overdue` is computed on responses and is not
  persisted.
- List filters support `status`, `priority`, and `overdue`; supplied filters
  are combined with logical AND.
- Tasks receive UUID IDs and UTC `created_at`/`updated_at` timestamps.

### Comments

- Comment text is required, trimmed, and must not be blank.
- New-task comments receive sequential task-scoped IDs beginning at 1.
- Later comment IDs are one greater than the task's highest existing
  comment ID, so deleted IDs are not reused.
- `comments_count` is computed on responses.

These rules are evidenced by `app/models.py`,
`app/business_rules.py`, `app/storage.py`,
`app/main.py`, and the tests under `tests/`.

## Module 5 guardrails

- Treat this module as grading and governance work, not feature development.
- Start with read-only analysis by default.
- By default, edit files only under `docs/`; any change outside `docs/`
  requires explicit user approval.
- Use one bounded task per thread.
- Do not modify `app/` unless the user explicitly authorizes one specific,
  minimal fix.
- When making repository claims, cite files actually inspected.
- Mark any unavailable or uncertain fact as **not confirmed** rather than
  inventing it.

## Security and governance

- Do not paste, print, commit, or expose secrets, tokens, credentials, or
  private data.
- Do not run destructive commands or delete data unless explicitly
  authorized. Confirm exact targets first.
- The local JSON task file and container-local task data can be lost through
  deletion/removal operations; treat them as data-bearing resources.
- Keep changes scoped to the user's bounded request. Do not make unrelated
  cleanup or feature changes.
- This API has no authentication and permissive CORS; do not describe it as
  safe for untrusted or production use.
- Cite inspected files for repository findings and distinguish evidence from
  assumptions.
