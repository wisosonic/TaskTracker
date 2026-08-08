# Security Review

## Scope

This is a static, read-only review of the Task Tracker learning project. It
does not include runtime, deployment, filesystem-permission, or dependency
vulnerability scanning.

## Findings

| ID | Proposed grade | Reason | Evidence used | Suggested action | Student decision to confirm |
| --- | --- | --- | --- | --- | --- |
| SEC-01 | Valid | No authentication is intentional for this learning app, but it is a production risk if exposed to untrusted users. | `app/main.py` defines mutation routes without authentication checks; `AGENTS.md` states that the API has no authentication. | Documentation note: state that the API must remain local/trusted-network only and is not production-ready. | Is this sufficient for Module 5, rather than adding auth? |
| SEC-02 | Noise | Broad CORS is real but not an independent high-severity bypass here; it is largely redundant with no authentication. | `app/main.py` configures `allow_origins=["*"]` and permits mutation methods; no credentialed CORS setting or auth mechanism was visible. | None; optionally mention alongside SEC-01. | Omit or retain as a production hardening note? |
| SEC-03 | Valid | Several persisted fields and comment collections have no visible size limits; whole-file persistence makes this a future availability concern. | `app/models.py` constrains title but not comment length or collection size; `app/storage.py` keeps all tasks in memory and rewrites the full JSON file for each mutation. | Backlog: record bounded text and comment-count limits as a future hardening item. | Does the course require this now, or is backlog treatment appropriate? |
| SEC-04 | Valid | Direct JSON writes and process-local state are acceptable for the course but risky for multi-process use. | `app/storage.py` parses the file during module load and writes directly to `app/data/tasks.json`; `AGENTS.md` notes no concurrent-writer protection. | Documentation note: explicitly label JSON persistence as single-process and not concurrency-safe. | Is the existing limitation documentation adequate, or should it be made more prominent? |
| SEC-05 | Noise | The CI gap is generic and no vulnerable dependency was identified. | `requirements.txt` pins direct dependencies; `.github/workflows/ci.yml` installs them and runs pytest only. | None; optional production backlog only. | Omit from the actionable review? |
| SEC-06 | Noise | The localhost URL is a deployment limitation, not a security issue in this local-learning project. | `frontend/index.html` sets `API_BASE_URL` to `http://localhost:8000`. | None; optional deployment note only. | Move to deployment readiness, or omit? |

## Controls observed

- `app/models.py` uses enum types and rejects unknown request fields.
- `app/main.py` returns a generic client-facing 500 for unhandled exceptions.
- `frontend/index.html` escapes task and comment values before adding them to
  card HTML.
- `Dockerfile` runs the application as a non-root user, and `.dockerignore`
  excludes `.env` files from the image build context.

## Limitations

- No runtime tests, Docker build, CI execution, or vulnerability scanner was
  run for this review.
- No deployed infrastructure, network exposure, live `.env` file, or local
  file permissions were inspected.
