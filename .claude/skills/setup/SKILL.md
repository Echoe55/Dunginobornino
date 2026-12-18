---
name: setup
description: Set this project up for a game, or change its setup. Use whenever the owner says anything like "run the setup", "set this up", "run for <game>", "do <game>", "let's reverse engineer <game>", names a game while the project is not set up yet, or asks for another analysis tool.
---
You do the setup for the owner; do not tell them to run it. Everything up to step 4 only reads.

Below, SETUP means, from the project folder:
- Windows: `powershell -NoProfile -ExecutionPolicy Bypass -File kit/setup.ps1`
- macOS and Linux: `sh kit/setup.sh`

**Never stop to ask** (`.claude/rules/unattended.md`): this runs for a long time, often while the owner is away. Where a step below says what to assume, assume it, say so in one line, and go on. The only question worth stopping for is one that nothing can start without, and it is asked once, in the first message.

If it says Python is missing, installing it changes the computer, so it is the owner's: that is the one question, asked up front, because nothing can run without it (`--yes` would install it without asking).

1. **Is it set up already?** Run SETUP `--plan --find "<game>"`. If it says the project belongs to another game, stop: one project is one game. The owner makes a new repository from the template for a second one.
2. **Find the game.** No name given? SETUP `--list-games`: one game installed, take it; several, ask once, up front. `--find` looks through the installed launchers and the usual folders. Several matches for a name: take the one the launcher lists as installed (then the newest), and record why in a decision entry. None: ask for the path, once, up front, since nothing else can start. Do not search the whole disk.
3. **Show the plan** it printed, in a few lines: the folder, the engine and the evidence for it, and anything in its notes (anti-cheat, encrypted code). Do not ask whether the official service is still running: unless they have said, assume `live`, because that is the safe one (it puts recording first, and that cannot be done after a shutdown), and say it can be corrected by running SETUP `--service dead --yes`. In the same message, list the preferences with what they are set to (`python kit/tools/preferences.py`): all are on unless they want any off. Mention that commits are pushed automatically, so the repository should be private.
4. **Save and fetch:** SETUP `--game "<folder>" --title "<name>" --service <dead|live> --inside-only --yes`. This stores a reference to the game, lets Claude Code read the game's folder without asking (`kit/tools/read_access.py`, kept in `.claude/settings.local.json`, not committed) and downloads tools into `local/tools/`. It copies nothing from the game and changes nothing in it. If the owner corrected the engine, add `--engine <id>`. For preferences they want off, `--off <name>+<name>`.
5. **Tools that install on the computer itself** are listed at the end. Do not wait for an answer: write each one under "Open questions for the owner" in `notes/RESUME.md`, with what it is for and the command (SETUP `--only <id>+<id> --yes`), and carry on with what is already inside the folder. **If the service is `live`, put `wireshark` and `mitmproxy` first:** they make the recordings that every later question is answered from, and nothing else in the project runs out of time like that (`docs/evidence.md`).
6. Report any that failed, and go on with the `start` skill in the same turn.

Setup never includes starting the game, changing the game's files, editing the hosts file, or trusting a certificate. The hosts file and certificates come later and need the owner; a game file is a last resort, and later still (`.claude/rules/safety.md`).
