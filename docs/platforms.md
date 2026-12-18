# Windows, macOS and Linux

The project runs on all three. Everything that differs is in `kit/tools/platforms/`, one file for each system, all with the same functions. No other file may check which system it is on; add a function there instead.

Run `python kit/tools/...` with the project's own Python, after switching it on once in each terminal:

- Windows: `.venv\Scripts\activate`
- macOS and Linux: `source .venv/bin/activate`

With `sudo`, give the full path, because sudo does not keep that setting: `sudo .venv/bin/python kit/tools/redirect.py apply`

## What works where

- **The starter servers, tests, code checks, decompiling, searching files:** everywhere.
- **Reading a running game's memory:** Windows, and Linux with `sudo`. Not on macOS, which blocks it.
- **Window screenshots:** Windows; macOS after allowing Screen Recording for the terminal; Linux under X, which includes games in Wine and Proton.
- **Some tools exist for Windows only.** Setup says which. Many of them run in Wine.

Analysis does not have to happen where the game runs. A Windows game's files can be taken apart on any system.

## A Windows game on Linux (Proton or Wine)

- The game's Windows folders are inside its prefix. In Steam: `steamapps/compatdata/<app id>/pfx/drive_c/users/steamuser/`, and where these notes say `%LOCALAPPDATA%` look in `AppData/Local` under that.
- The redirect works, as Wine uses the system's hosts file. Certificates depend on the game: if it refuses ours, install `local/certs/ca.pem` inside the prefix too, with `wine control` or `protontricks`.
- Give `kit/tools/dump_module.py` and `kit/tools/capture_window.py` the name of the `.exe`. If several match, use the id they list.

## A Windows game on a Mac

CrossOver, Whisky and similar keep the Windows folders inside a "bottle". The redirect works the same way.

## Port 443

A part needs it when the game uses HTTPS. Linux and macOS keep ports below 1024 for root. It prints what to do if it is refused.
