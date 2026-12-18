# Godot

- Run GDRE Tools on the `.pck` (or the `.exe`, if the data is inside). It usually recovers the whole project, scripts included: read it as source.
- If the package is encrypted the key is inside the executable.
- A C# game also has readable DLLs: open them with ILSpy.
- Log: in `Godot/app_userdata/<Game>/logs` under `%APPDATA%` (Windows), `~/Library/Application Support` (macOS) or `~/.local/share` (Linux).
- Networking is usually Godot's own: look for `@rpc`, `multiplayer`, `ENetMultiplayerPeer`, `WebSocketPeer`. Server code is often in the same project, and the engine can run it without a window: `--headless`.
