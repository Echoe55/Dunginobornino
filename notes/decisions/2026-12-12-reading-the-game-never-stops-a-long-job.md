# Reading the game never stops a long job

Date: 2026-12-12
Status: active

## Decision

Reading, searching, dumping and copying out of the game's folders, and running a script that only reads them, never raise a prompt. Three changes:

1. **The guard looks at where a command puts things, not at which folders it names** (`kit/tools/command_effects.py`, used by `kit/tools/guard.py`). A redirect to an output file, the last argument of `cp`, the `-d` of `unzip`, `-C` of `tar`, `-o` of `7z` and the like are the destinations. A delete verb is judged by what it is given, including `bash -c`, `xargs` and `find -exec`, and `cd` moves the folder that later relative paths are read against. Code in a here-document or `python -c` counts as a write only when the game's own folder is in the same command, or a path to the backups is inside a call. The words "local" and "backups" in prose no longer count.
2. **Claude Code is told it may read the game's folders** (`kit/tools/read_access.py`): setup lists them under `permissions.additionalDirectories` in `.claude/settings.local.json` (not committed, it holds this computer's paths), and `read_access.py add <folder>` adds the client's log and settings folders. `doctor.py` says when one is missing. Editing there stays refused by the guard, and `game_files.py` stays the only way to change a file.
3. **The allow list covers `python -*`** (inline scripts, `-I`, `-c`), and `tshark -r` and `mitmdump -nr` for reading recordings.

## Why (and what was rejected)

- MEASURED (replayed through the guard on 2026-12-12, before the change): every one of these asked, though none changes the game: a read with `> out.txt`, `cp` out of the game, `unzip`, `tar` and `7z` out of the game, a scratch script that only reads a game file, and a Python edit of a document whose text contains the word "local" or "backups". A search word such as `rd` or `del` in a command that named the game was refused outright, because the delete check looked for those words anywhere in the line.
- INFERRED (from Claude Code's documentation as reported by a research agent, not run here): Claude Code prompts for reads outside the working directory (Read, Grep and read-only shell commands), a script is never auto-allowed, and `additionalDirectories` ends the read prompts. With `acceptEdits` it also auto-accepts edits there, which is why the guard's denial of edits in the game folder matters.
- INFERRED: a hook that denies a tool call is applied before permission rules, in the permission modes in use here (the documentation was not clear for `bypassPermissions`, which is not used).
- Rejected: a `PermissionRequest` hook that answers every remaining prompt itself. The allow format is documented, the deny format is not confirmed, and it would turn every prompt the parked list relies on into an allow unless it reproduced that list. Not built; the allow list plus the guard plus the owner's own `denyInsteadOfPrompting` cover the same ground.
- Rejected: leaving it and telling agents to avoid the shapes that prompt. The shapes are the normal way to read a binary.

## Consequence

- The destination analysis reads text, so it catches mistakes and not disguises: a script that builds a path as it runs, or a script file written earlier and run later with the game path as an argument, is not seen. This is the same limit the guard always had, now written down.
- The unresolved-path rule keeps one old protection: a destination or delete built from `$x`, `$(...)` or `%X%` counts as the game when the command names the game anywhere.
- Tests (MEASURED, passing on 2026-12-12): `kit/tests/test_safety.py` (reads that must not prompt, changes that must, hidden deletes, scripts, the `--tried` rule), `kit/tests/test_read_access.py`.
- Still the owner's, because it is outside the project: `askUserQuestionTimeout` and `permissions.denyInsteadOfPrompting` in their own `~/.claude/settings.json`. It is under "Open questions for the owner" in `notes/RESUME.md`.
