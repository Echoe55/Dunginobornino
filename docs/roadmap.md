# Roadmap

The usual order. Each stage has a test for being finished. Skip one that does not apply.

## 0. Record (only while the official service is up)

Follow [capture-before-shutdown.md](capture-before-shutdown.md). **Done when** every item on its list is recorded and backed up, and each recording has a line under "Evidence we hold" in `notes/RESUME.md`.

## 1. Look

Engine, version, protection, online services, log and settings locations. Does the game have an offline mode, a bundled server, or leftover debug symbols? Any of those could save months. Use every source in order, recordings first and decompiling last ([evidence.md](evidence.md)).

**Done when** `notes/RESUME.md` says where the client's log is and which server names the game contacts, and Claude Code can read the log and settings folders without asking (`python kit/tools/read_access.py add <folder>`).

## 2. Decide what has to be built

Games differ, so find out before building. From the recordings, the game's files and the names it looks up, list everything it connects to, and what each connection is for. Then it is usually one of these:

- **Nothing, or nearly.** It has an offline mode, LAN play or a host option behind a setting, or only fails on a login check. Try these first.
- **Only web services.** Players host matches themselves, or connect to each other; the company only ran login, friends or matchmaking. One `web` part.
- **One server for everything.** Common in older games and in MMOs: one connection with its own protocol. One `raw` part.
- **Web services and a match server.** Common in modern online games. A `web` part, and something for matches, which is normally built with the game's own engine: see [parts/match-server.md](parts/match-server.md).
- **Several servers.** Login, lobby, world, chat. One part each, or one part for several if that is simpler.

Build only the first one it contacts now (`python kit/tools/new_part.py`), and let it show what is next. **A match server for an engine that has its own networking, such as Unreal or Unity, is built with that engine.**

**Done when** the list is in `notes/RESUME.md` and the choice is recorded with `python kit/tools/decision.py new`.

## 3. Listen

*If anything has to be built.* The `connect` skill walks through this. Point the game at this computer (`redirect_hosts`, `make_cert.py`, `redirect.py`) and start the first part. If nothing arrives: is the name looked up another way, or is the address fixed in the game? Does it only trust certain certificates? Is it another port?

**Done when** the game's first message appears in `local/logs/`.

## 4. Get in

Answer one message at a time (the `decode-traffic` skill helps with reading them) until the game gets past its connecting or login screen.

**Done when** it does, three times out of three, from a cold start.

## 5. Get to a game

Menus, profile, friends, finding a match: whatever lies between the first screen and playing. Decide what matters; much of it can stay empty.

**Done when** the game tries to start a match or enter the world. Its log will say so.

## 6. Run the game

*If it does not already run by itself or on a player's computer.* This is the big one, and choosing the wrong thing to build it with is the most expensive mistake there is: follow [parts/match-server.md](parts/match-server.md). Content loads straight from the game's own files, at runtime; never copy it into the project. Before writing gameplay code, build two things: a way to **run one ability or rule with no game client and check the result**, and the `content/` split described in `.claude/rules/code.md`. The first is also what the regression suite is built on ([testing.md](testing.md)).

**Done when** one player can stand in the world and move.

## 7. Gameplay

Start with ONE hero, weapon or level, end to end. Fixing the shared machinery with one example is far cheaper than with thirty. Then sweep all the others automatically and list what each is missing.

**Done when** a match can be played from start to finish.

## 8. Other people

Something that people who are not technical can start ([parts/launcher.md](parts/launcher.md)), test builds that name their version, a way to collect logs, and one checklist for each batch of reports (`docs/feedback-checklist.md`).

**Done when** testers find fewer new problems in each batch than in the last.

## 9. Run it

Hosting, updates and backups. Write it all down in [notes/infra.md](../notes/infra.md).
