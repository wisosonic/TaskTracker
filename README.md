# Task Tracker

A learning project for building a full REST API + browser frontend with
FastAPI: request validation, business rules, JSON-file persistence, and a
vanilla-JS Kanban board — no database, no build tooling, no auth.

## Features

- Task CRUD: create, list (with filters), get by id, update, delete.
- Validation: required non-blank title (trimmed), enum-constrained `status`
  and `priority`, unknown fields rejected.
- Status workflow rules: `ToDo -> InProgress -> Done` only — no skipping
  stages and no moving a task back out of `Done`.
- Optional due dates, with a server-computed `overdue` flag
  (`due_date` is in the past **and** `status` is not `Done`). `overdue` is
  never persisted to disk — it's calculated fresh on every response.
- `GET /tasks?overdue=true` to filter down to just overdue tasks.
- A Kanban board frontend (`frontend/index.html`) with drag-and-drop status
  changes, a create/edit modal, loading/empty/error states, and filter
  buttons (All / Done / Overdue / Upcoming).
- Possibility to add comments to tasks.
- Required fields (`title`, `description`, `status`, `priority`) reject an
  explicit `null` on `PATCH` with a `422`, instead of corrupting the task —
  see "Error handling & validation" below. Genuinely optional fields
  (`assignee`, `due_date`) can still be nulled to clear them.

## Tech Stack

- Python 3, FastAPI, Pydantic v2, Uvicorn (ASGI server)
- python-dotenv (for reading `.env` config)
- pytest + httpx (`TestClient`) for the backend test suite
- Frontend: plain HTML/CSS/JavaScript, no framework, no build step

Data is stored in a local JSON file (`backend/app/data/tasks.json`), created
automatically on first write. There is no database.

## Project Structure

```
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
```

## Setup

From the `backend/` directory:

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

`requirements.txt` currently pins:

```
fastapi==0.115.6
uvicorn[standard]==0.34.0
pydantic==2.10.4
python-dotenv==1.0.1
pytest==8.3.4
httpx==0.28.1
```

These versions were current at the time they were added. After installing,
run `pip freeze` and compare against `requirements.txt` to confirm what
actually resolved in your environment, and update the pins if they drift.

## Running the backend

```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --host=0.0.0.0 --port 8000
```

The API listens on `http://localhost:8000` by default.

## Verifying it's up

```bash
curl -i http://localhost:8000/health
```

Expected response: `HTTP/1.1 200 OK` with a JSON body like
`{"status": "ok", "timestamp": "..."}`.

## API docs (Swagger)

With the server running, open:

```
http://localhost:8000/docs
```

FastAPI's interactive Swagger UI lets you try every route (including
`POST/GET/PATCH/DELETE /tasks` and the `?status=`, `?priority=`,
`?overdue=` query filters) directly from the browser.

## Running the frontend

The frontend is a single static file with no build step. Serve it locally
(opening it via `file://` can break `fetch()` in some browsers):

```bash
cd frontend
python3 -m http.server 5500
```

Then open `http://localhost:5500/index.html`. The backend's CORS policy
currently allows all origins, so this works regardless of which port or
hostname you serve the frontend from.

## Error handling & validation

Every validation error in this API — blank/overlong title, invalid
`due_date`, blank comment text, an invalid enum value, and explicit `null`
on a required field — returns **422** with a descriptive `detail`,
consistently, via Pydantic validators. There is no case where sending bad
input is expected to crash the server: if you ever see a plain
`500 {"detail": "Internal server error"}`, that's a genuinely unexpected
bug (caught by a global exception handler and logged server-side for
diagnosis), not intended behavior — please report it with the request
that triggered it.

A concrete example worth knowing: `PATCH /tasks/{id}` with
`{"title": null}` (or `description`/`status`/`priority` set to `null`)
returns `422` — those fields are required and can't be cleared. Setting
`assignee` or `due_date` to `null` is fine and clears them, since those are
genuinely optional.

## Running the tests

```bash
cd backend
source venv/bin/activate
python -m pytest tests/ -v
```

Tests run against an isolated temporary JSON file (via a `tmp_path`-based
fixture in `tests/conftest.py`), so running the suite never touches your
real `app/data/tasks.json`.
