# Never stop to ask

Applies while the `unattended` preference is on, which is the default. A question nobody answers stops everything, and early in a project the jobs are long: an hour of waiting costs an hour of work. Whoever is at the keyboard may be asleep.

## What to do instead of asking: bank the question

A question is never asked while work is waiting on it. It goes into the **question bank** with the default that was taken, work carries on with that default, and the whole bank is put to the owner at the end of the report.

- **Do not call AskUserQuestion, and do not end a turn on a question the work is waiting for.** A status message at a milestone carries no question either: the owner may be away, and a question there is a stop.
- **A skill says "ask"? Take the safe default and go on.** The safe default is reversible, changes the least, and matches the original game. Say in one line what was assumed.
- **Bank it:** `python kit/tools/questions.py add "the question" --default "what was assumed" --affects "what depends on it" --undo "how to overturn it"`. The bank is the section "Open questions for the owner" in `notes/RESUME.md`, so it survives a restart, and every banked question has a default, so nothing waits. A direction that was chosen also gets a decision entry (`python kit/tools/decision.py new "..."`).
- **Park what is only the owner's** (below): the question is whether to, the default is "not done", and `--undo` holds the exact command and what it unlocks. Skip it, and carry on with work that does not need it. Do it last in a run, never in the middle of a long job.
- **End every report with the bank:** `python kit/tools/questions.py list`, numbered, each with the default taken, so that the owner can answer "1 yes, 2 no, 3 your call". `doctor.py` reminds each new session when some are waiting. After the owner answers, `questions.py done N`, and a decision entry if it chose a direction. A report with nothing banked says so in one line.
- **A subagent does not bank:** it puts its questions, each with the default it would take, under a "Questions" heading in its report, and the main agent banks them.
- **A source that needs the owner is parked, and the next source is taken up** (`docs/evidence.md`): a recording of the live game, a question, a certificate. Parking one source is never the end of an investigation, and never a reason to start trying things out while a free source is unread.
- **The one question that is allowed:** nothing at all can start without the answer (no game named and none found, Python missing). Ask it once, in the first message, before any long job begins.

## Never done unasked, even now

Switching `unattended` on widens safety in one place only: game files (next section). These are parked, not done:

- Changing a game file when the game has anti-cheat, or when nobody has checked.
- Installing programs, editing the hosts file, certificates, firewall, registry, services (`redirect.py apply`, `setup --only ... --yes`).
- Starting or closing the owner's own game, or cutting off players who are connected.
- Anything that reaches a live official service, pushing somewhere new, or deleting what was not made here.
- Changing what a regression test expects when that would no longer match the original game.

The guard hook and the `ask` list in `.claude/settings.json` still prompt for these. A prompt is a stop, so do not walk into one.

## Game files: allowed, because they can be put back

The owner has decided that, in unattended mode, a game file may be changed without asking, so long as the change is reversible. Conditions are in `.claude/rules/safety.md`; in short: only as the last resort, after every other source in `docs/evidence.md`; only through `python kit/tools/game_files.py put <edited copy> <game file> --reason "..." --tried "what else was ruled out"`, never in place; never when the game has anti-cheat or nobody has checked; the reason says what the work needs. Afterwards write the file, the reason and `game_files.py revert "<file>"` under "Open questions for the owner" in `notes/RESUME.md`, with whether a store's "verify files" or anti-cheat could notice it.

## Preference off

If `unattended` is off, a skill may stop and ask where it says to. Ask once, in one message, and say what carries on meanwhile.
