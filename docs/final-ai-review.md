# Final AI Review and Ownership Evidence

## AGENTS.md guardrails

- **Repo-specific stack and commands included:** yes — `AGENTS.md` §"Technology stack" names the exact pinned versions (FastAPI 0.115.6, Pydantic 2.10.4, Uvicorn 0.34.0, pytest 8.3.4, httpx 0.28.1) and §"Supported commands" gives the exact backend/frontend/test/Docker commands for this repo, not generic advice.
- **Docs-first/read-first guardrail included:** yes — §"Module 5 guardrails" states "Start with read-only analysis by default" and "When making repository claims, cite files actually inspected," and §"Security and governance" repeats "Cite inspected files for repository findings and distinguish evidence from assumptions."
- **Unexpected app/frontend edits rule included:** yes — §"Module 5 guardrails": "By default, edit files only under `docs/`; any change outside `docs/` requires explicit user approval" and "Do not modify `app/` unless the user explicitly authorizes one specific, minimal fix."

One gap found and closed during this review: `AGENTS.md` never mentioned CI at all. Added a short "Continuous integration" subsection (workflow file, test command, no build/lint/deploy step, branch-protection note) so the commands section isn't silently missing one of the project's actual release checks.

## AI code review mini-log

Reviewed diff: commit `f5a2b3e` ("moving backend/ directory content to the main folder") — the restructuring that flattened `backend/app`, `backend/tests`, `backend/requirements.txt` up to the repo root and updated `Dockerfile`/`.github/workflows/ci.yml`/`.dockerignore` to match.

| AI comment | Grade | Reason | Verification or decision |
|---|---|---|---|
| Removing `defaults.run.working-directory: backend` from `ci.yml` is correct and necessary, since `app`/`tests`/`requirements.txt` no longer live under `backend/`. | Useful | The diff would silently point CI at a directory that no longer exists without this removal. | Confirmed by checking the actual CI run for this exact commit: [run #7](https://github.com/wisosonic/TaskTracker/actions/runs/31251305370) — success. |
| The `Dockerfile`'s two `COPY` path fixes (`backend/requirements.txt` → `requirements.txt`, `backend/app` → `app`) match the new build context, but a rename-only diff doesn't prove the image still builds and runs after the move. | Useful | A path fix that looks obviously correct can still hide a build failure (e.g. a missed reference) until actually built. | Closed the gap myself: rebuilt the image fresh, ran the container, curled `/health` (200), and checked the non-root user — see `docs/release-evidence.md` "Docker evidence." |
| Removing `working-directory: backend` could break other steps that assumed a `backend/`-relative path, such as an artifact-upload step. | Wrong | `.github/workflows/ci.yml` has exactly two steps (install dependencies, run tests) and neither references any other backend-relative path — there's no artifact/upload step in this workflow at all. | Read `.github/workflows/ci.yml` directly (28 lines) to confirm; the concern doesn't apply to this file. |
| `.env.example`'s rename (`backend/.env.example` → `.env.example`) is a pure rename with zero content changes, so there's nothing to review there. | Noise | Technically accurate, but flags a file that was never at risk — `git show` confirms 0 line changes, and the content (`PORT=8000`, `APP_ENV=development`) has never contained anything secret. | No action; recorded only to show the comment was actually checked, not skipped. |

## AI security mini-review

Reusing and re-grading `docs/final/security-review.md`'s findings (a prior read-only static review of this repo) against the required Valid/False Positive/Noise scale.

| Finding | File evidence | Grade | Reason | Next action |
|---|---|---|---|---|
| No authentication on any route — acceptable for this learning app, but a real risk if ever exposed to an untrusted network. | `app/main.py` defines all mutation routes with no auth check; `AGENTS.md` states the API has no authentication. | Valid | Confirmed directly by reading `app/main.py` — no dependency, header check, or middleware gates any route. | Documented plainly in `README.md` §9 and `AGENTS.md` §"Security and governance"; no code change (out of scope per Rule 3 — no auth feature). |
| Broad CORS (`allow_origins=["*"]`) is real but low-independent-severity given there's no auth to bypass in the first place. | `app/main.py`'s `CORSMiddleware` config. | Noise | Accurate, but redundant with the no-auth finding above — it doesn't add a new actionable risk on its own. | None; kept as a one-line note alongside the no-auth finding, not a separate action item. |
| No length/size limits on comment text or the comment list; full-file JSON rewrite on every mutation is a future availability concern at scale. | `app/models.py` (title is bounded at 200 chars; comment text is not) and `app/storage.py` (`_save_tasks()` rewrites the whole file every time). | Valid | Confirmed by reading both files — title has an explicit length check, comment text does not. | Recorded as a backlog item in `docs/release-evidence.md` "Outstanding issues"; not fixed now — no report of this actually causing a problem, and fixing it would be a validation-rule change outside this module's bounded scope. |
| The frontend hardcodes `API_BASE_URL` to `http://localhost:8000`. | `frontend/index.html`. | Noise | This is a deployment/portability limitation, not a security vulnerability — it doesn't expose anything that isn't already documented as local-only. | None. |

## Manual security check

Ran an independent check the AI security review above never mentioned: whether a **real** `.env` (as opposed to the checked-in `.env.example` template) was ever committed to this repo's git history, at any point, on any branch.

```
git ls-files | grep -iE "^\.env$|^\.env\.[a-z]+$"        # only .env.example tracked
git log --all --full-history --diff-filter=A -- .env      # no output — never added
git log --all --oneline -- "*.env"                        # no output
```

Result: no real `.env` file has ever been added to this repository, at any commit, on any branch. `.env.example` (the only tracked `env`-shaped file) contains only `PORT=8000` and `APP_ENV=development` — no secrets. `.gitignore` also excludes `.env` going forward. Nothing new was found, but this closes a real gap the AI review didn't check: a security review of the *current* tree can miss a secret that was committed once and later deleted but still sits in history.

## One AI output I rejected or corrected

Earlier in this project (documented in `docs/final/reflection.md` and `docs/final/mini-adr.md`), when asked to add status-transition validation, the AI-generated transition table allowed `Done -> InProgress` by default, from a literal reading of the spec I'd given it — which quietly contradicted an acceptance criterion from an earlier user story (`docs/final/user-stories.md`) requiring that a task never leave `Done`. I caught this on review, told the AI to fix it, and it corrected `business_rules.py::VALID_TRANSITIONS` to only allow `ToDo -> InProgress` and `InProgress -> Done`, with a regression test (`test_patch_invalid_transition_done_to_inprogress_returns_422`) added to lock it in. I didn't just note the issue — I required the code to change before accepting it, and the fix has held (verified again in this review's own baseline run: 41/41 tests pass, including that regression test).

## Three AI usage rules

1. **Never paste:** real `.env` values, API keys/tokens, production logs, or actual customer/personal data into any AI tool — this repo's `.env.example` only ever contains placeholder config (`PORT`, `APP_ENV`), confirmed above never to have held anything else.
2. **Always verify:** run the actual command, hit the actual endpoint, or build/run the actual container before accepting a claim about behavior — every entry in `docs/release-evidence.md`'s claim-vs-reality log was checked live against this repo today, not assumed from an earlier module's notes.
3. **Record AI contributions by:** keeping `docs/final/prompt-log.md` and `docs/final/verification.md` up to date with what was asked and what was actually checked, and grading review/security findings (as above) rather than accepting them as a flat list.

## Ownership statement

I'm comfortable submitting this repo as my own work because every claim in this document traces to a command I actually ran today — the test suite, the live `/health` and `PATCH`/`DELETE` checks, the Docker build and non-root check, and the git-history search for a leaked `.env` — not to something an AI assistant asserted and I copied forward. Where AI tools (Claude Code and Codex, both visible in this repo's `.claude`/`.codex`/`.agents` directories and commit history) proposed code, docs, or review findings, I graded them here with reasons rather than accepting them as a flat list, and I can point to a specific case (`Done -> InProgress`) where I rejected an AI's default behavior and required a fix before it shipped. The project stayed inside its stated scope — no auth, no database, no new product features were added during this final pass, and the one structural change to `app/`'s location was a path-only rename (confirmed via `git show f5a2b3e`, zero content lines changed) rather than a logic change. I can explain every command, config choice, and file in this submission if asked.
