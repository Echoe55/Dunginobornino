# The launcher

What players run to play on a custom server. Until now everything has been for you; this is for people who have never heard of a hosts file. `python kit/tools/new_part.py launcher launcher` adds the building blocks. It comes with no window, because how it looks and what it is made with is your choice.

Wait until there is something worth playing. Testers will forgive a game that is half finished, but not one that they cannot start.

## Keep it simple

- **One big button: Play.** Everything else is secondary. If it cannot be pressed yet, say why beside it and what to do.
- **No jargon.** Not "hosts file", "port" or "certificate", but "Getting your PC ready". Details go behind "More".
- **Every error says what to do next.** "Could not reach Sam's game. Ask them if they are still hosting" and not "ECONNREFUSED".
- **Ask nothing the launcher can find out,** such as where the game is.
- **Hide what cannot be used,** and show only what applies to how this person plays.
- **Nothing to install first.** A zip with everything in it, or one installer.
- **Small,** where possible: people with slow connections will download it for every update.
- **Test it as a new player:** a clean computer, no developer tools, small window, long names. Things that always work for you, do not there.

## Changing the player's computer

- **Ask for administrator rights once, for the one step that needs it.** Never run the whole launcher as administrator, and never restart it to become one.
- **"Set up" can be pressed any number of times,** and "Undo" always works, whatever state things are in. Undo puts back exactly what was there.
- **Read the computer, not a saved setting.** Whether it is set up is what the hosts file says now, not what the launcher remembers doing. A declined permission prompt must leave the launcher showing the truth.
- **Check each step by reading it back.** Commands report success having done nothing.
- **The game's files stay as they are** (`.claude/rules/safety.md`). If one really has to change, keep the original, say so plainly, and expect the store's "verify files" to undo it.

## Ways to play

Support only those the game suits. `settings.json` switches each on or off.

- **Online:** everyone connects to a server somebody runs. The simplest for players. Someone pays for it and looks after it.
- **Host and join (P2P):** one player's computer is the server, and friends join it. Costs nothing, but home internet makes it harder.

A player is in one mode at a time, and changing over undoes the other completely. Show which one clearly: being on the wrong one looks exactly like the game being broken.

### Making host and join work

- **A join code** to copy and paste, instead of addresses. It holds every address that might work, as the host cannot know which will.
- **The joiner tries all of them at once** and uses what answers: same home network, a VPN such as Tailscale or Radmin, then the internet.
- **Open the host's router automatically** (UPnP, then NAT-PMP), and close it again afterwards.
- **Be honest about reach.** Many providers share one address among customers (CGNAT), and then the router says yes and nobody can get in. Only a real connection from outside proves that it works. Otherwise suggest a VPN.
- **The firewall is for hosts only,** on every network type: a VPN counts as a public network.
- **Show names, not addresses:** who is connected, and their ping.
- **Anyone with the code can join,** so say so. The host's address is inside it: it is for friends and not for posting publicly.

## Logs

Nobody can describe a bug, so let the logs do it:

- **"Export logs" in every version,** one click, giving one zip of the game's logs, ours, and the version.
- **Leave out secrets and the player's name** before it is zipped. Say what is in it, and send nothing by itself: the player decides.
- **A file that cannot be read is listed and skipped.** It must not stop the rest. Games hold their logs open.
- **Include only the newest crash dump:** they are hundreds of megabytes.
- **Detailed logging is a switch, normally off.** It can slow the game enough to look like a bug.

## Releasing

- **One version number,** in the launcher, in the zip's name and in every log export, along with the exact commit. Otherwise a report cannot be matched to what was played.
- **List what goes in, never what stays out.** Copying everything and excluding some is how a private key or a game file gets shipped.
- **Never ship a private key that other people's computers trust,** nor anything from the game. The launcher finds the player's own installed copy and points the server at it, so that the server loads straight from the game's own files.
- **Run the finished zip** before sending it out, not the project it was made from.
- **Say which version of the game it needs,** and check it on starting.
- **Keep players' saves and logs outside the launcher's folder,** where an update will not delete them. Back up logs before rebuilding over them.
- **Antivirus may complain** about unsigned programs. Never tell people to switch it off. Sign it if you can, publish a checksum, and report a false alarm to the vendor.
- **Do not look official.** Your own name and artwork, with a line saying that it is a fan project.
- **Publishing is the owner's decision,** every time.

## What to make it with

Anything that gives one download with no installation. The building blocks are Python, and can be packed into a program with PyInstaller. A web-based window (Electron, Tauri) looks better with less work, but Electron adds over 200 MB; use the blocks as a guide there. Choose once, and record why.
