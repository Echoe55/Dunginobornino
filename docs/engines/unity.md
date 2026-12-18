# Unity

## First look

- Log, on Windows: `%USERPROFILE%\AppData\LocalLow\<Company>\<Game>\Player.log`. Saved preferences are in the registry: `HKCU\Software\<Company>\<Game>`.
- Log on macOS: `~/Library/Logs/<Company>/<Game>/Player.log`. On Linux: `~/.config/unity3d/<Company>/<Game>/Player.log`.
- **Mono** builds have the game's code in `<Game>_Data\Managed\Assembly-CSharp.dll`. Open it in ILSpy and read the source, names and all. This is the easiest case there is: read before capturing or guessing anything.
- **IL2CPP** builds have it compiled into `GameAssembly.dll`. `global-metadata.dat` still holds every class, method and string name.

## IL2CPP

1. Run Cpp2IL on the game folder to get the types back. If it does not support the metadata version, try Il2CppDumper.
2. If the metadata does not start with the bytes `AF 1B B1 FA` it is encrypted. It is decrypted in memory when the game runs.
3. Use the recovered names and addresses with `kit/tools/decompile.py` on `GameAssembly.dll`.

## Network

Find which library it uses, from the DLL or namespace names. Photon, Mirror, Unity Netcode and others each have public documentation and often an open-source server, so the work may be mostly game rules. Otherwise look for classes named Packet, Message, Opcode, Connection.

## JSON

`JsonUtility` ignores unknown fields and leaves missing ones at their default, with no error. Newtonsoft does too unless told otherwise.

## The match server

Many Unity games let one player's client act as the host, or share the server's code in the same assembly: search for `isServer`, `[Command]`, `ServerRpc`, `StartHost`. If it is there, hosting may already be possible.
