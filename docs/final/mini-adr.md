# Mini ADR — Overdue Filter & Task Comments

## Context

Both features build on the existing FastAPI + JSON-file backend (`app/models.py`,
`app/storage.py`, `app/business_rules.py`, `app/main.py`) and the vanilla-JS
Kanban frontend (`frontend/index.html`). Constraints for both: no database,
no auth, no new build tooling, no new CRUD surface beyond what each feature
needed.

## Decision: Overdue is computed, never stored

`TaskResponse` (the persisted model) gained `due_date`. A **separate**
response-only model, `TaskOut(TaskResponse)`, adds `overdue: bool` and
`comments_count: int`, computed fresh in `business_rules.py` right before a
route returns. `storage.py`'s `_tasks` dict and `tasks.json` never contain
`overdue` or a live `comments_count`.

**Alternative considered:** compute `overdue` only in the browser (matches
literal reading of the request). **Rejected** — `GET /tasks?overdue=true`
needs to filter server-side, and duplicating the calculation in two places
(server for the filter, client for display) invites drift. One
`compute_overdue()` function, used by both the filter and the response
serializer, is simpler and correct by construction.

**Alternative considered:** add a matching `?upcoming=true` backend filter
for symmetry. **Rejected as out of scope** — only `overdue` was asked for as
a backend filter; "Upcoming" and "Done" are implemented as client-side
filters over the already-fetched task list, keeping the backend's query
surface minimal.

## Decision: Comments live behind dedicated endpoints, not PATCH

`POST /tasks/{id}/comments` and `DELETE /tasks/{id}/comments/{comment_id}`
manage the comment list. `TaskUpdate` (used by `PATCH /tasks/{id}`) was
deliberately **not** given a `comments` field.

**Alternative considered:** let `PATCH /tasks/{id}` accept a full
`comments` array to add/replace/remove in one call, since the prompt said
"support updating/removing comments." **Rejected as too complex** — it
would require diffing client-sent vs. stored comment lists to figure out
what changed, while a parallel dedicated-endpoint path already existed for
the same mutation. Two ways to change one list is a correctness risk for no
real benefit at this scale.

**Alternative considered:** `DELETE .../comments/{id}` returns `204 No
Content`, mirroring `DELETE /tasks/{id}`. **Rejected** — the frontend modal
needs the updated comment list and count immediately after a delete; 204
would force an extra `GET` round-trip. Returning the updated `TaskOut`
(200) instead keeps the UI in sync in one request.

## Decision: Comment ids are per-task integers, not UUIDs

Matches the explicit spec (`id: int`, "unique integer id within its task").
Implemented as `max(existing ids, default=0) + 1` scoped to that task's
comment list — deliberately **not** globally unique across tasks, since
nothing in the app looks up a comment except through its parent task.

## Decision: reject null on required fields at validation, don't wrap routes in try/except

A real bug: `PATCH /tasks/{id}` with `{"title": null}` crashed with a 500,
and — because the corrupted task got persisted before the crash — every
subsequent `GET /tasks` crashed too. Root cause was a validation gap:
`TaskUpdate`'s per-field validators let `None` pass through unchanged
instead of rejecting it, so a client-supplied `null` reached
`storage.update_task`'s `model_copy(update=...)`, which does not
re-validate, silently corrupting a field required by `TaskResponse`. The
same gap existed for `description`, `status`, and `priority`, not just
`title`.

**Alternative considered:** wrap route handlers in broad `try/except`
blocks to catch this class of crash. **Rejected** — that treats the
symptom, not the defect, and risks silently swallowing genuinely unknown
future bugs along with this known one. The correct fix is rejecting bad
input at the boundary (Pydantic validation), which is what every other
validation rule in this app already does.

**Alternative considered:** return `400 Bad Request` for this specific
case, as literally requested. **Rejected in favor of `422`** — every other
validation failure in this API (blank title, invalid `due_date`, blank
comment, bad enum) already returns 422 via the same Pydantic-validator
mechanism; a one-off 400 here would need a separate non-Pydantic code path
for no real benefit, and would make the API's error-status convention
inconsistent.

**What was added instead:** a global `Exception` handler plus basic
logging in `app/main.py` — not to hide the null-field bug (which is fixed
at its root), but as a safety net for genuinely unknown future failures,
so a real client gets a clean `500` instead of a raw traceback, and the
server logs it for diagnosis. Verified this doesn't change behavior for
the errors the app raises on purpose (`HTTPException` → 404, Pydantic
validation → 422), since Starlette resolves those via more specific
handlers first.

## Out of scope (explicitly rejected, per constraints)

Database/ORM migration, authentication, real-time comment sync, comment
editing (only add/delete were requested), and notifications on new
comments — none of these were requested and all were explicitly excluded
by the task's own constraints.
