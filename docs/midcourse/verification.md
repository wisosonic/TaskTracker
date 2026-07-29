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

**Not executed in this session** — there is no browser automation tool
available here, so these checks were written as recommendations for the
developer to run by hand, not verified by the assistant:
- Create a task with a past due date → confirm the Overdue badge and the
  "Overdue Tasks" filter both show it; drag it to Done → confirm it drops
  out of that filter.
- Open the edit modal on a task, add/delete a comment → confirm the list
  and the card's "N comments" pill update without a full page reload.
- Create a new task while typing comments before saving → confirm they
  appear attached to the task once created.

## Behavior contract (before/after)

An 8-item behavior contract (B1–B8: column counts, priority sort,
loading/empty/error states, valid/invalid drag, modal flows) was written
earlier in this project as a pre-refactor baseline — see the contract table
produced in that session turn. **No refactor was actually carried out
against it afterward** in this session; the codebase instead moved
directly into the Overdue and Comments feature work. The contract remains
valid as a regression checklist for a future refactor and should be re-run
by hand before one is attempted.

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

Full suite re-run after both revert cycles: **32 passed**, confirming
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
