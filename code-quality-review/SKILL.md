---
name: code-quality-review
description: 'Review a change for code quality, not correctness: duplicate or unused imports, formatting broken by partial edits, duplicated code, unused or dead code, leftovers, and clean-up opportunities. Runs by default at the end of feature-development and ui-development, after the correctness review and before the PR or the final report. Also use when the user asks for a quality, tidiness or clean-up review of a diff, branch or PR. Does not hunt bugs: that is code-review.'
---

# Code Quality Review

A quality pass over a finished change. It asks whether the code is clean, not whether it works
(code-review covers correctness). It runs last, because the fixes from every earlier step are
edits too, and edits are where quality breaks.

This skill is meant to be tuned. When a quality problem gets past it, add a check to the right
category and a line to the tuning log at the end.

---

## Step 1 — Gather the change

- **The diff:** `git diff <base>...HEAD` plus anything uncommitted (`git diff HEAD`). `<base>` is
  the PR's base, or the branch point (`git merge-base origin/main HEAD`).
- **The touched files, read whole**, not just their hunks. Partial edits break code outside the
  hunk: an import added a second time, a block left behind after a move, a brace closed in the
  wrong place.

## Step 2 — Run the project's own tools

Mechanical problems are found by tools, not by reading. Run what the project already has, on the
touched files:

| Kind | Examples |
|---|---|
| Formatter, in check mode | `ruff format --check`, `black --check`, `prettier --check`, `gofmt -l`, `cargo fmt --check`, ktlint or spotless |
| Unused and duplicate names | `ruff check --select F401,F811,F841`, eslint (`no-unused-vars`, `no-duplicate-imports`), Android lint, `go vet`, `cargo clippy`, `tsc --noEmit` |
| Build or type check | whatever the project's tests and build already run |

- Use the project's configuration. Don't add a tool, or change lint settings to make a finding go
  away, without the user's agreement.
- With no formatter, check that the new code matches the file around it.
- Record which tools ran, and which kinds of check the project has no tool for.

## Step 3 — Read the change against the checklist

### 1. Imports
- Duplicates, including the same symbol imported twice in different forms.
- Unused ones, including those the change made unused: the old code path is gone, its import stayed.
- Imports added mid-file, or out of the file's existing order and grouping.

### 2. Edit damage
- Indentation or nesting that no longer matches the structure.
- A block that appears twice: an edit applied on top of an earlier one.
- Fragments left behind: a dangling line, a half-deleted statement, a comment or docstring above
  code that has moved.
- An identifier renamed in some places but not others: code, strings, tests, docs, config keys.
- Whitespace noise: trailing spaces, mixed tabs and spaces, changed line endings, a lost final newline.

### 3. Duplication
- New code that repeats existing code. Search the repository for an existing helper before
  accepting a new one: grep for the operation, not only for a likely name.
- Copy-paste between the new functions. Tests may repeat set-up for readability; flag only
  copy-paste that hides what differs between the cases.
- The same literal (a URL, a threshold, a key name) written out in more than one place.

### 4. Unused and dead code
- Functions, parameters, variables, constants, classes or files that nothing uses.
- Code the change made obsolete: the path it replaced, a fallback that can no longer be reached,
  a flag that is now always on.
- Commented-out code, and debug leftovers: prints, temporary logging, sleeps, hard-coded test values.
- TODOs added without saying what is left and why.

### 5. Clean-up opportunities
- A function that has grown past one job; nesting that a guard clause would flatten.
- Names that no longer say what the thing is or does.
- Magic numbers that deserve a named constant.
- Comments that restate the code, or that the change has made wrong.
- A different pattern from how the rest of the codebase does the same thing: error handling,
  logging, config access, data access (raw SQL where the project's ORM would do).

## Step 4 — Sort the findings and act

Write each finding as `file:line — category — what — fix`, in one of two lists:

- **Fix now:** certain and local to the change. That is everything in categories 1, 2 and 4 that
  the change introduced, duplication inside the change, and new code an existing helper already
  covers as a drop-in.
- **Recommend:** judgment calls and anything bigger, such as refactors, a shared helper that
  reaches into code outside the change, and problems that were there before the change.

Run from feature-development or ui-development: apply the fix-now list, re-run that workflow's
check (a clean-up is an edit too), and put the recommend list in the PR description or the report
for the user to choose from. Run on its own, at the user's request: report both lists and change
nothing unless asked.

## Rules

- **Quality only.** A bug found on the way is reported as a bug (or handed to code-review), not
  fixed silently as a "clean-up".
- **Don't churn untouched lines.** Format what the change touched. If a whole file is not
  formatter-clean, recommend a separate formatting commit rather than burying the change in it.
- **Problems that were already there** are reported as such, not fixed in the same change.
- **Say what was not checked:** kinds the project has no tool for, generated files skipped, files
  too large to read whole.

## Tuning log

Add a line whenever a quality problem slips past this skill or the user corrects its output: the
date, what was missed or wrong, and the check added. Newest first.

- 2026-12-20: created. Categories from the user's list: duplicate imports, formatting broken by
  partial edits, duplicated code, unused code, and clean-up recommendations.
