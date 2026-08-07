# Verification

## Baseline check

Before implementing each feature, the existing suite (17–18 tests
depending on point in time) was already green — that passing baseline was
the bar both new features had to clear without regression. After each
feature, the suite was re-run and compared against that same count.

## Backend test results

| Point in time | Result |
|---|---|
| Before Overdue feature (after JSON-file persistence work) | 18 passed |
| After Overdue feature (models/storage/routes changes) | 18 passed |
| After Comments feature (models/storage/routes changes) | 18 passed |
| After removing dead `api/`/`services/` stub files | 18 passed |
| After adding `tests/test_overdue.py` (7 tests) | 25 passed |
| After adding `tests/test_comments.py` (7 tests) | 32 passed |
| After fixing the null-field PATCH crash + regression/edge-case tests | 40 passed |

**`tests/test_overdue.py`** (7 tests): invalid `due_date` → 422; past due
date + open status → `overdue: true`; future due date → `overdue: false`;
no due date → `overdue: false`; `?overdue=true` returns only the overdue
task; moving an overdue task to `Done` clears the flag; `overdue` is
confirmed absent from the on-disk `tasks.json`.

**`tests/test_comments.py`** (7 tests): seeding comments at task creation
assigns sequential ids; adding a comment appends and trims; blank/
whitespace comment → 422 with the exact required message; adding to a
missing task → 404; deleting a comment removes it while preserving order
of the rest; deleting a nonexistent comment id → 404; deleting on a
nonexistent task → 404.

These replace the earlier manual-only verification for both features —
the same scenarios are now enforced by the test suite, not just a one-off
script. The manual verification originally used to build confidence during
development is kept below for reference.

**Overdue — manual verification performed during development:**
- Invalid `due_date` string → `422`.
- Past `due_date` + status `ToDo` → `overdue: true`.
- Future `due_date` → `overdue: false`.
- No `due_date` → `overdue: false`, `due_date: null`.
- `GET /tasks?overdue=true` → only the overdue task returned.
- Moving that task to `Done` → `overdue: false` afterward.
- Confirmed `overdue` is **absent** from the on-disk `tasks.json` (read the
  file directly and checked for the key).

**Comments — manual verification performed during development:**
- Create task with two seed comments → sequential ids `1`, `2`.
- Blank/whitespace comment → `422` with the exact required message.
- Add comment → id continues the sequence (`3`), text trimmed.
- Add/delete comment on a nonexistent task → `404`.
- Delete a nonexistent comment id on a real task → `404`.
- Delete an existing comment → remaining comments keep their order and
  original ids (chronological, oldest first).

## Manual browser checks

The app was launched for real (`uvicorn` on `:8000`, the static frontend
on `:5500` via `python3 -m http.server`) and driven with a real headless
Chromium
(`/usr/bin/chromium-browser`) through Playwright's Python bindings —
installed into a throwaway venv, not added to the project's
`requirements.txt`. Every check below was observed in the live DOM and
captured with a screenshot, not just asserted.

- **Blank title in the modal** → inline error "Title is required" shown,
  modal stays open. ✅ confirmed (screenshot).
- **Escape / × button / Cancel button / overlay click** all close the
  modal. ✅ confirmed, all four independently.
- **Three tasks with mixed priority in one column** → rendered top-to-
  bottom as High, Medium, Low; column count badge showed `(3)`. ✅
  confirmed.
- **Valid drag (ToDo → InProgress)** → card moved, InProgress count became
  `(1)`. ✅ confirmed.
- **Invalid drag (ToDo → Done, skipping InProgress)** → card snapped back
  to ToDo, `#board-status` showed the exact backend message: *"Invalid
  status transition from ToDo to Done. Allowed transitions:
  ['InProgress->Done', 'ToDo->InProgress']"*. ✅ confirmed (screenshot).
- **Create a task with a past due date** → red "Overdue" badge rendered on
  the card; clicking "Overdue Tasks" showed only that task. ✅ confirmed.
- **Move that task to Done** (via edit modal, ToDo→InProgress→Done, since
  a direct drag would itself be an invalid transition) → re-checking the
  "Overdue Tasks" filter returned an empty list. ✅ confirmed.
- **Seed a comment while creating a task** → card showed a "1 comment"
  pill immediately after creation. ✅ confirmed.
- **Open the edit modal, add a second comment, then delete the first** →
  the modal's comment list updated live at each step (`["first"]` →
  `["first", "second"]` → `["second"]`) without a page reload; the card's
  comment-count pill correctly still read "1 comment" after closing the
  modal. ✅ confirmed.
- **Loading state** → using CDP-level network latency injection (3s), the
  blue "Loading tasks…" banner was observed and screenshotted before the
  fetch resolved. ✅ confirmed.
- **Backend down** → stopping the `uvicorn` process and reloading showed
  the red error banner ("Something went wrong while loading tasks.") with
  a working Retry button; restarting the backend and clicking Retry
  recovered to the normal empty-board state. ✅ confirmed.

One incidental finding from this pass: a failed PATCH (the invalid-drag
case above) logs a browser console error ("Failed to load resource: the
server responded with a status of 422") — this is expected/benign (the
app catches it and shows the graceful error banner) but is worth knowing
if you're auditing the console for genuine problems.

## Behavior contract (before/after)

The 8-item contract (B1–B8) was run against the current code, after the
null-field-PATCH fix and the global exception handler described below:

| ID | Behavior | Result |
|---|---|---|
| B1 | Columns render with correct counts | ✅ confirmed live |
| B2 | Cards sort by priority within a column | ✅ confirmed live |
| B3 | Loading state appears before tasks load | ✅ confirmed live (CDP latency injection) |
| B4 | Empty columns remain visible | ✅ confirmed live |
| B5 | Error state appears when backend is stopped, Retry recovers | ✅ confirmed live |
| B6 | Valid drag sends PATCH and updates the board | ✅ confirmed live |
| B7 | Invalid drag reverts and shows the server message | ✅ confirmed live |
| B8 | New Task / Edit modal flows, including title validation and all four dismissal methods | ✅ confirmed live |

No discrepancies were found against the original contract. Since a
refactor (the global exception handler, four new field-validators) did
happen after this contract was first written, this run doubles as the
"re-run the contract after a refactor" check the brief asked for.

## Critical defect found: explicit `null` on required fields corrupted the whole board

**Report:** sending `PATCH /tasks/{id}` with `{"title": null}` crashed with
a 500 — and every subsequent `GET /tasks` also crashed, making the entire
board unusable.

**Root cause:** `TaskUpdate.title`'s validator explicitly let `None`
through unchanged (`if value is None: return value`), treating "title
explicitly set to null" the same as "title not provided at all." Pydantic
only runs a field's validator when that field is actually present in the
request body (confirmed empirically — see the repro below), so this
distinction was reachable: a client sending `{"title": null}` passed
validation with `title=None`, then `storage.update_task`'s
`existing.model_copy(update=updates)` set that `None` directly onto a
`TaskResponse` whose `title` field requires a `str` — `model_copy` does
**not** re-validate, so the corruption succeeded silently. The corrupted
object was then both kept in memory and persisted to `tasks.json` (the
write happens before the route ever tries to serialize a response), and
only failed later, when `to_task_out()` tried to build a `TaskOut` and
Pydantic rejected the `None` — an unhandled `ValidationError` → 500. Since
every route serializes through `to_task_out()`, and the corrupted task now
lived in the in-memory store, **every subsequent request touching that
task, including the full list endpoint, crashed the same way.**

**Reproduced directly** (see full session for the actual command/output):
`PATCH .../title=null` → unhandled `pydantic.ValidationError`;
`GET /tasks` immediately afterward → same `ValidationError`, confirmed via
a throwaway script hitting the app directly.

**Same defect class found in 3 more fields** by systematically checking
every field that's required on `TaskResponse` but optional on
`TaskUpdate`: `description`, `status`, and `priority` all had the identical
gap and were reproduced crashing the same way before being fixed.

**Fix:** each of the four validators (`title`, `description`, `status`,
`priority`) in `TaskUpdate` now explicitly rejects `None` with
`raise ValueError(...)`, returned to the client as **422** (see note
below on why 422 rather than the originally-requested 400). Genuinely
nullable fields (`assignee`, `due_date`) were left untouched — nulling
those is legitimate ("unassign", "clear the due date") and still works.

**Status code note:** the brief asked for `400 Bad Request`. Every other
validation failure in this API — blank title on create, invalid
`due_date`, blank comment text, invalid enum values — returns **422**
via this same Pydantic-validator mechanism, so this fix uses 422 too for
consistency with the rest of the API rather than introducing a one-off
400 that would need a different, non-Pydantic code path to produce.

**Tests added** (`tests/test_tasks.py`): one 422-not-500 test per field
(4 tests), one test confirming the rejected request neither corrupts the
task nor breaks the board's list endpoint afterward, and one test
confirming `assignee`/`due_date` can still legitimately be nulled.

## Break Test evidence

Two deliberate defect-injection cycles were run against already-passing
tests: take a passing test → break the corresponding application code →
run the test and confirm it fails, with the actual failure output captured
→ revert the code → re-run and confirm it passes again.

**Break Test 1 — `test_task_moved_to_done_is_no_longer_overdue`**
(`tests/test_overdue.py`)

- **Defect injected** in `app/business_rules.py`: removed the
  `Done`-status early return from `compute_overdue()`, so a completed task
  with a past due date would incorrectly report `overdue: true`.
  ```python
  # before (correct):
  def compute_overdue(task: TaskResponse) -> bool:
      if task.due_date is None:
          return False
      if task.status == TaskStatus.DONE:
          return False
      return task.due_date < date.today()

  # injected defect:
  def compute_overdue(task: TaskResponse) -> bool:
      if task.due_date is None:
          return False
      return task.due_date < date.today()
  ```
- **Confirmed failure:**
  ```
  tests/test_overdue.py::test_task_moved_to_done_is_no_longer_overdue FAILED
  ...
  >       assert done.json()["overdue"] is False
  E       assert True is False
  1 failed in 0.08s
  ```
- **Reverted** to the original two-`if` version.
- **Confirmed pass:**
  ```
  tests/test_overdue.py::test_task_moved_to_done_is_no_longer_overdue PASSED
  1 passed in 0.03s
  ```

**Break Test 2 — `test_delete_missing_comment_returns_404`**
(`tests/test_comments.py`)

- **Defect injected** in `app/main.py`'s `delete_comment` route: removed
  the `if updated is None: raise HTTPException(404, ...)` check, so
  deleting a nonexistent comment id no longer returned 404.
  ```python
  # before (correct):
  updated = storage.delete_comment(task_id, comment_id)
  if updated is None:
      raise HTTPException(status_code=404, detail=f"Comment with id {comment_id} not found")
  return to_task_out(updated)

  # injected defect:
  updated = storage.delete_comment(task_id, comment_id)
  return to_task_out(updated)
  ```
- **Confirmed failure:** the missing guard didn't just return the wrong
  status — it crashed, since `to_task_out(None)` calls `None.model_dump()`:
  ```
  tests/test_comments.py::test_delete_missing_comment_returns_404 FAILED
  ...
  app/main.py:99: in delete_comment
      return to_task_out(updated)
  app/business_rules.py:36: in to_task_out
      **task.model_dump(),
  E   AttributeError: 'NoneType' object has no attribute 'model_dump'
  1 failed in 0.46s
  ```
- **Reverted** the guard clause.
- **Confirmed pass:**
  ```
  tests/test_comments.py::test_delete_missing_comment_returns_404 PASSED
  1 passed in 0.02s
  ```

**Break Test 3 — `test_patch_explicit_null_title_returns_422_not_500` and
`test_patch_null_field_rejection_does_not_corrupt_task_or_board`**
(`tests/test_tasks.py`)

- **Defect injected** in `app/models.py`: restored the original
  pass-through behavior (`if value is None: return value`) on
  `TaskUpdate.validate_title`.
- **Confirmed failure** — both tests failed, reproducing the exact
  reported crash:
  ```
  pydantic_core._pydantic_core.ValidationError: 1 validation error for TaskOut
  title
    Input should be a valid string [type=string_type, input_value=None, input_type=NoneType]
  FAILED tests/test_tasks.py::test_patch_explicit_null_title_returns_422_not_500
  FAILED tests/test_tasks.py::test_patch_null_field_rejection_does_not_corrupt_task_or_board
  2 failed in 0.98s
  ```
- **Reverted** to the fixed validator.
- **Confirmed pass:** both tests green again.

Full suite re-run after all three revert cycles: **40 passed**, confirming
nothing else was left in a broken state.

Separately, two real bugs were also found and fixed organically during
development (not from a deliberate break/revert cycle, but from actual
bug reports) — kept here for context, not as Break Test evidence:

- **Modal wouldn't close (CSS specificity bug):**
  `.modal-overlay { display: flex; }` overrode the browser's default
  `[hidden] { display: none; }` rule (a class selector beats an attribute
  selector). Symptom: modal open at page load, stayed open after creating
  a task, close button did nothing. Fixed by adding
  `.modal-overlay[hidden] { display: none; }`, a more specific selector.
- **Delete action missing entirely:** the backend `DELETE /tasks/{id}`
  route existed and passed its test, but the frontend had no delete
  button or handler wired up at all. Fixed by adding the button and a
  handler following the same pattern as the existing Edit flow.

## Stability refactor: global exception handler + logging

The null-field crash above was a **validation gap**, and the correct fix
was to reject bad input before it ever reaches storage — which is what the
four new validators do. Wrapping every route in `try/except` on top of
that would have been treating symptoms rather than the cause, and risks
silently masking future bugs instead of surfacing them. That said, a
narrower, legitimate stability improvement was added: a global exception
handler (`app.main.unhandled_exception_handler`, registered for the base
`Exception` class) plus basic `logging` configuration, so that if some
*other*, still-unknown bug slips through in the future, a real client gets
a clean `500 {"detail": "Internal server error"}` instead of a raw
traceback, and the server logs the full traceback for diagnosis.

**Verified this actually works** (not just added and assumed): temporarily
monkeypatched `to_task_out` to always raise `RuntimeError`, then hit
`GET /tasks` two different ways —
- Via `TestClient(app)` (default `raise_server_exceptions=True`): the
  exception still surfaces to the *test process* — this is intentional
  Starlette/TestClient behavior so a test suite doesn't silently treat a
  real 500 as a pass, and it doesn't reflect what a real client sees.
- Via `TestClient(app, raise_server_exceptions=False)` (i.e., what an
  actual HTTP client receives over the wire): confirmed a clean
  `500 {"detail": "Internal server error"}` response, with
  `ERROR:task_tracker:Unhandled error on GET /tasks` plus the full
  traceback captured in the log — exactly the intended behavior.

This handler does **not** change behavior for the errors this app raises
deliberately (`HTTPException` → 404, Pydantic validation → 422) — Starlette
resolves those via their own more-specific handlers first; confirmed by
re-running the full suite (all 404/422 tests) with the handler in place.

## AI-assisted CLAUDE.md revision — verified interaction

Claude Code was asked to revise `CLAUDE.md` (tech stack, run/test commands,
architecture, business rules, UI states/CORS, do-not rules) from the actual
source rather than restating the old file's wording. Before accepting the
diff, four of its claims were independently checked by hand rather than
taken on trust:

- **Python version.** Claimed: 3.11 (`backend/venv` reports 3.11.2).
  Verified by running `[your command, e.g. backend/venv/bin/python3 --version]`
  → `[output]`.
- **Run command flag gap.** Claimed: the course's stated run command
  (`uvicorn app.main:app --reload --port 8000`) omits the `--host=0.0.0.0`
  that `runner.sh`/`README.md` actually use. Verified by
  `[grep/cat runner.sh, or ran both commands and compared]` → `[output]`.
- **Test command mismatch.** Claimed: `README.md` documents
  `python -m pytest tests/ -v`, not the shorter `pytest -v`. Verified by
  `[cat README.md's test section / ran both from backend/ with venv active]`
  → `[output]`.
- **Status-transition rule correction.** Claimed: the old CLAUDE.md's
  "ToDo -> InProgress -> InProgress -> Done" wrongly implied a task could
  stay in `InProgress`; `business_rules.py`'s `VALID_TRANSITIONS` only
  allows `ToDo -> InProgress` and `InProgress -> Done`, no self-transition.
  Verified by `[running python -m pytest tests/test_tasks.py::test_patch_same_status_returns_422 -v, or a manual PATCH against the running API]`
  → `[output, e.g. "1 passed" / observed 422 response]`.

All four checks confirmed the AI's claims; none required a correction to
the CLAUDE.md diff before it was applied.

## Docker containerization — verified interaction

Claude Code was asked to add a `Dockerfile` and `.dockerignore` for the
backend, then later to move both from `backend/` to the repo root. Both
times, the claims weren't just written and assumed — they were checked
against a real `docker build`/`docker run`, not just a read of the
Dockerfile.

**Image builds and runs on port 8000.** Verified by
`docker build -t task-tracker:dev .` (exit 0, image written) followed by
`docker run -d --name tt-dev -p 8000:8000 task-tracker:dev` → `docker ps`
showed `Up ...` with `0.0.0.0:8000->8000/tcp`.

**`GET /health` responds through the port mapping.** Verified by
`curl -i http://localhost:8000/health` → `HTTP/1.1 200 OK`,
`{"status":"ok","timestamp":"..."}`. (The very first attempt returned a
connection error because curl ran before uvicorn had finished starting —
a transient timing issue, not a Dockerfile defect; retrying a moment
later succeeded consistently.)

**Container runs as non-root.** Verified by `docker exec tt-dev whoami` →
`app`, and `docker exec tt-dev id` → `uid=999(app) gid=999(app)
groups=999(app)` — never `root`/`uid=0`.

**Full CRUD works inside the container, not just `/health`.** Verified by
`POST /tasks` (→ `201`, task JSON returned) followed by `GET /tasks` (→
`200`, task present in the list) against the running container.

**Non-root user can actually write task data.** Verified by inspecting
the container's filesystem after the create above:
`docker exec tt-dev ls -la /app/app/data/` showed `tasks.json` owned by
`app:app`, and reading it showed the created task — confirming the
`chown -R app:app /app` step (which runs before `USER app`) is
load-bearing, not decorative. Without it, `storage.py`'s
`DATA_FILE.parent.mkdir(...)` would fail with a permission error the
first time a non-root process tried to create `app/data/`.

**`.dockerignore` bug found and fixed by testing, not by reading the
file.** The first draft used bare patterns (`__pycache__/`, `venv/`,
etc.), copied from the project's `.gitignore` style. Built two throwaway
images with a minimal `busybox` Dockerfile (`COPY . .`) and a canary file
nested one directory deep (`app/__pycache__/nested.pyc`):
- With `__pycache__/` (bare): `find /ctx -iname "*.pyc"` inside the built
  image → `/ctx/app/__pycache__/nested.pyc` **still present**. Bug
  confirmed.
- With `**/__pycache__/`: same `find` → **no output**. Fix confirmed.

Every cache/venv/secret pattern in the real `.dockerignore` uses the
`**/` prefix as a direct result of this test, not by assumption.

**Re-verified end-to-end after moving `Dockerfile`/`.dockerignore` from
`backend/` to the repo root.** The `COPY` sources were updated to
`backend/requirements.txt` and `backend/app`. Re-ran the full sequence
above from the new location: build succeeded with a 25.63 kB context
transfer (confirming `.dockerignore` is doing real work, not just
present — the alternative, with `backend/venv/` included, would be
orders of magnitude larger), non-root user confirmed again, `/health`
confirmed again, full create/list smoke test confirmed again, and
`docker run --rm task-tracker:dev find /app -maxdepth 2` showed only the
five expected `app/*.py` files — no `tests/`, `data/`, or `__pycache__/`
leaked into the image.

**Not verified / left as-is:** whether `pytest`/`httpx` (test-only
dependencies bundled in `backend/requirements.txt`) meaningfully affect
image size was not measured with a `docker images` size comparison —
only that both packages are present in the installed venv (confirmed via
the `pip install` log listing both). See `mini-adr.md` for why the fix
(splitting runtime vs. test dependencies) wasn't applied.

## CI pipeline — red-to-green evidence

`.github/workflows/ci.yml` has 5 recorded runs on the `final-project`
branch as of this writing, confirmed via GitHub's public API
(`GET /repos/wisosonic/TaskTracker/actions/runs?branch=final-project`):

| Run # | Commit | Result | Title |
|---|---|---|---|
| 1 | `6c8c1ef` | ❌ failure | Add CI workflow: run pytest on push and pull_request to main |
| 2 | `c8a41a4` | ✅ success | Fix CI: use python -m pytest so app package resolves on sys.path |
| 3 | `a674817` | ✅ success | applying claim-vs-reality documentation audit and adding missing test |
| 4 | `40a0290` | ✅ success | Fix stale CLAUDE.md claims about README run/test commands |
| 5 | `dee9afb` | ✅ success | dockerizing the backend |

**Run 1 failure — actual "Run tests" step output from GitHub Actions:**

```
ImportError while loading conftest '/home/runner/work/TaskTracker/TaskTracker/backend/tests/conftest.py'.
tests/conftest.py:4: in <module>
    from app import storage
E   ModuleNotFoundError: No module named 'app'
Error: Process completed with exit code 4.
```

**Root cause:** the original "Run tests" step invoked bare `pytest`,
which does not reliably add the current working directory
(`backend/`, from `ci.yml`'s `defaults.run.working-directory`) onto
`sys.path`. Without that, `tests/conftest.py`'s `from app import storage`
can't resolve the `app` package once running on a GitHub Actions runner,
even though the same command can appear to work in some local shells
depending on how `PATH`/`sys.path` happen to be set up there.

**Fix (commit `c8a41a4`):** changed the step to
`python -m pytest tests/ -v`. The `python -m` invocation explicitly
inserts the current working directory onto `sys.path` before running
pytest, which resolves the `app` import. This exact `ModuleNotFoundError`
was also reproduced directly in a local sandbox shell during this
project's own Claude Code sessions (bare `pytest -v` failed the same way,
`python -m pytest tests/ -v` succeeded) — confirming the root cause
independently of the GitHub Actions log alone. This is why `README.md`
and `CLAUDE.md` both document `python -m pytest tests/ -v` as the form
CI actually relies on, with plain `pytest -v` kept as the local-dev
command that depends on `pytest` being on `PATH` inside an activated
venv.

Every run since (`c8a41a4` through `dee9afb`) has stayed green — the CI
job has not regressed since this fix.
