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

No new automated tests were added for Overdue or Comments in this session
(not requested) — correctness was instead checked via manual `TestClient`
scripts, documented below, plus the existing suite confirming no
regression to prior behavior (status transitions, CRUD, blank-title
validation, etc.).

**Overdue — manual verification performed:**
- Invalid `due_date` string → `422`.
- Past `due_date` + status `ToDo` → `overdue: true`.
- Future `due_date` → `overdue: false`.
- No `due_date` → `overdue: false`, `due_date: null`.
- `GET /tasks?overdue=true` → only the overdue task returned.
- Moving that task to `Done` → `overdue: false` afterward.
- Confirmed `overdue` is **absent** from the on-disk `tasks.json` (read the
  file directly and checked for the key).

**Comments — manual verification performed:**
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

Two real defects were found and fixed during this project (not from a
separate, formal "intentionally break it" pass — these surfaced during
normal development and bug reports):

**1. Modal wouldn't close (CSS specificity bug)**
- **Break:** `.modal-overlay { display: flex; }` overrode the browser's
  default `[hidden] { display: none; }` rule, since a class selector beats
  an attribute selector. Reported symptom: modal open at page load, stayed
  open after creating a task, close button did nothing.
- **Fix:** added `.modal-overlay[hidden] { display: none; }`, a more
  specific selector that wins.
- **Verification:** re-read the file, confirmed the new rule was present
  and reasoned through the specificity order; the user was asked to reload
  and confirm — this is a case where automated confirmation wasn't
  possible without a browser tool.

**2. Delete action missing entirely**
- **Break:** user reported "not able to delete a task after it is
  created." Investigation found the backend `DELETE /tasks/{id}` route
  existed and passed its test, but the frontend card markup had no delete
  button and no delete handler at all — the feature had simply never been
  wired up.
- **Fix:** added a `Delete` button per card and a handler calling
  `DELETE /tasks/{id}`, updating local state and the board on success.
- **Verification:** confirmed by code inspection that the backend route
  and its test (`test_delete_existing_returns_204_no_body`) already passed
  independently of the frontend gap; the new frontend code follows the
  same error-handling pattern already used by the Edit flow.
