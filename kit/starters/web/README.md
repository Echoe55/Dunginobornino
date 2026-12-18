# Web server (HTTP, HTTPS, WebSockets)

Records every request the game makes, and refuses what it cannot answer yet, printing it as `NOT IMPLEMENTED`.

- `features/`: one file per area, such as login. Copy `_example.py`.
- `content/`: one file per hero, map or item, if this part needs any. Delete the folder if not.
- `tests/`: played back before every commit. To keep something that works: `python kit/tools/regression.py keep --help`.
- `core/`: the machinery. `settings.json`: the ports.

Log: `local/logs/<this folder>/requests.ndjson`. What the game asked for and did not get, most asked first: `/_custom/unhandled`.
