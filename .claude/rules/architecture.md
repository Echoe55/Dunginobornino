# Choosing what to build with

- **The match server is built with the game's own engine, in the same version,** whenever that engine has its own networking (Unreal, Unity, Source, Godot). Do not hand-write one in TypeScript, Python, Go or anything else because it is quicker to start: it means rewriting the engine, and it will not match. Read `docs/parts/match-server.md` before choosing, and before writing any code that answers match traffic.
- **Assets come straight from the game's own files.** The server loads the game's content directly from the installed game at runtime, from the folder `kit/tools/project.py root` gives (a server run elsewhere is given it as a setting), and does not copy it into the project, a build or the launcher. Copy or convert only when there is no other way, from the installed files, into `local/` or a cache outside the repository.
- **First look for one that exists,** and for a client that can host. Then the same engine. From scratch only when the game has its own protocol.
- **Find out who decides what happens** before designing it. If every player's computer runs the same simulation, the server only passes messages on.
- **Web services (login, friends, matchmaking, shop) are free choice,** and normally the `web` starter. Serving those well says nothing about how to run the match.
- **Match the original:** update rate, process per match or one world, system and processor it has to run on.
- **The choice is the owner's, and they can overrule this.** Put it to them with what was ruled out. Recommend the engine's own way strongly, once, with what the other would cost. If they still want the other, do it well, record why (`new_part.py ... --anyway "reason"`), and do not reopen it. Never overrule it yourself.
- **Already going the wrong way?** Say so as soon as it is clear. Work done is no reason to go on.
- **The launcher is for people who are not technical.** Read `docs/parts/launcher.md` before working on it.
