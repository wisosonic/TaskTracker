# Release Evidence

## Baseline

- **Branch:** `final-project`
- **Date:** 2026-08-08
- **Local app run command:** `source venv/bin/activate && uvicorn app.main:app --reload --port 8000` (verified here without `--reload` on a throwaway port: `uvicorn app.main:app --port 8010`)
- **/health result:** `HTTP/1.1 200 OK` — `{"status":"ok","timestamp":"2026-08-08T23:02:14.553612+00:00"}`
- **Frontend check:** served via `cd frontend && python3 -m http.server 5510`, then fetched `http://127.0.0.1:5510/index.html` (`200 OK`). The response body contains the Kanban board and create/edit modal markup (`ToDo`/`InProgress`/`Done` columns, `task-modal-overlay`, `modal-title`, `modal-submit-btn`, `modal-cancel-btn`, `board-status`) — confirmed at the HTTP/markup level, since no browser or screenshot tool is available in this environment. The Kanban board and create/edit flow are still present and served correctly.
- **Test command:** `source venv/bin/activate && python -m pytest tests/ -v`
- **Test result:** **41 passed, 0 failed** (0.34s). No pre-existing or newly introduced failures.

## CI evidence

- **Workflow file:** `.github/workflows/ci.yml`
- **Latest run link or note:** [run #7](https://github.com/wisosonic/TaskTracker/actions/runs/31251305370) — **success**, commit `f5a2b3e` ("moving backend/ directory content to the main folder"), confirmed via GitHub's public API (`GET /repos/wisosonic/TaskTracker/actions/runs?branch=final-project`). Full run history on `final-project`: run #1 (`6c8c1ef`) **failed** with `ModuleNotFoundError: No module named 'app'`; runs #2–#7 (`c8a41a4` through `f5a2b3e`) have **all passed**, including the backend-flattening commit that changed every path in the workflow's assumptions.
- **Test command used by CI:** `python -m pytest tests/ -v` (after `python -m pip install --upgrade pip` and `pip install -r requirements.txt`).
- **Shortcut check:** read `.github/workflows/ci.yml` directly (28 lines) — no `continue-on-error`, no `|| true`, pytest is not skipped or made conditional, the Python version is pinned exactly (`'3.11'`, not a floating/vague version), and a dependency-install step runs before the test step. Clean.

## Docker evidence

- **Build command:** `docker build -t task-tracker:dev .`
- **Run command:** `docker run -d --name task-tracker -p 8000:8000 task-tracker:dev`
- **/health check:** `curl -i http://localhost:8000/health` → `HTTP/1.1 200 OK`, `{"status":"ok","timestamp":"2026-08-08T23:03:21.512986+00:00"}`.
- **Non-root check, if implemented:** implemented and verified — `docker exec task-tracker whoami` → `app`; `docker exec task-tracker id` → `uid=999(app) gid=999(app) groups=999(app)`. Never root.
- **No-baked-secrets check:** `docker run --rm task-tracker:dev find / -maxdepth 3 -iname ".env*"` → no output (nothing found). The Dockerfile only `COPY`s `requirements.txt` and `app` — no `.env`, no credentials — and `.dockerignore` excludes `.env`/`.env.*` from the build context regardless of what's ever `COPY`'d.

## Documentation claim-vs-reality log

| Claim checked | Evidence used | Result | Change made, if any |
|---|---|---|---|
| `GET /health` returns `200` with `{"status": "ok", "timestamp": "..."}` (README §4) | `curl -i http://127.0.0.1:8010/health` against a freshly started instance | Confirmed accurate | None |
| An empty `PATCH` is a no-op and does not update `updated_at` (`AGENTS.md`, "Visible business rules") | Created a task, recorded `updated_at`, sent `PATCH {}` a second later, compared `updated_at` before/after | Confirmed accurate — `updated_at` unchanged, `200` returned | None |
| `ToDo -> Done` is an invalid transition and returns `422` (README §1, `AGENTS.md`) | `PATCH` a `ToDo` task with `{"status": "Done"}` against a live instance | Confirmed accurate — `422` with `"Invalid status transition from ToDo to Done. Allowed transitions: ['InProgress->Done', 'ToDo->InProgress']"` | None |
| `DELETE /tasks/{id}` returns `204` with an empty body (README §1) | `DELETE` a real task, inspected status code and body | Confirmed accurate — `204`, empty body | None |
| Docker container runs as non-root user `app` (README §5) | `docker exec ... whoami`/`id` against a freshly built, freshly run container | Confirmed accurate — `uid=999(app)` | None |

All five checks above were run live against this repo's current state (branch `final-project`, post backend→root restructuring) on 2026-08-08, not reused from an earlier module's evidence.
