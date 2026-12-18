---
name: regression-test
description: Make sure something keeps working - add a test for it, grow the regression suite, or find what has no test. Use after fixing a bug, when something has just been made to work, when the owner says "add a test", "make sure this doesn't break again", "it broke again" or asks about test coverage, and before a release.
---
Read `docs/testing.md` once per session before adding tests.

## After a fix, or when something new works

1. **Choose the cheapest level that would have caught it:** a pure rule, a message, one thing on a server with no client, a whole match.
2. **Where does the right answer come from?** A recording of the original, its code or its data: look in every source of `docs/evidence.md`, recordings first, before settling for less. If it is only what our server does now, say so in the test, and say which sources had nothing.
3. **Write it:**
   - A `web` or `raw` part: do the thing once, then `python kit/tools/regression.py keep <part> <what-works> --why "<what breaks for players>"`, with `--match "METHOD /path"` for web. Read the file it makes: nothing private in it, and the answer is the right one.
   - A pure rule: an ordinary test in `src/<part>/tests/`.
   - A match server: a scenario that runs with no client. If there is no way to do that yet, building one is the next job, and worth more than the fix.
4. **See it fail.** Take the fix out, or break the thing on purpose, and run it. Put it back and see it pass. A test that has never failed proves nothing.
5. **Same thing elsewhere?** If other heroes, maps or items could have the same fault, make it a sweep over all of them instead.
6. `python kit/tools/check.py`.

## A test fails

- **Was the change meant?** If so, change what is expected, on its own, with the reason in the commit. If it would no longer match the original game, do not change the expected value: keep the test, fix the code to match the original, and note it under "Open questions for the owner" in `notes/RESUME.md` if the change was asked for.
- **Not meant:** the test has done its job. Fix the code.
- **Only sometimes:** find out why. Do not run it again until it passes.
- Never delete, skip or loosen one to get a commit through.

## "It broke again"

The test was missing or wrong. Find which before touching the code: why did it pass while the thing was broken? Fix the test until it fails, and then the bug.

## What is missing?

`python kit/tools/untested.py` lists features and content that no test mentions. Report it as counts, then take them in this order: the way into the game, what has broken before, then one test for each of the rest.
