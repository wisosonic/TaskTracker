# Task Tracker

A learning project for building a full REST API +
browser frontend with FastAPI: request validation, business rules,
JSON-file persistence, and a vanilla-JS Kanban board — no database, no
build tooling, no auth, no deployment pipeline. A `Dockerfile` is provided
so the backend can also be built and run in a container locally (see
section 5); this is packaging for local convenience, not a deployment
pipeline or production hardening. This project is deliberately kept
minimal and is not intended to be production-ready.

## 1. Project overview

- Task CRUD: create, list (with filters), get by id, update, delete.
- Validation: required non-blank title (trimmed, max 200 chars),
  enum-constrained `status` and `priority`, unknown fields rejected.
- Status workflow rules: `ToDo -> InProgress -> Done` only — no skipping
  stages and no moving a task back out of `Done`.
- Optional due dates, with a server-computed `overdue` flag (`due_date` is
  in the past **and** `status` is not `Done`). `overdue` is never
  persisted to disk — it's calculated fresh on every response.
- `GET /tasks?overdue=true` to filter down to just overdue tasks.
- A Kanban board frontend (`frontend/index.html`) with drag-and-drop
  status changes, a create/edit modal, loading/empty/error states, and
  filter buttons (All / Done / Overdue / Upcoming).
- Comments can be added to and removed from tasks.
- Required fields (`title`, `description`, `status`, `priority`) reject an
  explicit `null` on `PATCH` with a `422`, instead of corrupting the task
  — see section 9 below. Genuinely optional fields (`assignee`,
  `due_date`) can still be nulled to clear them.
- Data is stored in a local JSON file (`backend/app/data/tasks.json`),
  created automatically on first write. There is no database.

## 2. Prerequisites

- Python 3.11 (verified: `backend/venv` reports `Python 3.11.2`)
- `pip`
- A browser, to use the frontend (no build tooling required)
- Docker (optional — only needed to run the backend in a container via
  section 5; everything else works without it)
- Nothing else — no database, no auth provider (see section 9)

## 3. Local setup

From the repo root:

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

`backend/requirements.txt` currently pins:

```
fastapi==0.115.6
uvicorn[standard]==0.34.0
pydantic==2.10.4
python-dotenv==1.0.1
pytest==8.3.4
httpx==0.28.1
```

These versions were current at the time they were added. After
installing, run `pip freeze` and compare against `requirements.txt` to
confirm what actually resolved in your environment, and update the pins
if they drift.

## 4. Run the app locally

Start the backend, from the repo root:

```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

The API listens on `http://localhost:8000` by default. If you need it
reachable from other devices on your network, add `--host=0.0.0.0`
(`uvicorn app.main:app --reload --host=0.0.0.0 --port 8000`).

Verify it's up, from the repo root:

```bash
curl -i http://localhost:8000/health
```

Expected response: `HTTP/1.1 200 OK` with a JSON body like
`{"status": "ok", "timestamp": "..."}`.

With the server running, the interactive Swagger UI is at
`http://localhost:8000/docs` and lets you try every route (including
`POST`/`GET`/`PATCH`/`DELETE /tasks` and the `?status=`, `?priority=`,
`?overdue=` query filters) directly from the browser.

Start the frontend, from the repo root, in a separate terminal (it's a
single static file with no build step; opening it via `file://` can break
`fetch()` in some browsers, so serve it instead):

```bash
cd frontend
python3 -m http.server 5500
```

Then open `http://localhost:5500/index.html`. The backend's CORS policy
allows all origins, so this works regardless of which port or hostname
serves the frontend.

## 5. Run with Docker

The backend can also be built and run in a container instead of a venv.
The `Dockerfile` and `.dockerignore` live at the repo root, and the build
context is the repo root too — the Dockerfile copies
`backend/requirements.txt` and `backend/app` explicitly, so nothing else
in the repo ends up in the image.

Build the image, from the repo root:

```bash
docker build -t task-tracker:dev .
```

Run the container, from the repo root:

```bash
docker run -d --name task-tracker -p 8000:8000 task-tracker:dev
```

Verify it's up, from the repo root:

```bash
curl -i http://localhost:8000/health
```

Expected response: `HTTP/1.1 200 OK` with a JSON body like
`{"status": "ok", "timestamp": "..."}` — identical to running the app
directly (section 4).

A few things worth knowing about the image:

- It's a multi-stage build on `python:3.11-slim` (never `latest`): a
  builder stage installs dependencies into a virtualenv, and only that
  virtualenv plus the `app/` source are copied into the final image — no
  `requirements.txt`, tests, docs, or frontend files ship in it.
- The container process runs as a non-root user named `app`, not root.
- Task data is written to `/app/app/data/tasks.json` **inside the
  container's own filesystem**, not persisted anywhere outside it —
  stopping and removing the container loses any tasks created through it
  unless you mount a volume yourself. This is the same
  no-database, single-JSON-file limitation described in section 9, just
  inside a container instead of a venv.
- There is no CI step that builds, tests, or publishes this image (see
  section 7) — it's provided for local, manual use, not as a deployment
  pipeline.

Stop and remove the container when done:

```bash
docker rm -f task-tracker
```

## 6. Run tests

From the repo root:

```bash
cd backend
source venv/bin/activate
pytest -v
```

If `pytest` isn't on `PATH` in your environment, run it as a module
instead: `python -m pytest tests/ -v`. Both invoke the same suite.

Tests run against an isolated temporary JSON file (via a `tmp_path`-based
fixture in `backend/tests/conftest.py`), so running the suite never
touches your real `app/data/tasks.json`.

## 7. CI workflow summary

`.github/workflows/ci.yml` defines a single `test` job that runs on every
push (all branches) and on pull requests targeting `main`:

- Runs on `ubuntu-latest`, with `backend/` as the working directory for
  every step.
- Checks out the repo (`actions/checkout@v4`).
- Sets up Python 3.11 (`actions/setup-python@v5`, `python-version: '3.11'`).
- Installs dependencies: `pip install --upgrade pip` then
  `pip install -r requirements.txt`.
- Runs the test suite: `python -m pytest tests/ -v`.

There are no build, lint, or deployment steps in CI.

## 8. Project structure

```
Dockerfile                    multi-stage image build (repo root, see section 5)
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
docs/
  midcourse/                requirements + decisions as of the midcourse checkpoint (historical)
  final/                    requirements + decisions as of the final checkpoint (canonical — see section 10)
.github/
  workflows/
    ci.yml                   pytest on push / pull_request to main
CLAUDE.md                     guidance for Claude Code when working in this repo
```

## 9. Project conventions and current limitations

- **No auth.** There is no login, session, or API key — every route is
  open. Do not treat this as suitable for untrusted networks.
- **No database.** Persistence is a single JSON file
  (`backend/app/data/tasks.json`), loaded into memory on process start and
  rewritten in full on every mutation. There's no migration story and no
  concurrent-writer safety beyond what a single process gives you.
- **No deployment pipeline.** A `Dockerfile` (repo root, see section 5)
  containerizes the backend for local use, but there's no production ASGI
  server hardening beyond plain `uvicorn`, no image registry push, no
  orchestration, and no CI step that builds or publishes the image — see
  section 7. This project is not production-ready.
- **CORS is wide open**: `allow_origins=["*"]`, methods `GET`/`POST`/
  `PATCH`/`DELETE`, header `Content-Type` (`app/main.py`) — intentional,
  so the frontend works regardless of which port serves it.
- **Status transitions are a strict whitelist**: only `ToDo -> InProgress`
  and `InProgress -> Done` are valid (`business_rules.py::VALID_TRANSITIONS`).
  Skipping a stage, re-entering the same status, or leaving `Done` all
  return `422`.
- **`PATCH` null-field rule**: `title`, `description`, `status`, and
  `priority` reject an explicit `null` with `422` — those fields are
  required and can't be cleared this way. `assignee` and `due_date` are
  genuinely optional and can be set to `null` to clear them.
- **Error handling**: every validation error (blank/overlong title,
  invalid `due_date`, blank comment text, invalid enum value, explicit
  `null` on a required field) returns `422` with a descriptive `detail`
  via Pydantic validators. A plain `500 {"detail": "Internal server
  error"}` is always a genuinely unexpected bug (caught by a global
  exception handler and logged server-side), never intended behavior —
  please report it with the request that triggered it.
- **Frontend board states**: `loading`, `error`, `empty`, and populated
  (`frontend/index.html`, `setBoardStatus()`) — all four are load-bearing
  UI states, not incidental.

## 10. Decisions and further reading

Project-specific history, decisions, and evidence live under
`docs/final/` (the canonical copy going forward):

- [`docs/final/release-evidence.md`](docs/final/release-evidence.md) —
  release summary, implemented features, test/build/security evidence,
  known limitations, and a release recommendation.
- [`docs/final/final-ai-review.md`](docs/final/final-ai-review.md) — a
  full engineering review (architecture, code quality, testing, docs,
  security, maintainability, technical debt, risks) and a final verdict.
- [`docs/final/ai-playbook.md`](docs/final/ai-playbook.md) — a
  development guide for AI assistants (and humans) working in this
  repo: conventions, architecture rules, testing/documentation
  requirements, and things AI must never do.
- [`docs/final/mini-adr.md`](docs/final/mini-adr.md) — architectural
  decisions and rejected alternatives for the overdue filter, comments,
  the null-field validation fix, and the Docker containerization design.
- `docs/final/user-stories.md`, `reflection.md`, `verification.md`,
  `prompt-log.md` — requirements and process history for this course
  project.

An earlier snapshot of these same documents lives in `docs/midcourse/`
(from the midcourse checkpoint) and is kept for history only — treat
`docs/final/` as authoritative.
