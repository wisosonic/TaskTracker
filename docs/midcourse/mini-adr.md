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

## Out of scope (explicitly rejected, per constraints)

Database/ORM migration, authentication, real-time comment sync, comment
editing (only add/delete were requested), and notifications on new
comments — none of these were requested and all were explicitly excluded
by the task's own constraints.
