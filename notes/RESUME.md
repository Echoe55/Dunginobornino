# Where things stand

The handover between sessions. At most 200 lines: remove what is finished, and move findings worth keeping to `notes/research/`.

## Now

Nothing has been done yet. Choose the game (the `setup` skill), then follow `docs/roadmap.md` from the top.

## Facts worth knowing

Where the client's log is, which servers it contacts, and how to start it. One line each, and label it MEASURED, DECOMPILED or INFERRED (`docs/evidence.md`).

- INFERRED, not yet seen in a long run: whether the wildcard `allow` and `ask` patterns in `.claude/settings.json` match as intended (including `python -*`, `tshark -r` and `mitmdump -nr`), whether Claude Code stops asking to read the game once setup has listed its folders (`kit/tools/read_access.py`), and whether the guard hook's `ask` overrides an `allow` (with `unattended` off, that is what makes `game_files.py put` ask). If a permission prompt appears during a long job, note the exact command here and fix the pattern or the guard (`kit/tools/command_effects.py`).

## Evidence we hold

One line for each recording or other source that answers questions about the original: the file, what it covers (which moments, which servers), and how it was made. Whoever investigates anything starts here (`docs/evidence.md`).

None yet.

## Next

1. `docs/roadmap.md`, stage 0 or 1.

## Open questions for the owner

- Add askUserQuestionTimeout and permissions.denyInsteadOfPrompting to your own ~/.claude/settings.json? Default taken: not added: they work only from that file, which is outside the project. Affects: any permission prompt that is left stops a long job until it is answered. To overturn: add them there; with denyInsteadOfPrompting on, a left-over prompt is answered no at once and the agent banks that step and carries on.

## Built but not tested

- The wording of the skills and rules (the `unattended` rule, the evidence order and labels, "last resort" for decompiling and game files, loading assets straight from the game) has not been run in a real session. The tests prove that the files point at each other, that the guard and `doctor.py` behave, and that `put` wants `--tried`; they do not prove that an agent follows the order. Watch the first long investigation for a skipped recording or a decompile before a dump.
