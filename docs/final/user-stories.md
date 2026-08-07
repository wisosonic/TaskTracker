# User Stories

## Feature: Overdue Date Filter

**US-1 — Set a due date on a task**
As a user, I want to set an optional due date on a task so I can track deadlines.
- AC1: `due_date` is optional on create and update.
- AC2: Must be a valid ISO date (`YYYY-MM-DD`); invalid format returns `422`.
- AC3: Omitting it or setting it to `null` leaves the task with no due date.

**US-2 — See overdue tasks flagged**
As a user, I want tasks past their due date flagged as overdue so I know what needs attention.
- AC1: `overdue = true` only when `due_date < today` **and** `status != Done`.
- AC2: A task moved to `Done` is never shown as overdue, regardless of `due_date`.
- AC3: `overdue` is computed fresh on every response, never read from stored data.

**US-3 — Filter the board to overdue tasks**
As a user, I want a one-click filter to see only overdue tasks.
- AC1: `GET /tasks?overdue=true` returns only tasks where `overdue` is true.
- AC2: Clicking "Overdue Tasks" in the UI re-fetches using that query param.

**US-4 — See upcoming tasks**
As a user, I want to see tasks due in the future so I can plan ahead.
- AC1: "Upcoming" shows tasks with `due_date` strictly after today.
- AC2: Tasks with no `due_date` never appear under "Upcoming".

**US-5 — Overdue status updates on completion**
As a user, when I complete an overdue task, I expect it to stop being flagged.
- AC1: Dragging or editing a task to `Done` clears `overdue` on the next board refresh.

**AI assumption corrected:** the request's own "Tasks" summary said *"Overdue should be computed in the UI,"* but its detailed spec required a server-side `?overdue=true` filter — which is impossible if only the browser knows what's overdue. I flagged this contradiction and implemented `overdue` as a value computed by the backend on every response (never stored), with the frontend only displaying it. This was decided during implementation, not requested a second time — see `mini-adr.md`.

## Feature: Task Comments

**US-6 — Add a comment to a task**
As a user, I want to add a comment to a task to leave notes for myself or teammates.
- AC1: `POST /tasks/{id}/comments` with `{"text": "..."}`.
- AC2: Text is trimmed; blank/whitespace-only text returns `422` with `"Comment text is required and cannot be blank"`.
- AC3: Adding a comment to a nonexistent task returns `404`.

**US-7 — Read comments in order**
As a user, I want to see a task's comments in the order they were written.
- AC1: Comments are always appended, never reordered — oldest first.
- AC2: Each comment has a unique integer `id`, scoped to that task (not global).

**US-8 — Delete a comment**
As a user, I want to remove a comment I no longer need.
- AC1: `DELETE /tasks/{id}/comments/{comment_id}` removes just that comment.
- AC2: Unknown `comment_id` returns `404`; unknown `task_id` returns `404`.

**US-9 — See comment count at a glance**
As a user, I want to see how many comments a task has without opening it.
- AC1: Each card shows a "N comments" pill when the count is greater than 0.
- AC2: The count is computed server-side (`comments_count`), not counted client-side.

**US-10 — Seed comments while creating a task**
As a user, I want to optionally add comments while creating a new task.
- AC1: `POST /tasks` accepts an optional `comments: [{"text": "..."}]` list.
- AC2: Each seeded comment gets a sequential id starting at 1.

**AI assumption corrected:** the phrase *"Support updating/removing comments"* could naively read as "add `comments` to the existing `PATCH /tasks/{id}` body." I deliberately did **not** do that — mixing a bulk-replace field into `TaskUpdate` alongside dedicated add/delete endpoints would create two inconsistent ways to mutate the same list. Comments are managed exclusively through `POST/DELETE /tasks/{id}/comments[/{comment_id}]`.

## Feature: Containerized Local Run

**US-11 — Run the backend without setting up a Python environment**
As a developer, I want to build and run the backend in a container so I can start it without creating a venv or installing dependencies directly on my machine.
- AC1: `docker build -t task-tracker:dev .` from the repo root produces a runnable image.
- AC2: `docker run -d -p 8000:8000 task-tracker:dev` serves the same API as running `uvicorn` directly — `GET /health` returns the same response shape.
- AC3: The container process runs as a non-root user, not root.

**US-12 — Trust that the image doesn't leak local files**
As a developer, I want confidence that my local `.env`, `.git` history, and Python caches never end up inside a built image.
- AC1: `.dockerignore` excludes `.env`, `.git`, virtual environments, and Python caches at any depth, not just at the build context's root.
- AC2: The Dockerfile only copies `backend/requirements.txt` and `backend/app` — nothing else in the repo is ever copied in, regardless of `.dockerignore`.

**AI assumption corrected:** the first `.dockerignore` draft assumed patterns like `__pycache__/` (borrowed from the project's `.gitignore`, which git matches recursively by default) would behave the same way for Docker. An empirical test proved otherwise — a bare pattern only matches at the build context's own root, not nested paths like `backend/app/__pycache__/` — before the file was finalized with `**/` prefixes throughout. See `mini-adr.md` and `verification.md` for the test that caught this.
