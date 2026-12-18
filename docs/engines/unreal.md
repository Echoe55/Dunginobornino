# Unreal Engine 4 and 5

## First look

- Logs and settings, on Windows: `%LOCALAPPDATA%\<Project>\Saved\Logs` and `\Config\Windows` (UE5) or `\Config\WindowsNoEditor` (UE4). The log's first lines give the platform name, which is the settings folder's name. Crash dumps can be in a different `Saved` folder from the log.
- The same on macOS: `~/Library/Logs/<Project>` and `~/Library/Application Support/Epic/<Project>/Saved`. On Linux: `~/.config/Epic/<Project>/Saved`. A Windows game under Proton keeps them in its prefix (`docs/platforms.md`).
- `Engine.ini` there can turn logging up: `[Core.Log]`, then `LogNet=Verbose`, `LogHttp=Verbose`, `LogJson=Verbose`. The game may delete the file on exit, so write it before each launch.
- Content is in `Content/Paks`. `.pak` alone is UE4 style; with `.utoc` / `.ucas` it is UE5 IoStore. If it will not open it is encrypted, and needs a key.
- Is there a `Script/` or `Binds` folder, or anything else with class and function names in plain text? That is worth more than any tool.

## Reading content

- Cooked UE5 assets do not store property names, so every reader needs a mappings file (`.usmap`) made from the running game. **Without one tools show assets as empty rather than failing.** Prove a reader works on an asset you know first.
- For anything repeated, write a small command-line reader on the CUE4Parse library. Its Blueprint bytecode lists are C# fields, not properties: reading them by reflection as properties silently gives nothing. Turn lazy loading off.
- Blueprint bytecode is readable, and declares both sides of a native call: the parameters pushed, and the local that takes the result.
- A path lookup usually needs the full path WITH `.uasset`.

## Finding native code

Function names exist as plain text for anything Blueprint can call. The chain: name, then the 16-byte `{name pointer, function pointer}` entry in a registration table, then that small function, whose last call is the real one. `UE_LOG` text is reached through a static record, not directly. Forks change engine classes AND engine function signatures: check both against stock.

## JSON and HTTP

A field Unreal cannot match keeps its default, with no error. `FText`, enums and asset ids have specific text forms: copy the client's own.

## The match server

C++ in Unreal, rather than a hand-written one in another language: [why](../parts/match-server.md).

The practical route is a dedicated server built from the SAME engine version as the game. It needs the engine source from Epic (link a GitHub account). Declare the game's classes, with the same names and replicated properties, in C++.

- **Mount the player's own content containers into the server when it runs** instead of copying assets. Then the server has every mesh socket, curve and Blueprint the client has. Reading one of those beats a hand-tuned constant.
- **The class checksum** decides if the client accepts a replicated class. It runs over the parent chain, then name, type and array size of each replicated property, expanding nested structs. `NotReplicated` members are skipped. A non-replicated member INSIDE a replicated struct counts. Port the hash to a script and search, rather than trying one build at a time.
- **Unversioned properties are slot numbers.** A missing, extra or misordered property shifts all that follow. Widths matter: a delegate is not an int. Keep no "unresolved" placeholder in a header.
- **Parameter counts.** A Blueprint calling a native that has a different number of parameters can hang the server with no error.
- **Delegates carry no types.** Read the bound event's parameters before declaring one.
- **The class default object is the baseline.** A property equal to the server's default is never sent. Put the CLIENT's default in the constructor, and the wanted value on the spawned object.
- **Subobjects before references** to them, even within one packet.
- **Asset conversions done in the editor never happen on a cooked server.** Data saved in an old layout may be ignored by a newer runtime: "applied" is not "took effect".
- **Locally predicted abilities** cannot be triggered by an event on a dedicated server, as nobody is local there.
- **Timers on an ability die when it ends.** A graph that expects them later needs the instance kept.
- **Initialise every struct member** that can travel in a message.

## Building and running the server

- Cook, build, stage and run are separate. The cook uses the EDITOR build, so a new module needs the editor target built too, or the cook stops with no error.
- Reading the command line in a static initialiser runs before it exists, and the server exits without a log. Read flags inside functions.
- A handled `ensure` can stall the server long enough to drop the client. "It kicked me" means search the log for `Handled ensure`.
- `-FORCELOGFLUSH` with verbose logs can make the server many times slower. For diagnosis only. Without it, the last lines of a crash are lost.
- Crash reports need the `.pdb` from the SAME build beside the `.exe`.
- `checkSlow` is compiled out of Development builds, so a null pointer shows up one line later as a plain crash.
