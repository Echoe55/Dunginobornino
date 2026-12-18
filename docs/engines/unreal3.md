# Unreal Engine 3

- Game code is mostly UnrealScript in `.u` / `.upk` packages and decompiles very well with UE Explorer. Read it first: it includes the server's side of gameplay, because client and server share one code base.
- Logs, on Windows or in a Wine prefix: `Documents\My Games\<Game>\<Game>Game\Logs\Launch.log`. Settings are in the `Config` folder beside it.
- Try starting the game as a server before writing one: `<Game>.exe server <MapName>?game=<Package.GameClass>`. Many shipped builds still can, or will open a map directly and let others join by address.
- Cooked packages are usually compressed. They need decompressing before a plain text search finds anything.
- Login and matchmaking are normally a separate service over HTTP or a custom protocol; the match is Unreal's own.
