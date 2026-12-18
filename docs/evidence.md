# Use every source, in order

Why this exists: hours were lost on trial and error for something that one comparison with the recordings of the original settled in minutes. A try costs a restart and teaches one bit. A recording holds the whole answer. So the cheap, passive sources come first, and the slow or risky ones come last: decompiling, trial and error, and above all changing a game file.

## The rules

1. **Before any experiment, go down the list below, top to bottom.** No row is skipped because it looks unlikely: the unlikely one is the one nobody opened.
2. **An experiment (changing something to see what happens) comes late,** and says what the evidence predicts: "if X is right, changing Y makes Z visible". A try nothing predicted is noise.
3. **Two tries of the same kind that miss: move to the next source,** not a third variation of the same try. Count the tries, not the hours.
4. **Keep the ledger** (below) from the first miss on. "It cannot be determined", and handing a question to the owner, are allowed only when every row is used, ruled out with a reason, or parked with the exact request.
5. **A source that needs the owner is parked, not waited for:** write the request under "Open questions for the owner" in `notes/RESUME.md` and go on down the list. Parking one row never ends the investigation (`.claude/rules/unattended.md`).
6. **New evidence restarts the list** at the first row it touches. A recording that arrives mid-investigation outranks every theory so far.
7. **Subagents get the ledger too:** tell them which rows are used and what they gave. They read and report; they never record or run the game (`.claude/rules/agents.md`).

## The list, cheapest first

**On this computer already, and free**
1. **Recordings of the original** in `local/captures/` (`.pcap`, `.pcapng`, `.mitm`, `.har`), and what `notes/RESUME.md` says each covers. Find the same moment in the recording and compare it field by field with what we send, using one decoder for both (the `decode-traffic` skill). Open every file, not only the biggest: a question is often answered by a file nobody looked in. Also video of the original, patch notes and wiki pages saved before shutdown.
2. **What the client sent us** in `local/logs/`, and a recording of our own server decoded with the same tool as the original's (playbook 28).
3. **The client's own log, settings and crash dumps.**
4. **What the game ships:** scripts, bytecode, type information, string tables, data files, configs (`kit/tools/binstrings.py`, with `--control`). Scripts, bytecode and managed code that have their own decompiler (UnrealScript, GameMaker, Java, .NET, ActionScript) are read here: the output is close to source, and it is still labelled DECOMPILED. Row 11 is for native code.
5. **What this project already knows:** `notes/research/`, `notes/decisions/`, `docs/engines/`, the playbook, earlier batches in `local/feedback/` (is it a repeat?).

**Passive tools**

6. **A memory dump of the running game** (`kit/tools/dump_module.py`), searched with `binstrings.py`. It shows the game's strings, tables and data structures as it really holds them, code that is packed or encrypted on disk arrives readable, and two dumps, before and after an action, show what the action touched (playbook 29). This comes before decompiling, always. Offline copy only, never with anti-cheat, and never while the game is connected to the official servers.
7. **Public sources:** the engine's documentation and source, open reimplementations and community servers of this game or this engine, protocol write-ups, archived wiki pages. Put nothing private in a query: no tokens, account names or paths.
8. **A deliberately wrong answer from our server,** to see whether the client reads that field and where it complains (playbook 33).

**Needs the owner or the live service**

9. **A passive recording of the live service,** while it lasts. The owner plays normally and we watch: Wireshark sees everything (the only tool when the game has anti-cheat); mitmproxy (`mitmdump`) shows web and WebSocket traffic in the clear, but not with anti-cheat, and its certificate is a change to the computer. How: `docs/capture-before-shutdown.md`. **Passive means our code sends the official servers nothing of its own:** a proxy that records the game's traffic is allowed, one that edits, replays or makes up requests is not (`CLAUDE.md`, hard limits). Starting their game, installing the certificate and playing are the owner's: write the checklist, say exactly what to play and which question it answers, and carry on.
10. **Ask someone who played it.** One question, put once, never waited for.

**Last resorts, in this order**

11. **Decompiled native code** (the `find-function` skill). Slow, and a decompiler can merge two functions, mistype a field or miss a virtual call, so it is read only when rows 1 to 10 have not answered. Aim at one function that a dump or a recording pointed to, and check what it says against a dump or a recording.
12. **Trial and error on our own server and the client,** under rule 2.
13. **A change to one of the game's files,** the last of all (`kit/tools/game_files.py`, which keeps the original). Only when rows 1 to 12 are used and nothing else can do the job, and `put` has to say so with `--tried`. Never as a way past anti-cheat. If the owner asked for exactly this change, `--tried` says that.

## Labels

Every claim in a decision, a research note, a report or a code comment carries one label, and says from what:
- **MEASURED:** seen directly, in a recording, a memory dump, a log, or a file or table the game ships. Name it: file, offset or line.
- **DECOMPILED:** read from decompiled code. Name the function address and the build. It is what the program declares, but read through a decompiler, so it can be wrong in ways a dump is not. When a dump or recording confirms it, the claim becomes MEASURED, and the note says what confirmed it.
- **INFERRED:** everything else: reasoned, guessed, taken from analogy or from public documentation. Say what it rests on and what would settle it.

The label tells the next reader how far to trust the claim, and which source is still unspent.

## While the service is live

The recordings stop being makeable the day it closes, so a gap in them is worth more now than at any other time. When a question cannot be answered from rows 1 to 8, put the exact recording it needs at the top of the open questions: what to do in the game, in what order, what to start first, and which question the result answers. When the service is dead, the same gap cannot be filled, so the other rows have to carry the answer: say that in the ledger.

## The ledger

One short list for the question being worked on, in the report (`notes/research/<topic>.md`), or in "Now" in `notes/RESUME.md` for a small one. Start it at the first miss and keep it current. One line a row:

    1 recordings:   login.pcapng, 14:20 to 14:31 covers it. Field 7 is 0x02 there, 0x00 from us. MEASURED.
    2 our logs:     same difference visible in local/logs/web/. MEASURED.
    3 client log:   no error. Silent, so it proves nothing.
    4 shipped data: no table for it.
    6 memory dump:  not needed once row 1 found it.
    9 live record:  not needed.
    11 decompiled:  not needed.

A row says one of: found (what, with its label), checked and does not cover it (why not), none exist, or parked (the request, where it is written). A blank row is the finding to fix.

## Tools that say "nothing"

An empty folder, an empty search and a decoder that skips everything are claims about the tool until the same thing finds something known to be there (`kit/tools/binstrings.py --control`, playbook 10). Count the files in `local/captures/` before writing "no recording exists", and check the file is not a 130-byte git-lfs pointer.
