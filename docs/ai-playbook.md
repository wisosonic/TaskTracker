# My AI Playbook

## When I reach for AI first

- Repetitive, well-bounded work: docstrings across every route, a Dockerfile from a spec I already know, a batch of similar tests.
- Anything I can verify cheaply and immediately — I'll let AI draft a Dockerfile because I can build/run/curl it myself in two minutes and know instantly if it's wrong.
- A second pair of eyes on my own diff before I trust it, especially on something I just wrote quickly (the restructuring review in `docs/final-ai-review.md` is exactly this).

## When I do not reach for AI first

- Business-rule decisions with real consequences, like the status-transition table. I decide the rule myself first, then let AI implement it — a literal misreading of a spec here (`Done -> InProgress`) actually shipped once before I caught it.
- When I don't understand the existing code well enough yet to tell if a suggestion is even right. I read the file first.

## My non-negotiables

- No real secrets, tokens, or personal data go into a prompt or a commit — checked, not assumed (I actually searched this repo's full git history for a leaked `.env` rather than trusting that it "probably" never happened).
- Every AI-suggested change gets actually run before I trust it — a test, a `curl`, a `docker exec`, not "looks right on read."
- `app/`/`frontend/` don't change during a docs or review pass unless I can point to the exact bug or documentation mismatch that justifies it.
- If I can't explain a line, a command, or a config choice, I don't submit it.

## My review rules

- I grade findings instead of accepting a list — Useful/Noise/Wrong for code comments, Valid/False Positive/Noise for security findings. An ungraded finding is just noise with better formatting.
- I check a claim against the actual running app or the actual CI run, not against my mental model of what should happen.
- I deliberately look for what a review *didn't* mention — the manual `.env`-history check I added wasn't a gap the AI review flagged, it was a gap in the AI review itself.

## What I am still figuring out

- Whether to add lint/coverage to CI now, or keep this project "deliberately minimal" until it actually needs it.
- How much of `docs/final/`'s history to keep versus consolidate — duplicated docs have already caused two real drift bugs on this project.
- Where the line is between "AI caught something I'd have missed" (the `.dockerignore` bare-pattern bug) and "AI generated its own busywork for me to review." I don't have a clean rule for that split yet.

## Decision Card

| Task shape | My move |
|---|---|
| New feature | Write the acceptance criteria myself first; let AI draft against them, not invent them. |
| Code review | Grade every comment; verify at least one finding myself, independently. |
| Debugging | Reproduce the failure myself before asking AI to explain it — don't let its theory replace the actual traceback. |
| Infrastructure (CI/Docker) | Never trust a config diff without actually running the pipeline or build it changes. |
| Never paste | `.env` values, tokens, real user/customer data, production logs. |
| One rule | If I can't explain it, I don't ship it. |
