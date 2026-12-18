# Launcher

Building blocks for what players run. Read `docs/parts/launcher.md` first: it is mostly about keeping things simple for them. There is no window yet; what to make it with is your choice.

- `settings.json`: the name, version, ways to play (online, join, host), ports, and where the logs are.
- `settings.py`: reads it, and says in plain words what is wrong with it.
- `addresses.py`: what addresses this computer has, and how likely it is that a friend can reach them.
- `join_code.py`: turns a host's addresses into a code to paste, and back.
- `log_export.py`: one zip of every log, with secrets taken out. It uses `kit/tools/scrub.py`, so pack that as well.

Still to add, for the game in question: setting up and undoing, starting the game, opening the router (UPnP), and carrying the traffic to a host.
