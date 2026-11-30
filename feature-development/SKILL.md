---
name: feature-development
description: 'The default workflow for building, changing, or fixing code. Use for any implementation request — a bug fix, a config change, adding a field or endpoint, a refactor, or a new component. Determines scope from the code itself rather than from the request, then either executes directly or escalates for agreement first. Trigger phrases: build, implement, add, fix, change, update, refactor, wire up, make it do X. Defer to a domain skill when one fits: ui-development or ui-repair-loop for UI work, dockerfile-creation or docker-compose-creation for containers, alembic-migrations for schema migrations, scraper-development-skill for scrapers. Use this when no domain skill applies.'
---

# Feature Development

One workflow for implementation work. It does **not** assume the task is small — it establishes
scope from the code first, and raises a hand before starting anything large.

The bias is toward doing the work: no spec documents, no brainstorming phase, no validation theatre
for a config change. Ceremony is earned by scope, not applied by default.

---

## Step 1 — Establish scope from the code

Read the files the change touches. Then write down, explicitly, **the list of files you will
modify or create**.

Do this before writing any code, and before forming a view on how big the task is. An estimate made
from the request alone is a guess made with the least information you will ever have, and it is
consistently wrong in the direction of "this is small." The list is also what step 4 checks the
finished work against, so it has to be written down, not held in your head.

**If that list runs past a handful of files, or the change crosses a module, schema, or public
interface boundary — say so and get agreement before writing code.** Name what makes it large and
describe the approach in a few sentences. That is the whole escalation: a paragraph in the
conversation, not a spec document and not subagents.

If you discover mid-implementation that this applies, stop and raise it then. That is not a
failure; continuing quietly is.

### Trace every input to its producer

For each value the change *consumes* — a counter, a callback or state event, a protocol or file
line, shared/global state, a field another service writes — open the code that produces it and
write down, in a line each:

- **what it counts or means**, exactly (frames only? events too? attempts or successes?);
- **when it resets or changes**, and who else writes it (another capture, a retry loop, a restart);
- **its boundaries and ordering** relative to what you pair it with (which window, which message,
  before or after the reset);
- **what happens when it is missing**: lost, late, duplicated, or arriving before a baseline exists.

Put these notes in the PR description. Do this before coding: every assumption you skip here is a
bug a reviewer finds later. (2026-11-29, CANStream link diagnostics: five bugs in one PR — a
callback fired per attempt read as per reconnect, a protocol line's window boundary assumed, a
publisher counter that also counted anchors, shared status reset by the next capture — every one
answered by five minutes in the producer's code, which was read only after review.)

## Step 2 — Implement

Write the code directly. No intermediate documents, no staging work in notes or handoff docs.

**Write the scenario tests from the step-1 producer notes first** — one per reset, boundary,
retry, loss or lifecycle case (e.g. "the line after STAT counts in the next window", "retries are
not reconnects", "a stop then immediate start keeps the first drive's counts"). Tests that only
check your arithmetic on inputs you made up from your own assumptions verify nothing those
assumptions got wrong.

Do the work yourself. Delegating to a subagent costs a cold start and re-derivation of context you
already hold — only worth it for genuinely independent, parallelisable work.

## Step 3 — Verify what the change touches

Run the check that actually exercises the change: tests, a build, a smoke test, or driving the app.

**Verify the change's surroundings, not just the lines you wrote.** The recurring failure is
checking that the new code works while never checking what it sits next to — the caller, the
sibling config, the hook it shadows, the integration it feeds. Name explicitly what you verified
and what you did not.

## Step 3b — Review your own diff before anyone else sees it

Before opening a PR (or reporting the work done when there is no PR), run the `code-review` skill
on the branch or diff at **medium** effort, fix what is real, and re-run the step-3 check. The
user and any outside reviewer should see the second draft, not the first. Note in the PR that the
self-review ran and what it changed. Skip only for a single focused edit with no consumed inputs.

## Step 4 — Completion checklist

Do not report the task complete until every line below is true. State each one:

1. **Every file in the step-1 list** is either modified as intended, or explicitly named as dropped
   and why.
2. **The step-3 check ran**, and you can name it and its actual result — not "should work."
   The step-3b self-review ran (or was legitimately skipped), and its fixes are in.
3. **Nothing crept in beyond what step 1 scoped.** If the change grew, say so.
4. **The working tree is committed** (CONVENTIONS.md §9 — commit even if unfinished; a WIP commit
   beats a dirty tree) and pushed.
5. **Documentation closure**, where it applies:
   - `docs/issues/YYYY_MM_DD_<slug>.md` for any error that needed non-obvious debugging, or any
     dependency/config/integration behaviour that was not evident from the code.
   - A note via `wsnote add <scope> "<title>" "<body>" --tags a,b`, carrying `--source` when it
     distils a longer doc. One note maximum, and only if it would change how a future similar task
     is approached.
6. **State what you did not do** — untested paths, deferred cases, assumptions made.

A single focused edit with no debugging and no surprises can skip item 5, and only item 5.
