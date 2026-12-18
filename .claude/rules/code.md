---
paths:
  - "src/**"
  - "kit/**"
---
# Code rules

These exist from the first commit because they are very expensive to add later. A server that grows one bug report at a time turns into a few enormous functions full of special cases, and then every fix for one hero or map breaks another.

## One piece of content can never break another

"Content" is one hero, map, mode, weapon or item. Each has its own file or folder under `src/<part>/content/`.

- Shared code never names a piece of content. It asks what the content does (a trait, off by default) or raises an event that the content overrides. `kit/starters/web/core/content.py` explains how; do the same in other languages.
- No fitting trait or event? Add one, named for the BEHAVIOUR, with a default that changes nothing.
- Content never names other content. Some duplicated code between two is better than a shared list naming both.
- **A change to shared code made because of one report must be wrong for EVERY piece of content.** Show that in the decision entry, with who is affected. Otherwise it is a trait. The quality check cannot see this one, because nothing is named: it is on you.

## Small functions

- One function, one job. Past about 100 lines or 20 branches, split it into named steps. (The gates only start counting at 300 and 50.)
- **A name says what the step does, in plain words.** Never `partTwo`, `helper3` or `doStuff`: the gates refuse those.
- Never append one more special case to a long function. Extract first, as its own commit, then change.
- **A refactor changes no behaviour, bugs included.** Move code verbatim, and fix bugs in a separate commit. Prove it before committing with `python kit/tools/verify_move.py`, and show the gain with `python kit/tools/code_quality.py --compare HEAD`.

## Values

- A value that means something gets ONE named constant. Search for existing copies first.
- Settings players may want to change go in a settings file. Never put a test or experiment switch there.
- Every value copied from the original game says where it came from: MEASURED (recording, memory dump, log, data file), DECOMPILED (decompiled code) or INFERRED. See `docs/evidence.md`.

## Failing

- An edit by script asserts its anchor matches exactly once, and writes the file once, at the end.
- A tool that finds nothing to work on stops with an error. An empty result must never look like success.
- Do not catch an error only to continue. Say what failed and with which input.
- Every loop that waits has a deadline.
- A stub says it is a stub when called. A stub that quietly returns a plausible default is invisible in every log.

## Tests

- Every shared rule has a test, in `src/<part>/tests/`; every tool in `kit/tests/`. **Every fix leaves a regression test,** which failed before it (`docs/testing.md`, and the `regression-test` skill). Never delete, skip or loosen a test to get a commit through.

## Quality gates

Three scores out of 10, each with a gate in `kit/config/quality_gates.json`: separation, complexity, function size. They are checked before every commit and on GitHub. They only ever go up. Below a gate, fix the code before committing; above one, run `python kit/tools/code_quality.py --raise-gates`.

Anything in `src/` is measured, in any of the usual languages. Give content its in-game names in `kit/config/quality.json` "aliases", and have each build script run `python kit/tools/code_quality.py --check` at the end. Do that with the first file, not the hundredth.
