# Raw server (TCP and UDP)

For games with their own network protocol. Put the ports the game uses in `settings.json`, then write the replies in `messages.py`.

To keep a conversation that works as a regression test: `python kit/tools/regression.py keep --help`.

Every message in both directions is recorded, in hex, in `local/logs/<this folder>/messages.ndjson`.
