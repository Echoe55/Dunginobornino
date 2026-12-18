# Unattended mode may change game files within limits

Date: 2026-12-12
Status: active

Amends one sentence of `2026-12-11-skills-never-stop-to-ask-permission`, which listed changing the game's files among the things that are parked. The rest of that entry stands.

## Decision

With the `unattended` preference on, `kit/tools/game_files.py put` and `revert` run without asking, because the owner said that a change which can be reversed does not need permission. The permission has three conditions, and `kit/tools/guard.py` enforces the first two:

1. The change goes through `game_files.py` (MEASURED: `kit/tests/test_safety.py`). It copies the original to `local/backups/` and checks the copy before touching anything, writes its record before the change, and stops if something else has changed the file. Editing a game file in place stays refused.
2. The anti-cheat check found none: `notes/research/engine_detection.json` has `"anti_cheat": []`. If the file is missing, or has no such entry, the guard still asks.
3. The change is needed for the work in hand, and the reason is given.

After a change, the file, the reason, the undo command (`game_files.py revert "<file>"`) and whether it could be noticed are written under "Open questions for the owner" in `notes/RESUME.md`.

## Why (and what was rejected)

The tool makes the file change reversible, so the owner judged an interruption not worth the hours it can cost while they are away. But "reversible" is only true of the file. A ban from anti-cheat cannot be undone by putting the file back, so anti-cheat stays a stop. That is the one place where the owner's rule and the hard limit "anti-cheat is never bypassed" meet.

Rejected: allowing it with no conditions. Rejected: making the permission a separate preference. It follows `unattended`, so turning that off brings the questions back.

## Consequence

- The detection is by file name for six known anti-cheat systems (INFERRED from `.claude/rules/safety.md`; the list itself is in the setup's detection rules). "None found" is a claim about that list. If the game's files or log mention anti-cheat that the list does not know, treat the game as having one and ask.
- The settings file no longer has an `ask` rule for `game_files.py put` and `revert`. With `unattended` off, the question depends on the guard hook's `ask` taking priority over the broad `kit/tools/*` allow rule. That has not been seen in a real session (INFERRED).
- Subagents still may not run `put` or `revert`.
- Tests (MEASURED, passing on 2026-12-12): `kit/tests/test_safety.py`, `test_unattended_mode_changes_game_files_only_through_the_tool_that_keeps_the_original` and three more.
