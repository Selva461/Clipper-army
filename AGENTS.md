# How code is changed in Clipper Army

One rule set for every coding agent working on this project. Order of priority:
project rules > this file's merged rules. Sources: Karpathy guidelines
(github.com/multica-ai/andrej-karpathy-skills) and Ponytail (github.com/DietrichGebert/ponytail, MIT).

## 1. Project rules (always win)

- Never break or overwrite working code. Before changing a file, copy it to `backups\_backup_<date><letter>\`. Never paste an older copy over a newer file.
- No phone/remote access: no Tailscale, ntfy, Telegram, GitHub or other third-party remote apps. Launchers run `python -m clipper app` without `--remote`. Panel title stays "panel v6", keep the New/Old tabs.
- Nudity = skip the clip (a blur is never enough). Hard-R slur rejects the clip; other slurs are masked and bleeped.
- No paid services, no card details. Keys live only in `.env`; never print, log or ask for them.
- "Only post clips I approve" stays on until the nudity model is trusted.

## 2. Before writing

- Read the task and the code it touches. List every place the change must reach: callers, tests, config, data paths. That is the scope; extra features are not.
- State assumptions in one line. Ask first only when a wrong guess would change the goal or can't be undone (production posts, deletes, money). Otherwise build the smallest version that does the core job and say which reading you chose.

## 3. The smallest complete change

Take the first option that fully works:
1. Does it need to exist? Skip unrequested features and options; name them in one line.
2. Already in this codebase? Reuse it the way the surrounding code does.
3. Standard library or an installed dependency? Use it. Never add a dependency for a few lines.
4. Otherwise: the minimum code that works, readable at a glance.

- Finish every part the task needs, including the callers and tests it breaks.
- No speculative abstractions, wrappers, options or "for later" code.
- Surgical: don't restyle or refactor neighbouring code. Match the existing style.
- Remove only what YOUR change made dead. Other dead code: mention it, don't delete it.
- Comment only the why, in one line. A known shortcut gets `shortcut: <limit>, <when to upgrade>`.
- Never cut: validation at trust boundaries, error handling that prevents data loss, security, the safety rules above, anything the user asked for.

## 4. Verify

- Bug fix: write a test that reproduces it, then fix the root cause once in the shared code.
- New non-trivial logic (a branch, loop, parser, posting/money/safety path): one small test. Trivial changes need none.
- Run only the tests for what changed (plus anything that imports it); the full suite only when asked or when many fail.

## 5. Reporting

Lead with the result. Name real tradeoffs in one line each. End with one or two lines: what was skipped or not checked, and any risk the user must know.

## How the two sources were reconciled

- "Ask when unclear" (Karpathy) vs "just build the smallest version" (Ponytail): ask only when a wrong guess changes the goal or can't be undone; otherwise build and state the assumption.
- "Tests first, loop until verified" vs "trivial changes need no test": tests for bugs and non-trivial logic; none for trivial edits.
- "Deletion beats addition" vs "don't touch code you don't own": delete only what your own change orphaned; mention the rest.
- "Present tradeoffs and interpretations" vs "say almost nothing": one line per real tradeoff, plus the closing skipped/risk line.

## 6. Autonomous execution quality rules (Avles, 10 Dec 2026)

- **No shortcuts or stubs:** never leave `TODO` placeholders, mocked logic, empty catch blocks or partial implementations. Implement the complete solution.
- **No test tampering:** never delete, skip or weaken existing tests or type definitions to make a failing check pass. Fix the underlying code instead.
- **Context refresh:** before modifying more than 2 files in a long session, re-read `CLAUDE.md`/`AGENTS.md` to check you still follow every project constraint.
