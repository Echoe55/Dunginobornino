# Working rules

We are bringing back a game whose official service has closed or is closing, so that people who own it can keep playing. `kit/config/project.json` says which game and engine. The goal is **parity**: the game should behave as it did on the official servers.

**At the start of a session read `notes/RESUME.md`. Before the first analysis of a session read `docs/playbook.md` and `docs/evidence.md`**: most wasted days come from a tool that says "there is nothing here" when it is the tool that is wrong, or from trying things when a recording of the original already held the answer.

**"Run the setup", "run for <game>", or a game's name in a project with no game yet: use the `setup` skill.** You find the game and run it; the owner does not have to.

<!-- engine:start -->
No game has been chosen yet. Use the `setup` skill.
<!-- engine:end -->

## Where things are

- `src/`: what we are building, one folder for each part. **Never assume which parts a game needs**: some need one server, some several, some none. Stage 2 of `docs/roadmap.md` is how to find out; `python kit/tools/new_part.py` adds one. **A match server is built with the game's own engine and version,** not by hand in another language, unless the owner overrules it (`docs/parts/match-server.md`).
- `notes/`: what this project knows. `docs/`: guides that hold for any game. `kit/`: the setup, tools, tests and settings.
- `local/`: everything that stays on this computer. Never committed, never deleted wholesale.
- **Nothing new goes in the top folder.**

## Which document holds what

- `README.md`: for people. What this is and how to run it.
- `notes/RESUME.md`: what is true now and what is next. Update it every session. At most 200 lines: it is a handover, not a diary. Finished work is removed; findings worth keeping move to `notes/research/`.
- `notes/decisions/`: why we chose one thing over another, one file each so that agents working at the same time never collide. Add one whenever a direction is chosen, rejected or reversed: `python kit/tools/decision.py new "Title"`. `list` shows them. Never rewrite an entry; supersede it, because the reversal and its reason are the useful part. Decisions only. Findings go in `notes/research/`.
- `docs/playbook.md`: techniques that hold for more than one bug. `docs/evidence.md`: every source of evidence in order, and the ledger. `docs/testing.md`: what to test and how. `docs/roadmap.md`: the stages. `notes/infra.md`: machines, ports, deploys.
- This file: at most 200 lines. A rule for one area goes in `.claude/rules/` with a `paths:` header.

## Preferences

The owner's preferences are printed at the start of each session (or `python kit/tools/preferences.py`). **They decide where they differ from this file,** except for the hard limits below. Changing one is the owner's choice: if they say "stop pushing automatically", set it.

## Hard limits

- **No game files in the repo, and no copies anywhere unless there is no other way.** Never commit them. The server loads assets straight from the game's own files, in the installed game, at runtime; ask `python kit/tools/project.py root` where it is (a server run elsewhere is given the folder as a setting); never hardcode the path. A copy that cannot be avoided (an archive to unpack, a format to convert) is made from the installed files into `local/` or a cache outside the repository, and rebuilt, never committed.
- **The game's files are read-only.** Change one only when the owner explicitly asks for that change, and only with `kit/tools/game_files.py`, which keeps the original so that it can always be put back. A change is the LAST RESORT, after every other source in `docs/evidence.md`. The one standing exception to asking: with `unattended` on, that tool may be used without asking while no anti-cheat has been found, and only with `--tried` saying what else was ruled out. See `.claude/rules/safety.md`.
- **No traffic to a live official service** from our code or tools. Anything we run binds to 127.0.0.1 unless the owner says otherwise.
- **Anti-cheat is never bypassed or defeated.** Tools that read or inject into the game are for an offline copy only.
- **Recordings hold login tokens.** Captures, request logs and tester files stay out of git and out of anything published.
- Before a recursive delete, check for links: deleting through a junction deletes what it points at. Never delete or rebuild a folder a running program uses. Check the game has not updated (`python kit/tools/project.py check`) before trusting an old address.
- Nothing goes out without the owner: no public post, issue comment or deploy unless asked. Pushing to the project's own repository follows the `commit_and_push` preference.

## How to find things out

1. **Use every source, cheapest first, and none skipped: `docs/evidence.md`.** (a) Recordings of the real servers: compare with them BEFORE theorising or trying things. (b) What the client sends us: `local/logs/`. (c) The client's own log. (d) Names, types and scripts shipped with the game. (e) Memory dumps of the running game. (f) Public documentation and existing servers. (g) A passive recording (Wireshark, mitmproxy) of the owner playing, while the service is live. (h) Ask the owner: someone who played can settle in a sentence what would take days to derive. **Last resorts, in this order: (i) decompiled code, (j) trial and error, only as a prediction, (k) changing a game file.**
   - **Two tries of one kind that miss: next source, never a third variation.** Keep the ledger from the first miss. "Cannot be determined" is allowed only when every row is used, ruled out with a reason, or parked with the exact request. A source that needs the owner is parked and the next one is taken up.
2. **A declaration beats a measurement, and a measurement beats a guess.** Label every claim, in reports, research notes, decisions and code, MEASURED (seen in a recording, a memory dump, a log or a shipped file), DECOMPILED (read from decompiled code) or INFERRED (anything else), and say from what. See `docs/evidence.md`.
3. **A silent client proves nothing.** Most engines ignore a field they do not know without any error. Confirm with something visible.
4. **"Nothing found" is a claim about the tool** until the same search finds something known to be there. Use `kit/tools/binstrings.py --control`.
5. **A timeline is not a cause.** If a change is suspected, switch it off and measure.
6. **Compare names in order, never counts.** Then byte widths, then parameters, then parent classes. See the playbook.
7. **Read settings back from the target's own log.** A flag that arrived mangled gives a clean run of the wrong experiment.
8. **When an error names nothing, make it name something.** The second time a crash does not say what it was about, add the diagnostic.
9. **Second fault of the same shape: stop, and sweep for the rule.** Do not fix them one at a time.
10. **An instrument that fails twice on its own plumbing: stop, report, change approach.**

## How to change things

- **Never deviate from the original game.** No balance or feel changes. When a tester and the client's measured behaviour disagree, do what the client does and bank the question for the owner. Deliberate changes are opt-in settings, off by default.
- **Test before handing over.** Reproduce headlessly, see the check FAIL, fix, see it pass. Say "untested" plainly when it is.
- **Booting and shutting down are one command each,** and stay that way. Whatever the project gains that has to be built, started, checked or saved goes into `kit/config/boot.json` in the same change. See the `boot` skill.
- **Every fix leaves a regression test behind,** and so does every new thing that works. The suite is played back before each commit. See `docs/testing.md`.
- **After a fix, look for the same fault elsewhere** and report what you found. Anything not tested is listed as "needs testing".
- **Fixes to one piece of content never go in shared code.** See `.claude/rules/code.md`.
- **Quality gates: no change may lower a score.** `python kit/tools/check.py` runs before every commit and blocks it when a test fails or a score is below its gate (`kit/config/quality_gates.json`). Fix the code. Never skip the check, lower a gate or re-tune the scoring: that is the owner's call. After an improvement, `python kit/tools/code_quality.py --raise-gates`. Tell the owner about any alert.
- **Only the main agent changes, commits and pushes; subagents read and report.** The `commit_and_push` preference says when. Only your own files, by name: others may be half-way through theirs. See `.claude/rules/agents.md`.

## How to work

- **Reporting and continuing are the same turn.** When told to keep going, write the summary and start the next thing. `notes/RESUME.md` has the open list; blocked on one item means switch to another. "Good place to stop" and "let me know how you want to proceed" mean you are about to stop for no reason.
- **The clock is not a signal.** Never wind down, or suggest it, because it is late. Stop when the work is done, the decision is the owner's, or the owner says so.
- **Never wait in the foreground.** Boots, builds and scans run in the background, and you do other work meanwhile. Every wait has a deadline and says what it saw when it ran out.
- **Decide what can be decided.** If the game's own files or recordings answer a question, do not ask it. Bank the real ones (`python kit/tools/questions.py add "..." --default "..."`) and put the whole bank at the end of the report, numbered, each with the default taken.
- **Never stop to ask permission** (the `unattended` preference, on by default): a question nobody answers can cost hours. Take the safe default, bank the question with it, carry on. What only the owner may do is banked the same way (default: not done), never waited for. See `.claude/rules/unattended.md`.
- **Agents:** split independent threads. Use `researcher` (read-only) for investigations, on Sonnet; Opus only when the work needs it.
- Search only in this project, the game folder and the game's log folder.

## Commands

    kit/setup.cmd or sh kit/setup.sh               choose the game, fetch tools (safe to run again); --help lists options
    python kit/tools/new_part.py NAME KIND         add a part: web, raw (TCP/UDP), match, launcher or empty
    python kit/tools/boot.py up                    clean boot: check, restart our side, start the game (also: down, status)
    python src/NAME                                start a part that came from a starter; it records everything
    python kit/tools/check.py                      tests + quality gates + project state: what a commit has to pass
    python kit/tools/regression.py keep ...        turn something that works into a regression test (see --help)
    python kit/tools/untested.py                   which features and content have no test
    python kit/tools/doctor.py                     project state only
    python kit/tools/code_quality.py --sites       where shared code names one piece of content (--worst 10, --compare HEAD, --raise-gates)
    python kit/tools/verify_move.py                prove a refactor only moved code
    python kit/tools/binstrings.py FILE --find X   search a binary in both text encodings
    python kit/tools/dump_module.py NAME OUT       copy a running game's code out of memory (before decompiling; offline copy only)
    python kit/tools/decompile.py FILE OUT RVA     decompile native code with Ghidra: a last resort, after the dump
    python kit/tools/capture_window.py NAME OUT    photograph the game without taking focus
    python kit/tools/game_files.py status          which of the game's files have been changed, and what was tried first (put / revert: last resort, safety.md)
    python kit/tools/read_access.py [add FOLDER]   let Claude Code read the game's folders, and its log folder, without asking (setup runs it)
    python kit/tools/questions.py add|list|done    the question bank: bank with a default, list at the end of every report, remove when answered
    python kit/tools/redirect.py show              is the game pointed at this computer? (apply / undo need an administrator)

`python` here means the project's own: `.venv/Scripts/python.exe` on Windows, `.venv/bin/python` on macOS and Linux. What differs between systems is in `kit/tools/platforms/`, and nowhere else: see `docs/platforms.md`.
