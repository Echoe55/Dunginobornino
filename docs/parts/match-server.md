# The match server

The part that runs the game itself: movement, hits, rules, everything that happens in a match or a world. Choosing what to build it with is the most expensive decision in the project, and the hardest to take back.

## Use the game's own engine, in the same version

**If the game's engine has its own networking, the match server is built with that engine.** Do not write one from scratch in whatever language is handy. A TypeScript, Python or Go server for an Unreal game is the standard way to lose a year: the client expects Unreal's replication, movement prediction, physics, animation events and serialisation, down to the bit, and all of that would have to be written again and never quite match. The engine does it for nothing.

Same **version** too, at least to the second number (5.3 is not 5.4). Engines change what they send between versions, without saying so.

This is about the match only. Login, friends, matchmaking and the shop are ordinary web services, and any language is fine for those.

## Before building anything

Go down this list and stop at the first that works:

1. **Is there one already?** Shipped in the game's folder, on the store as a separate tool, kept by fans, or documented by the company.
2. **Can the client host?** Offline mode, LAN, a hidden "listen server" option, or a launch argument.
3. **Build it in the same engine and version,** loading the game's content straight from the game's own files, in the player's installed copy, as it runs. Never copy that content into the project. If a format has to be unpacked or converted first, do it at startup from the installed files into `local/` or a cache folder outside the repository, and never commit the result.
4. **Write it from scratch,** only if the game has its own network protocol. Then the language is free.

Then answer these, from recordings and from the client's code, before choosing a design:

- **Who decides what happens?** The server (most shooters and action games), one player's computer (co-op, some peer-to-peer), or every player's computer at once. In the last kind, common in strategy and fighting games, all players run the same simulation and only send inputs: the "server" is then a relay that passes messages on, and simulating anything would be wrong.
- **How long does it live?** One process for each match, or one world that never stops.
- **How often does it update?** Measure the original's rate, and match it.
- **Where will it run?** Windows or Linux, x64 or ARM. Check that the engine can build a server for it before promising hosting.

## By engine

- **Unreal 4 and 5:** C++, in a dedicated server target, on Epic's source for that exact version. The client's Blueprints and maps run on it as they are.
- **Unreal 3:** the game's own program, started as a server. Its UnrealScript usually includes the server side.
- **Unity:** the same Unity version, run without graphics, with the same networking library in the same version. A Mono game's own code can often be loaded and used directly. If the library is a public one with its own server (Photon, Mirror and so on), use that server.
- **Godot:** the same Godot version, `--headless`, on the recovered project.
- **Source and Source 2:** Valve's dedicated server with the game's own `server` library.
- **.NET, XNA, MonoGame:** .NET, loading the game's own DLLs from the player's install for its rules and data types.
- **Java:** the JVM, loading the game's own JAR in the same way.
- **Electron and HTML5:** JavaScript, sharing the client's own rules code.
- **GameMaker and Flash:** usually a small protocol of the game's own, so writing one is right. Look for an existing server for the library first.
- **Custom engines:** their own protocol, so write one. Pick a language that is comfortable with bytes and fast enough for the update rate: C#, Rust, Go or C++ for anything in real time.

## Prove it early

Before any gameplay: the real client connects, is accepted, and stays connected for a minute while standing in an empty world. If that cannot be reached, the choice was wrong, and it is cheap to find out now.

## If the owner wants something else

It is their project, and there can be good reasons: a game simple enough to rewrite, an engine that cannot be had, or wanting only part of the game back. Say once, plainly, what it will cost and what the recommended way is. If they still want it, do it properly and do not argue again. `new_part.py <name> raw --anyway "the reason"` goes ahead and records why.

## Recording it

Record the choice and what was ruled out: `python kit/tools/decision.py new "How matches are run"`.

Next come two things that pay for themselves many times over: a way to run one ability or rule with no client, and each hero, map or item in its own file (`.claude/rules/code.md`).
