# Source and Source 2

- Content is in `.vpk` files: the VRF command line tool reads them.
- Valve's network protocol and much of the engine are documented publicly, and dedicated servers exist for most Source games. Check whether a server build is still available (SteamCMD) before writing anything.
- Game rules are in `server.dll` (often shipped with the client) with class and property names in plain text. Scripts may be Lua, Squirrel or VScript.
- Launch with `-console -condebug` to get a `console.log`. `sv_lan 1`, `map <name>` often starts a local game at once.
- What needs replacing is usually the matchmaking and inventory service, not the match.
