# .NET, XNA and MonoGame

- Open the `.exe` and `.dll` files in ILSpy and read the source, names and all. Read before capturing or guessing.
- Names like `a`, `b`, `c` mean it is obfuscated: the logic is still all there. Start from strings and library calls, which keep their names.
- Small tests can call the game's own classes by referencing its DLL from a project of ours. Load it from the player's install; do not copy it here.
- Networking is often Lidgren, LiteNetLib or plain sockets. Find the class that reads a byte and switches on it: that is the message list.
