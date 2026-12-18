# Java and Android

- Decompile a `.jar` with Vineflower (`java -jar vineflower.jar game.jar out/`), an `.apk` with jadx.
- Names like `a`, `b`, `c` mean it is obfuscated. Logic, strings and library calls survive.
- A Java server can load classes from the player's own `.jar` when it runs, so data types need not be rewritten.
- Networking: look for Netty, Mina, KryoNet, or `DataInputStream` and `ByteBuffer`. A big `switch` on one byte or short is the message list.
- Android: game logic may be in native libraries (`lib/*.so`), or the app may be a Unity or Unreal game. If so, see that engine's notes.
- Android: apps normally ignore certificates added by the user, so HTTPS needs a build of the app whose network settings allow them.
