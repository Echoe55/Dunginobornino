# Skills never stop to ask permission

Date: 2026-12-11
Status: active

## Decision

The default for every skill is to not stop and ask. A new preference, `unattended` (on by default, `kit/tools/preferences.py`), tells the AI at the start of each session to take the safe default, record it, and carry on. The rule is in `.claude/rules/unattended.md`; each skill's "ask" lines were rewritten to say what to assume or what to park.

What only the owner may do is not asked and not done: it is written under "Open questions for the owner" in `notes/RESUME.md` with the exact command, and work continues. That list is the same as before: changing the game's files, installing programs, the hosts file and certificates, starting or closing the owner's game, anything touching a live official service.

`.claude/settings.json` was widened so that this project's own commands (`kit/tools/*`, `git status/diff/log/add/commit/push`, the read-only setup options) no longer raise a Claude Code permission prompt. The prompts for system-changing commands stay.

## Why (and what was rejected)

MEASURED (the owner's own experience, reported 2026-12-11): early in a project the jobs run for hours (setup, tool fetches, scans, decompiles), and a question or permission prompt that arrives while the owner is away stops everything until they are back, which has cost hours of processing time.

Rejected: removing the safety prompts too (the `ask` list, the guard hook's asks). The hard limits in `CLAUDE.md` say changes to the computer and the game's files need the owner each time, and that is not a preference. Parking those costs nothing, because they are never on the path of the long jobs; a prompt for them would.

Rejected: `permissions.defaultMode: bypassPermissions`. INFERRED from Claude Code's documentation, not tried here: it also switches off the `ask` rules.

Not done here, because it is outside the project (and so the owner's call): `askUserQuestionTimeout` and `permissions.denyInsteadOfPrompting` only work from the owner's own `~/.claude/settings.json`, not from a project file. INFERRED from the settings reference (it says project and local settings are ignored for the second); not tried.

## Consequence

- With `unattended` off, skills may ask again where they say to.
- Guesses taken instead of answers (the official service is assumed `live`; several matching games take the installed, newest one) are corrected by the owner after the fact. They are written down so that nothing is lost.
- A guard hook or `ask` rule that is hit anyway still prompts (INFERRED). If one fires during a long job, move that step to the end of the run.
