# Game files and decompiling are last resorts, and claims carry three labels

Date: 2026-12-12
Status: active

Amends `2026-12-12-unattended-mode-may-change-game-files-within-limits` (a fourth condition) and `2026-12-12-every-source-of-evidence-is-used-in-order-trial-and-error-la` (a new order for the last rows). Both otherwise stand.

## Decision

1. **Changing a game file is the last resort of all,** after every other source in `docs/evidence.md`. The standing permission of unattended mode now has a fourth condition: `game_files.py put` takes `--tried`, naming the sources that were used and what they gave (or "the owner asked for exactly this change"). `put` refuses a blank one, the guard asks when it is missing, and `status` shows it to the owner. Putting the original back (`revert`) needs no excuse.
2. **Decompiling is a last resort, and memory dumps come first.** The order is now: recordings, our logs, the client's log, shipped data, project notes, memory dumps, public sources, a wrong-answer probe, a passive recording of the live service, the owner's memory, then decompiled code, trial and error, and a game-file change, in that order.
3. **Every claim in a decision, a research note, a report or code carries one of three labels:** MEASURED (seen in a recording, a memory dump, a log or a shipped file), DECOMPILED (read from decompiled code) or INFERRED (anything else), and says from what. DECOMPILED becomes MEASURED only when a dump or a recording agrees. `doctor.py` reports a decision or research note with no label.
4. **Game files are not copied unless there is no other way.** The server loads assets straight from the game's own files, in the installed game, at runtime. A copy that cannot be avoided is made from the installed files into `local/` or a cache outside the repository, and never committed.

## Why (and what was rejected)

- The owner asked for each: game-file changes always a last resort, decompiling a last resort with dumps as the priority, labels on all decisions and research, and no copying of game files.
- INFERRED (from the project's own find-function notes and playbook 29, not measured here): a dump holds what the game really has, including code that is packed on disk, and two dumps around an action show what it touched, while a decompiler can merge neighbouring functions or miss virtual calls. That is why DECOMPILED is its own label and is ranked below a dump.
- Rejected: two labels with decompiled code counted as MEASURED. It hides which claims still rest on a last-resort source, and it lets a decompiler error pass as an observation. Rejected: making `--tried` a check on truth. The tool cannot verify it; it makes the claim explicit and visible in `status`, and the ledger in the notes is what the owner reads.
- Rejected: dropping the permission for unattended mode. The owner's earlier decision stands; it is narrowed, not removed.

## Consequence

- `kit/tests/test_evidence.py` fails if the order in `docs/evidence.md` changes, if a place that allows a game-file change stops calling it the last resort, if the three labels are not named where they are required, or if a part guide stops saying that assets load straight from the game's own files. `kit/tests/test_safety.py` covers `--tried`.
- The existing decision entries were labelled by hand today (they were not yet committed).
- INFERRED: the first long investigation after this is the real test of whether agents follow the order. If a dump is skipped for decompiling, the fix is the wording or the briefing.
