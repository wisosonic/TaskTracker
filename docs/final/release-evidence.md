# Release Evidence — Module 4 Task Tracker

> Migrated from `docs/final/documentation-audit.md` (primary source), with
> supplementary evidence pulled from `docs/final/verification.md`,
> `docs/final/mini-adr.md`, `README.md`, and `CLAUDE.md` where a section
> required information the audit alone didn't cover. See the migration
> report at the bottom of this file for exactly what came from where.

## Release summary

This is the Module 4 checkpoint of the Task Tracker: a FastAPI backend
(`backend/app/`) with JSON-file persistence, a vanilla-JS Kanban frontend
(`frontend/index.html`), a GitHub Actions CI workflow
(`.github/workflows/ci.yml`), and a multi-stage Docker image (`Dockerfile`,
repo root) for running the backend in a container. It is explicitly a
learning project — no auth, no database, no deployment pipeline — and is
not intended to be production-ready (see "Known limitations" below).

## Implemented features

- Task CRUD: create, list (with `status`/`priority`/`overdue` filters,
  combined with logical AND), get by id, partial update, delete.
- Validation: required non-blank title (trimmed, max 200 chars),
  enum-constrained `status`/`priority`, unknown fields rejected
  (`extra="forbid"`).
- Status workflow: strict whitelist, `ToDo -> InProgress -> Done` only —
  no skipping stages, no re-entering the same status, no leaving `Done`.
- Optional due dates with a server-computed, never-persisted `overdue`
  flag; `GET /tasks?overdue=true` filter.
- Comments: add/delete via dedicated endpoints
  (`POST`/`DELETE /tasks/{id}/comments[/{comment_id}]`), per-task
  sequential integer ids, chronological order.
- `PATCH` null-field rule: `title`/`description`/`status`/`priority`
  reject an explicit `null` with `422`; `assignee`/`due_date` remain
  genuinely nullable.
- A Kanban board frontend with drag-and-drop status changes, a
  create/edit modal, loading/empty/error states, and filter buttons.
- CI (pytest on every push/PR) and a containerized run path (Docker).

## Test evidence

*(Reused from `verification.md`, since `documentation-audit.md` doesn't
carry raw test-run data.)*

- **41 backend tests passing** as of the latest run (`python -m pytest
  tests/ -v`), up from an 18-test baseline before the overdue/comments
  features, then 25 → 32 → 40 → 41 as feature tests, the null-field
  regression suite, and one documentation-audit-driven test
  (`test_patch_empty_body_is_noop`) were added incrementally.
- **Break Test evidence**: three deliberate defect-injection cycles
  (removing the `Done`-status early return from `compute_overdue()`;
  removing the 404 guard in `delete_comment`; reverting the null-title
  validator) each reproduced a real failure with captured output, were
  reverted, and re-confirmed passing — proving the corresponding tests
  actually catch the regressions they claim to.
- **Manual browser checks**: an 8-item behavior contract (B1–B8 —
  column rendering, priority sort, loading/error states, valid/invalid
  drag, modal flows) driven live via Playwright against a real running
  instance, all confirmed with no discrepancies.
- **CI run history** (confirmed via GitHub's public API against
  `wisosonic/TaskTracker`): 5 runs on `final-project` — run #1
  (`6c8c1ef`) **failed** with `ModuleNotFoundError: No module named
  'app'`; run #2 (`c8a41a4`) onward have all **passed**, including the
  Docker-adding commit (`dee9afb`). See "Build status" below for the
  root cause.

## Documentation status

*(This section is the direct reuse of `documentation-audit.md`'s
findings — its primary contribution to this file.)*

A claim-vs-reality audit of the docstrings (added across `main.py`,
`models.py`, `business_rules.py`, `storage.py`) and `README.md` against
the actual code found three claims needing attention, and confirmed six
others as accurate:

| Claim | Status |
|---|---|
| `DELETE /tasks/{task_id}/comments/{comment_id}` status code | **Fixed** — docstring now states it returns 200 (not 204), unlike `delete_task` |
| `unhandled_exception_handler`'s claim about FastAPI exception-handler precedence | **Verified accurate** by manually reproducing a 404 and confirming no generic-handler log line fired |
| `storage.update_task`'s empty-`PATCH`-is-a-no-op claim | **Fixed** — added `test_patch_empty_body_is_noop` to lock in the behavior, which had no test coverage before this audit |
| POST 201, DELETE 204, status-transition whitelist, `PATCH` null-field 422s, schema names, run/test commands | **Confirmed accurate**, no changes needed |

A follow-up review (see the code-review-turned-`final-ai-review.md`
findings) separately caught two stale `CLAUDE.md` claims about
`README.md`'s run/test commands, both since fixed.

## Build status

- **CI: green.** 4 consecutive passing runs after 1 historical failure.
  Root cause of the failure: the original "Run tests" step invoked bare
  `pytest`, which doesn't reliably add `backend/` to `sys.path` on a
  GitHub Actions runner, so `tests/conftest.py`'s `from app import
  storage` failed with `ModuleNotFoundError`. Fixed by switching to
  `python -m pytest tests/ -v`, which explicitly inserts the working
  directory onto `sys.path`. Confirmed independently by reproducing the
  same failure/fix in a local sandbox shell, not just reading the
  GitHub Actions log.
- **Docker: verified end-to-end**, twice — once with the Dockerfile
  inside `backend/`, and again after moving it to the repo root. Both
  times: image builds, container starts on port 8000, `GET /health`
  returns 200, a full create/list smoke test succeeds, the process runs
  as non-root (`uid=999(app)`), and the non-root user can actually write
  `app/data/tasks.json` (the `chown -R app:app /app` step was proven
  load-bearing, not decorative). The post-move build transferred only a
  25.63 kB context, confirming `.dockerignore` is doing real work.

## Code quality checks

- No linter or formatter is configured anywhere in the repo (no
  `.flake8`, `pyproject.toml` lint config, or `setup.cfg` — confirmed by
  search). Style/type issues can currently merge without an automated
  check.
- No type checker (e.g. `mypy`) is configured.
- Every public function and FastAPI route handler has a Google-style
  docstring (added across `main.py`, `models.py`, `business_rules.py`,
  `storage.py`) — this is what the documentation audit above was run
  against.
- `TaskUpdate`'s field validators were confirmed to rely correctly on
  Pydantic v2's `validate_default=False` default (only fire on an
  *explicit* `null`, not an omitted field) — checked by reading the code
  and cross-referencing `test_patch_partial_update_keeps_other_fields`.

## Security checks

*(Reused from the project's Docker security review — not originally
part of `documentation-audit.md`, but the closest existing "security
checks" evidence in the repo.)*

- **No secrets baked into the image.** The Dockerfile only `COPY`s
  `backend/requirements.txt` and `backend/app` — no `.env`, no
  credentials, and `.dockerignore` excludes `.env`/`.env.*` from the
  build context regardless.
- **Non-root confirmed**, not just declared: `docker exec ... whoami` →
  `app`; `id` → `uid=999(app) gid=999(app) groups=999(app)`.
- **Base image pinned**: `python:3.11-slim` in both build stages,
  `latest` never used.
- **Unresolved:** `backend/requirements.txt` bundles test-only
  dependencies (`pytest`, `httpx` — confirmed via grep to be unused
  under `backend/app/`) together with runtime ones. Since the Docker
  builder stage installs the whole file, the runtime image ships both
  test packages and their transitive dependencies for no runtime
  benefit. Identified, not fixed, to avoid changing
  `backend/requirements.txt`'s meaning for existing setup/CI
  instructions without being asked.

## Known limitations

*(Reused from `README.md` §9, "Project conventions and current
limitations" — the audit itself doesn't enumerate these, but a release
evidence doc needs them.)*

- No auth — every route is open; not suitable for untrusted networks.
- No database — single JSON file, no migrations, no concurrent-writer
  safety beyond what one process gives you.
- No deployment pipeline — the Dockerfile containerizes the backend for
  local use, but there's no registry push, no orchestration, and no CI
  step that builds or publishes the image.
- CORS is wide open (`allow_origins=["*"]`) — intentional, for local
  frontend/backend flexibility, not appropriate beyond that.
- Docker task data is not persisted outside the container unless a
  volume is mounted manually.

## Outstanding issues

- `requirements.txt` bundles runtime and test dependencies together,
  causing the Docker image to ship unnecessary packages (see "Security
  checks" above).
- No lint or coverage step in CI.
- Whether the Module 4 grading environment could run a Python version
  other than the pinned 3.11 has not been checked.
- `docs/final/*.md` and `docs/midcourse/*.md` contain large amounts of
  duplicated content (confirmed byte-identical for at least one file) —
  a drift risk if edits land in one copy and not the other.

## Release recommendation

**Approved for course/learning-project submission.** Test suite is
green, CI has a demonstrated red→green history with root-caused fixes,
Docker packaging is verified end-to-end including a real security pass,
and outstanding documentation gaps found by audit were fixed or
confirmed. **Explicitly not approved as a production release** — no
auth, no durable/concurrent-safe persistence, no deployment pipeline,
and the outstanding issues above (dependency split, lint/coverage,
Python-version confirmation) should be resolved first if this project
were ever taken past a learning-project checkpoint.
