# Reflection

For this project I used GitHub Copilot for prompts writing, ChatGPT for 
project preparation, and Claude Code as my main AI coding assistant for the
whole stack: the FastAPI backend (models, routes, storage, business rules),
the vanilla-JS frontend, the test suite, and this documentation. I didn't
use a separate tool for any one layer — the same assistant carried context
across the whole build, from the original `/health` skeleton through
Kanban drag-and-drop, the create/edit modal, JSON-file persistence, and
finally the overdue-filter and comments features.

One moment it clearly helped: it caught real bugs on its own, before I had
to file a report. When I asked it to add status-transition validation, the
transition table it generated technically allowed `Done -> InProgress`,
which quietly contradicted an acceptance criterion from an earlier user
story. It flagged the contradiction itself and I had to explicitly ask it
to fix it — but the flag came unprompted, before I'd caught it myself.
Later, while wiring the comments modal, it noticed on its own that the new
comment `<input>` sat inside the task form and would submit the wrong form
on Enter, and fixed it before I ever saw the bug.

One moment it slowed me down: several of my feature prompts were written
from a generic template and referenced file paths and constraints that
didn't match how the project had actually evolved (e.g. `app/models/task.py`
instead of the flat `app/models.py` I'd already committed to, or "do not
add CRUD endpoints" when some endpoints already existed). Every time this
happened, the assistant paused to flag the mismatch and asked me to confirm
before writing code — the right call, but it meant re-reading and
re-deciding things I thought I'd already settled.

One place my review changed the result: the assistant proposed and
implemented the `Done -> InProgress` transition as valid by default (from a
literal reading of a spec I gave it), and it took me actually reading its
flag and telling it to fix the code — not just noting the issue — before
the transition table was corrected and locked in with a regression test.

One more moment it clearly helped, later, when I asked it to add a
Dockerfile: it didn't stop at writing the file and asserting it was
correct. It actually ran `docker build` and `docker run`, curled
`/health` against the mapped port, and `exec`'d into the container to
confirm the process was really running as the non-root user it claimed.
When I separately asked it to review that same Dockerfile for secrets,
root usage, and bloat, it went further than a read-through — it wrote a
tiny throwaway image to empirically test whether `.dockerignore`'s
patterns actually excluded a nested cache file, and caught a real bug: a
bare pattern like `__pycache__/` only matches at the build context's own
root, not nested paths, so the original file wouldn't have excluded
`backend/app/__pycache__/` at all. That's not something I would have
caught from reading the `.dockerignore` file myself; I'd have assumed it
worked because it looked like the `.gitignore` I was used to.
