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

## Engineering standards

These hold for all implementation work, including work a domain skill drives (ui-development, the
scraper, container and migration skills). The steps below say where each one applies.

### Fit the change into the system

Before editing, and again before reporting, ask how the change fits the system it lives in: who
calls this code, who consumes what it produces, and what else assumes its current shape. That
means callers and clients (other services, an app, firmware), schemas and migrations, config and
Helm values, CI and deploy definitions, docs and READMEs, and other copies of the same file.

Make the companion changes in the same piece of work, or list each one as a follow-up in the
report. A change that works on its own but leaves a caller, a schema, a chart value or a doc
behind is not finished.

### Data access

- Prefer the project's ORM (SQLAlchemy in Python services) over raw SQL wherever it can express
  the query.
- Use raw SQL only where the ORM can't express the query or a measured performance need calls for
  it, with a comment saying which. Always parameterise it; never build it by string formatting.
- In a project with no ORM, follow its existing pattern, and propose adopting one to the user
  rather than introducing it inside an unrelated change.

### Tests

Every feature or behaviour change gets three kinds of test:

- **Unit tests** for the logic, starting from the step-1 producer notes as scenario tests.
- **Real-world run tests** against the real dependencies: testcontainers (or the project's existing
  equivalent) for databases, brokers and object stores; the installed build on a real device for
  an app; the bench rig for firmware. Unit tests and real-world tests are separate, and neither
  stands in for the other. A test against a mock of the dependency is not a real-world test.
- **Failure cases:** bad or missing input, empty data, a dependency down or timing out, a
  constraint violation, a refused request, a retry after a partial write. Assert that the failure
  is visible (an error returned or logged) and that stored state is left consistent, not only that
  nothing crashed.

Where a real-world test can't run (no Docker in CI, hardware not to hand), say so in the report as
untested. Don't relabel a mocked test as a real-world one.

---

## Step 1 — Establish scope from the code

Read the files the change touches. Then write down, explicitly, **the list of files you will
modify or create**.

Do this before writing any code, and before forming a view on how big the task is. An estimate made
from the request alone is a guess made with the least information you will ever have, and it is
consistently wrong in the direction of "this is small." The list is also what step 4 checks the
finished work against, so it has to be written down, not held in your head.

The list includes the companion changes found by asking how the change fits the system
(*Engineering standards*): the caller to update, the migration, the chart value, the doc.

**Get agreement on the approach before large work**: when the list runs past a handful of files, or
the change crosses a module, schema, or public interface boundary. Describe the approach in a few
sentences and say what it replaces. That is the whole escalation: a paragraph in the conversation,
not a spec document and not subagents.

**Never pick a smaller solution to avoid asking.** Size decides whether to ask, not which solution to
propose. Propose the best one, even if it rewrites half the project.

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
assumptions got wrong. Then add the real-world run tests and the failure cases (*Engineering
standards*), and keep to its data-access rule.

Do the work yourself. Delegating to a subagent costs a cold start and re-derivation of context you
already hold — only worth it for genuinely independent, parallelisable work.

## Step 3 — Verify what the change touches

Run the check that actually exercises the change: tests (the real-world run tests included), a
build, a smoke test, or driving the app.

**Verify the change's surroundings, not just the lines you wrote.** The recurring failure is
checking that the new code works while never checking what it sits next to — the caller, the
sibling config, the hook it shadows, the integration it feeds. Name explicitly what you verified
and what you did not.

## Step 3b — Review your own diff before anyone else sees it

Before opening a PR (or reporting the work done when there is no PR), review the diff in two
passes. The user and any outside reviewer should see the second draft, not the first.

1. **Correctness:** run the `code-review` skill on the branch or diff at **medium** effort, fix
   what is real, and re-run the step-3 check. Skip only for a single focused edit with no
   consumed inputs.
2. **Quality:** run the `code-quality-review` skill on the final diff, after the correctness fixes,
   since those are edits too. Apply its fix-now list, re-run the step-3 check, and carry its
   recommend list into the PR or the report. This pass always runs: a one-line change can still
   import something twice.

Note in the PR that both passes ran and what each changed.

## Step 4 — Completion checklist

Do not report the task complete until every line below is true. State each one:

1. **Every file in the step-1 list** is either modified as intended, or explicitly named as dropped
   and why.
2. **The step-3 check ran**, and you can name it and its actual result — not "should work."
   The step-3b correctness pass ran (or was legitimately skipped) and the quality pass ran; their
   fixes are in, and the quality recommendations are listed for the user.
3. **The change fits the system:** each companion change is made, or listed as a follow-up.
4. **Tests cover all three kinds** (unit, real-world, failure), or each missing kind is named
   with the reason.
5. **Nothing crept in beyond what step 1 scoped.** If the change grew, say so.
6. **The working tree is committed** (CONVENTIONS.md §9 — commit even if unfinished; a WIP commit
   beats a dirty tree) and pushed.
7. **Documentation closure**, where it applies:
   - `docs/issues/YYYY_MM_DD_<slug>.md` for any error that needed non-obvious debugging, or any
     dependency/config/integration behaviour that was not evident from the code.
   - A note via `wsnote add <scope> "<title>" "<body>" --tags a,b`, carrying `--source` when it
     distils a longer doc. One note maximum, and only if it would change how a future similar task
     is approached.
8. **State what you did not do** — untested paths, deferred cases, assumptions made.

A single focused edit with no debugging and no surprises can skip item 7, and only item 7.
