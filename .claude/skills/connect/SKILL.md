---
name: connect
description: Get the game talking to our own server instead of the official one, or find out why it is not. Use for the first connection, when the owner wants to point the game at this computer (or back again), when adding a server name or port, and when the game sends us nothing or shows a connection or certificate error.
---
Before starting:
- **If the official service is still running (`"service": "live"` in `kit/config/project.json`), do not switch the redirect on.** While it is on, the game cannot reach the real servers. Record those first (`docs/capture-before-shutdown.md`), and park step 5.
- Steps 4 and 5 change settings of the whole computer, so the owner agrees to them each time, and runs the commands that need an administrator. Do not wait for that: do steps 1 to 3 and 6's preparation, write steps 4 and 5 under "Open questions for the owner" in `notes/RESUME.md` with the exact commands, and carry on (`.claude/rules/unattended.md`).

1. **Find out what it contacts.** Use every source, cheapest first (`docs/evidence.md`), and do not stop at the first that gives a name:
   - **A recording of the original first.** It answers most of this at once, including the "Nothing arrives" list below: `tshark -r <file> -Y "dns.flags.response == 0" -T fields -e dns.qry.name` lists the names it looked up, `tshark -r <file> -q -z conv,ip` the addresses and ports, and the first packets show whether it is TLS and what the server name says. Open every file in `local/captures/`.
   - The game's own log, and its settings files.
   - The program itself: `python kit/tools/binstrings.py <exe> --grep "https?://|wss?://|\.(com|net|io|gg)\b" --near 2`. If its code is encrypted on disk, search a memory dump instead.
   - Public write-ups: community servers and documentation for this game or engine often list the names and ports.
   - **Live service and no recording yet:** the owner starts the game while Wireshark records it (and, without anti-cheat, `mitmdump --mode local:<game>` for the web traffic in the clear). A dead name still shows up as a lookup. Passive only: we never send the official servers a request of our own. Write the checklist under "Open questions for the owner" and carry on with the rest.
2. **Choose the parts** with stage 2 of `docs/roadmap.md`, and add only the first one contacted: `python kit/tools/new_part.py <name> web` for web addresses, `raw` for a protocol of the game's own. If it is the match of a game whose engine does its own networking, stop: that is a `match` part (`docs/parts/match-server.md`). Set its ports in `src/<name>/settings.json`. For `https://` that is 443.
3. **List the names** in `kit/config/project.json` under `redirect_hosts`. Only names this game uses. A shared service (a store, a login provider, an error reporter) is used by other programs too, so leave those out unless the owner agrees.
4. **If anything uses HTTPS,** run `python kit/tools/make_cert.py`, again after every change to the names.
5. **Redirect.** Tell the owner what it changes and that `undo` reverses it, then have them run `python kit/tools/redirect.py apply` as an administrator (on macOS and Linux, `sudo .venv/bin/python kit/tools/redirect.py apply`). It reports where each name now leads.
6. **Start it all** with the `boot` skill. Watch `local/logs/<name>/`.

Done when the game's first message is in the log. Note the names, ports and steps in `notes/RESUME.md`, then go on with stage 4 of the roadmap.

## Nothing arrives

**If a recording of the original's connection exists, read it before this list:** its names, addresses, ports and first bytes settle items 2 to 5 directly, and our own connection attempt can be recorded the same way and compared line for line.

Check in this order. Stop at an item only when it explains the facts and a visible change confirms it; if the fix does not work, go on down the list. Write which items were ruled out and how (`docs/evidence.md`, the ledger), so that nobody tries them twice.

1. **Our side:** does `curl` to that name and port, from this computer, reach the part and show up in its log? If not, it is not the game.
2. **The name:** did the game look up one we did not list? Games often have a list to fall back on, and some look names up through HTTPS, where the hosts file has no say.
3. **A fixed address:** it connects to a number with no name lookup at all. The hosts file cannot help. Bank the options for the owner, and carry on with the other items.
4. **Another port or protocol:** a recording taken on this computer shows what it tried.
5. **The certificate:** it connects, then drops at once, before sending a request. The game's log often says so. It may carry its own list of trusted certificates, or (under Wine or Proton) use a separate one: see `docs/platforms.md`.
6. **It gave up earlier:** a missing launcher, login or update check means it never tries. Read the game's log from the top.

Getting past 3 or 5 may take changing one of the game's files. That is the last resort, after every source in `docs/evidence.md` (a recording of the original connecting settles most of this without touching the game). Use `kit/tools/game_files.py` (it keeps the original). With `unattended` on and no anti-cheat found, that is allowed without asking (`.claude/rules/safety.md`) once `--tried` says what else was ruled out: make the smallest change, and write the file, the reason and the undo command under "Open questions for the owner". With anti-cheat, or `unattended` off, it is the owner's decision every time: write it up the same way, do not make it until they say so, and work on what does not need it. Never as a way around anti-cheat.

## Pointing it back

The owner runs `python kit/tools/redirect.py undo` as an administrator. `show` confirms it.
