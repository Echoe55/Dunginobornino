# Record the official servers while you can

Once they close, nobody can make these recordings again. Do this before any other work.

Only record your own account playing normally. Do not send the servers anything the game would not send by itself: a recording tool only watches, and nothing we write ever replays or changes a request.

**If the game has anti-cheat** (setup tells you), use only Wireshark, which watches the network and does not touch the game. Skip anything below marked *not with anti-cheat*.

## What to record

Tick these off. Do the first group today.

- [ ] Starting the game and logging in, from a cold start
- [ ] Every menu: profile, shop, friends, settings, inventory
- [ ] Forming a group, inviting a friend, accepting an invite
- [ ] Queueing for, joining and finishing a match, in every mode
- [ ] The tutorial or training area
- [ ] Every hero, class or weapon, using everything it can do
- [ ] Disconnecting and reconnecting during a match
- [ ] Video of all of it, at 60 frames a second, with the interface visible

And save:

- [ ] A backup copy of the installed game. Turn off automatic updates first
- [ ] The game's log and settings folders
- [ ] Patch notes, wiki pages and balance tables: they disappear too
- [ ] Anything that can be exported from your account

## How

**All network traffic**, with Wireshark: choose your network, start, play, stop, save to `local/captures/`. Start recording *before* the game, and make one file for each activity, named for what you did. Note the times in a text file beside it.

**Web traffic in the clear**, with mitmproxy (*not with anti-cheat*): Wireshark sees only that encrypted traffic happened. Run:

    mitmdump --mode local:GameName -w local/captures/login.mitm

and install its certificate when it asks ([instructions](https://docs.mitmproxy.org/stable/concepts/certificates/)). If the game refuses to connect, it checks certificates itself; use Wireshark alone.

## Afterwards

- Open each file and check it holds what you think it does.
- Write one line for each under "Evidence we hold" in `notes/RESUME.md`: the file, what it covers, how it was made. A recording nobody knows about is as good as none. The AI starts every investigation from that list (`docs/evidence.md`).
- Back them up off this PC.
- **Never publish them.** They contain your login. Change your password when you are finished.

When it has all closed, set `"service": "dead"` in `kit/config/project.json`.
