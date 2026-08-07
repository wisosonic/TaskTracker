# Final AI Review — Module 4 Task Tracker

> Migrated from `docs/final/ai-review-triage.md` (primary source): its
> findings table and "checked and found clean" list are expanded here
> into a full engineering assessment, per this document's required
> structure. Where a required section had no corresponding finding in
> the triage doc (e.g. Performance), it's marked "Not available" rather
> than invented. See the migration report at the bottom for exactly
> what was reused vs. newly written.

## Executive summary

The Task Tracker is a small, deliberately-scoped FastAPI + vanilla-JS
learning project with a clean route/model/business-rule/storage
separation, a 41-test suite, working CI, and a verified Docker
packaging path. The most notable finding across every review pass in
this project's history is *methodological*, not a code defect: claims
were repeatedly checked against real execution (running the app, running
`docker build`/`docker run`, reproducing the exact CI failure locally)
rather than accepted on inspection alone, and this practice caught real
issues — a stale `CLAUDE.md` claim, a missing regression test, a
`.dockerignore` pattern bug — that a read-through alone would have
missed. The codebase itself has no confirmed correctness defects at
review time; the open items are documentation drift (now fixed) and
scope-limited technical debt (unresolved by choice, not oversight).

## Overall project score

**Solid for a learning project; not production-grade — by design, not
by neglect.** This isn't a single letter grade so much as two axes: as
a *course deliverable* demonstrating REST API design, validation,
testing discipline, and containerization, it's strong — the project
explicitly tests its own failure modes (break tests, manual browser
contract checks, CI red→green with a root-caused fix) rather than just
asserting success. As *production software*, it's intentionally
incomplete — no auth, no database, no deployment pipeline — which the
project's own docs (`README.md`, `CLAUDE.md`) state plainly rather than
overselling.

## Architecture review

*(Reused from `CLAUDE.md`'s architecture summary — not originally part
of `ai-review-triage.md`, but the most direct source for this section.)*

Backend (`backend/app/`) has a clean separation of concerns: `main.py`
holds every route and stays thin (validate via the payload model, call
`storage`, call `business_rules.to_task_out`, return); `models.py` holds
Pydantic request/response models (`TaskCreate`/`TaskUpdate` with
`extra="forbid"`, `TaskResponse` as the persisted shape, `TaskOut`
adding response-only computed fields); `business_rules.py` is the
**only** module with domain logic (the status-transition whitelist,
`compute_overdue()`); `storage.py` is JSON-file persistence behind an
in-memory dict. This is a reasonable architecture for the project's
actual scale — there's no premature abstraction (no repository
interfaces, no service layer) and no missing separation (business rules
aren't scattered across routes).

## Code quality review

- **Correctness, checked and clean**: `TaskUpdate`'s field validators
  correctly rely on Pydantic v2's `validate_default=False` default, so
  they only fire on an *explicit* `null`, not an omitted field —
  confirmed by reading the code and cross-checking
  `test_patch_partial_update_keeps_other_fields`.
- **Scope discipline, checked and clean**: no new dependencies were
  added to `requirements.txt` and no auth/database/deployment code was
  introduced during the reviewed branch — consistent with `CLAUDE.md`'s
  "Do not" list.
- **Docstring coverage**: every public function and route handler has a
  Google-style docstring, generated and then audited against the actual
  code (see the Documentation review below) rather than left unchecked.
- **No linter/formatter/type-checker configured** — the one clear code
  quality gap. Nothing currently catches a style or type inconsistency
  automatically.

## Testing review

- `conftest.py`'s `_reset_storage` autouse fixture calls
  `storage._reset()` before and after every test, preventing state
  leakage between tests despite `storage._tasks` being a module-level
  singleton loaded once at import — checked and confirmed correct.
- 41 tests pass, built incrementally from an 18-test baseline as
  features were added, plus a documentation-audit-driven regression
  test for a previously-uncovered behavior (empty-`PATCH`-body no-op).
- Three deliberate break-test cycles (defect injected → failure
  reproduced with real output → reverted → pass reconfirmed) prove the
  suite actually catches the regressions it claims to, rather than just
  existing.
- Manual browser verification (8-item behavior contract, Playwright
  against a live instance) covers UI states that unit tests can't
  reach (loading banners, drag-and-drop, modal dismissal).

## Documentation review

*(Reused from `documentation-audit.md`'s findings, cross-referenced with
`ai-review-triage.md`'s own docs-category findings.)*

Two review passes targeted documentation specifically:

1. A claim-vs-reality audit of docstrings/README against the code found
   3 issues (a missing status-code note, an unverified-but-accurate
   internal-framework claim, and a test gap) — 2 fixed, 1 confirmed
   accurate on manual verification.
2. A branch-diff review separately caught 2 stale `CLAUDE.md` claims
   about `README.md`'s run/test commands (both written against an
   earlier README revision, not updated when README was later
   rewritten) — both fixed.

Both passes also explicitly confirmed a list of claims as *accurate*
(status codes, the status-transition whitelist, schema names, run/test
commands) — the review process wasn't only issue-hunting, it also
validated what was already correct.

## Security review

*(Reused from the project's Docker security review — not originally
part of `ai-review-triage.md`, but the most direct existing security
evidence.)*

- No secrets are copied into the Docker image (`.env` never referenced
  by any `COPY`, and `.dockerignore` excludes it from the build context
  regardless).
- The container runs as a non-root user (`app`, `uid=999`), confirmed by
  actually running the container and checking `whoami`/`id`, not by
  reading the Dockerfile alone.
- The base image is pinned to `python:3.11-slim`, never `latest`.
- CORS is wide open (`allow_origins=["*"]`) — a deliberate, documented
  choice for local frontend flexibility, not an oversight, but it would
  be a real risk if this app were ever exposed beyond localhost/a
  trusted network.
- No auth on any route — by design for this learning project, but worth
  restating plainly in a security review: this API should not be
  exposed to an untrusted network as-is.

## Performance review

**Not available.** No load testing, latency measurement, or profiling
was performed anywhere in this project's history — nothing in the
existing documentation supports a performance assessment, so none is
invented here.

## Maintainability

- The single-domain-logic-module rule (`business_rules.py` is the
  *only* place status-transition/overdue logic lives) keeps behavior
  discoverable — a future contributor knows exactly where to look for
  business rules rather than hunting across routes.
- Thin routes (`main.py`) mean adding a new endpoint follows an
  established, consistent pattern (validate → call storage → call
  `to_task_out` → return).
- The documentation set is extensive relative to the codebase's size
  (`CLAUDE.md`, `README.md`, and multiple `docs/final/` files), which
  helps a new contributor or AI assistant orient quickly, but also
  means documentation drift (see Technical debt) is a real, demonstrated
  risk that needs active upkeep.

## Technical debt

- `backend/requirements.txt` bundles runtime dependencies (`fastapi`,
  `uvicorn`, `pydantic`, `python-dotenv`) together with test-only ones
  (`pytest`, `httpx`), causing the Docker runtime image to ship
  unnecessary packages. Identified, not fixed, to avoid changing the
  requirements file's meaning for existing setup/CI instructions without
  being asked.
- No lint, format, or coverage enforcement in CI.
- `docs/final/*.md` and `docs/midcourse/*.md` contained large amounts of
  duplicated content (confirmed byte-identical for at least one file) —
  a documentation-drift risk, not a code risk, but a real one: it's what
  caused the two stale `CLAUDE.md` claims found in this same review
  cycle.

## Risks

- **Documentation drift** is the demonstrated, recurring risk in this
  project — not a hypothetical one. It already caused two real
  inaccuracies (both fixed) and is actively mitigated by treating
  `docs/final/` as the single canonical target going forward.
- **Python-version assumption unconfirmed**: CI and local dev both pin
  3.11, but whether the Module 4 grading environment matches that has
  not been checked.
- **No branch-protection enforcement was originally unverified**;
  confirmed since (a required-status-check rule is configured on
  `main`), reducing this from a real risk to a resolved one.
- **Single-process, single-file persistence** has no concurrent-writer
  safety — not a risk for a learning project's actual usage pattern, but
  worth naming plainly rather than leaving implicit.

## Recommendations

1. Split `backend/requirements.txt` into runtime and test/dev
   dependency files, and point the Dockerfile's builder stage at only
   the runtime one.
2. Add a lint/format step (e.g. `ruff`) to CI now that the documentation
   and docstring surface has grown substantially.
3. Confirm whether the Module 4 grading environment's Python version
   matches the pinned 3.11.
4. Continue treating `docs/final/` (or, after this migration, the
   top-level `docs/` files) as the single source of truth to avoid
   reintroducing the duplication that caused documentation drift before.

## Final release verdict

**Approved as a Module 4 learning-project submission.** The codebase,
tests, CI, and Docker packaging are in a demonstrably verified state —
not just written, but run and checked. It is correctly and explicitly
**not** presented as production-ready, and the review process found
no evidence that it's being treated as more capable than it actually
is. Outstanding items (dependency split, lint/coverage, Python-version
confirmation) are real but scoped and already tracked, not blocking for
a course deliverable.
