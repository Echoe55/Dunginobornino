# GameMaker

- Open `data.win` (`game.ios` on macOS, `game.unx` on Linux) with UndertaleModTool's command line. Code decompiles to readable scripts unless the game was compiled with YYC, in which case the logic is in the `.exe` and `data.win` has only the content.
- Networking is the `network_*`, `buffer_*` and `http_*` functions. `buffer_write` calls in order ARE the packet format.
- Saves and logs: `%LOCALAPPDATA%\<Game>` (Windows), `~/Library/Application Support/<Game>` (macOS), `~/.config/<Game>` (Linux).
