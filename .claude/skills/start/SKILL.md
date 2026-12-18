---
name: start
description: Begin or pick up work on this project. Use when the owner says "start", "continue", "where are we" or "what's next".
---
1. Run `python kit/tools/doctor.py`. If it says the project is not set up yet, use the `setup` skill first.
2. Read `notes/RESUME.md`, `docs/playbook.md`, `docs/evidence.md` and the engine notes that `CLAUDE.md` loads.
3. If `kit/config/project.json` has `"service": "live"`, recording comes before everything: go through `docs/capture-before-shutdown.md`. Wireshark records all of it (the only tool with anti-cheat); mitmproxy shows web traffic in the clear (not with anti-cheat). Passive only: our code sends the official servers nothing of its own. What needs the owner to play or record goes under "Open questions for the owner" in `notes/RESUME.md` as a short checklist; do the rest of the list meanwhile.
4. **List what evidence there is:** `ls local/captures local/logs local/feedback`, and check that `notes/RESUME.md` has an "Evidence we hold" line for each recording: the file, what it covers, how it was made. Add any that are missing (`tshark -r <file> -q -z io,phs` shows what is in one). A recording nobody knows about is as good as none.
5. Find the current stage in `docs/roadmap.md`: the first one whose "done when" is not true yet. Check it; do not take `notes/RESUME.md`'s word.
6. Say in a few lines: the stage, what is known, the next step. Then do the next step in the same turn.

Whatever the step is, use every source for it before trying things out (`docs/evidence.md`): recordings first, trial and error last.

In a brand new project, also:
- Read `notes/research/engine_detection.json`. A note about packed or encrypted code means static analysis of the file will show nothing.
- When you find where the client's log and settings are, run `python kit/tools/read_access.py add <folder>` for each, so that reading them never stops a long job for a permission question. Setup has already done it for the game's own folder.
- Bank for the owner, with `python kit/tools/questions.py add`, only what no file can tell, each with the default you will work on meanwhile (`.claude/rules/unattended.md`): what they remember of how the game connected and played, which parts matter most to them, whether anyone kept recordings or ran a private server, and whether the game has an offline mode. Carry on with the files, and put the bank at the end of your report.
