# Custom server starter kit

A starting point for bringing an online game back after its official servers close. It finds the game on your computer, works out the engine, fetches the right tools, and sets up a project for you and [Claude Code](https://claude.com/claude-code) to work in.

**This is not a one-shot solution.** You cannot type "make me a server". This saves you the first few days and a lot of known mistakes; the rest is real work, usually months. The AI does the digging, but you steer: you decide what matters, play the game, and say what feels wrong. Getting to the menu is the easy part, matches take far longer, and some games may not be doable (it depends on the engine, its protection, and what was recorded before it closed).

## Get started

You need Windows, macOS or Linux, your own installed copy of the game, about 3 GB of disk space, and Claude Code. (Another AI tool? Point it at `AGENTS.md`.)

1. On GitHub, press **Use this template** and create a new repository. One for each game.
2. Clone it and open the folder in Claude Code.
3. Say **"run this for Name of the Game"**. It shows the plan, and never installs anything on your computer without you.

**Are the official servers still up?** [Record them now](docs/capture-before-shutdown.md), before anything else: play normally while Wireshark (and, if the game has no anti-cheat, mitmproxy) watches. Nobody can do it later.

## What to say

You talk to it normally; none of these are special commands. A project usually goes like this:

- **Setting up:** "Run this for Name of the Game" · "The servers shut down next month. What should we record first?" · "What does this game connect to, and what will we have to build?"
- **Getting in:** "Point the game at my computer" · "Clean boot" · "It's stuck on the loading screen, find out why" · "I'm at the main menu now! Make sure that doesn't break again"
- **Building the game,** over and over: "Start on the server that runs the game itself", then get one thing fully working first: "Get one gun and one map working, so I can run around and shoot" *(a shooter)*, "Let me drive a car around the city, and have a friend see me do it" *(open world)*, "Get one hero's abilities working from start to finish" *(a hero game)*. Then: "Reloading cancels when I sprint. Fix it, then check every other gun for the same thing" · "In the real game the police gave up after a minute. Here they never do"
- **Other people playing:** "Make a launcher that my friends can use" · "Here's some feedback: *(paste it, with any logs or videos)*" · "What still has no test?"
- **Any time:** "Start" (pick up where you left off) · "Where are we?" · "Keep going, I'll be away for a few hours" · "Why did we decide to do it that way?" · "Is the game still pointed at my computer?" · "Point it back at the real servers" · "Put the game's files back as they were" · "Shut down"

Say what you see and what you expected. You know how the game should feel; the AI has never played it.

## How it works

Your game expects something that is no longer there, so we build a stand-in. What that takes differs a lot (one server, several, or only a login check), so the project starts empty and parts are added as the game turns out to need them.

1. **Look.** Find out what the game connects to, and so what has to be built.
2. **Listen.** Point the game at your own computer and record everything it asks for.
3. **Answer.** Work out each reply, until you can get in.
4. **Play.** Get the game itself running, usually the biggest part by far.
5. **Polish.** Fix what testers find until it feels like the original.

The [roadmap](docs/roadmap.md) has every stage. Throughout, the AI uses every source of evidence in a fixed order, recordings of the original first, then memory dumps, and only last decompiling, trial and error and, as the very last resort, changing a game file ([docs/evidence.md](docs/evidence.md)). Every claim it writes down is labelled MEASURED, DECOMPILED or INFERRED. Its notes live in `notes/`, so no session starts from zero.

## What you get

- **Setup** for Unreal, Unity, Godot, GameMaker, Source, Flash, Java and more, with [notes for each](docs/engines). Other games still get the general tools, such as Ghidra.
- **Starter servers** for web services and for games with their own protocol. They record everything the game sends, which becomes your to-do list. Guides for [a match server](docs/parts/match-server.md) in the game's own engine and [a launcher](docs/parts/launcher.md) for friends.
- **Analysis tools** to search, decompile and photograph the game, and to dump its memory (Windows and Linux only).
- **AI skills and rules:** step-by-step methods (setup, connecting, booting, decoding traffic, finding code, diagnosing, testing, feedback), working rules, and a [debugging playbook](docs/playbook.md) from a real project. Change them in `CLAUDE.md` and `.claude/`.
- **Checks before every commit:** tests and quality scores block it if they slip. Each weapon, map or hero lives in its own file, so fixing one cannot break another. Anything that works can be kept as a [regression test](docs/testing.md).

Folders: `src/` what you build (empty to begin with), `notes/` what is known, `docs/` guides, `kit/` the AI's setup and tools, `local/` private files that stay on your computer. Differences between systems, and Windows games on Linux or Mac: [docs/platforms.md](docs/platforms.md).

## Preferences

All start **on**. Change one by saying so, such as "stop pushing automatically".

- **Never stop to ask:** it decides, banks the question with the default it took, and carries on, so a long job is never left waiting while you are away. Everything it banked comes back to you together at the end of its report, numbered, so you can answer "1 yes, 2 no, 3 your call". Anything only you can do (installing programs, certificates, the hosts file) is banked the same way and skipped
- **Commit and push automatically** (keep the repository private)
- **Carry on to the next step** without waiting for you
- **Use several agents at once:** faster, but uses more of your plan
- **Match the original game exactly**
- **Block commits that fail** the checks
- **Explain things without jargon**

## Safety

- **Your game's files are read-only,** except through one tool that keeps the original first, and changing one is the very last thing it tries. With "never stop to ask" on, it may do so without asking, but only if setup found no anti-cheat. "Put the game's files back as they were" undoes everything. A store's "verify files" can undo or notice a change.
- **Nothing private is uploaded, and the game is not copied.** What we build reads its content straight from your installed game while it runs. Recordings (which hold your login), backups and tester reports stay in `local/`. What it runs is only reachable from your own computer.
- **Live services are left alone.** Recording your own play is fine; sending the official servers anything of its own, attacking or cheating is not. With anti-cheat, do not run the analysis tools while connected to the official servers: it can get you banned. This project never tries to get around it.

These guards catch mistakes, but they are not a locked door. Keep your own backup of a game you could not download again. This is not legal advice: use your own copy, never share the game's files, write your own server code, do not charge for it, and check the law and the game's terms where you live.

## If something goes wrong

Say what happened to the AI; it knows the fixes. The usual ones:

- **A tool failed to install:** ask it to run setup again. GitHub limits downloads per hour, so it may have to wait.
- **Wrong engine, or the game moved or updated:** tell it, and it will check and set the engine.
- **The game cannot connect any more:** ask whether it is still pointed at your computer.
