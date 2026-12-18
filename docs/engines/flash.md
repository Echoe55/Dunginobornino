# Flash and Adobe AIR

- JPEXS (ffdec) decompiles `.swf` files to ActionScript: read it as source. Loaders are common: the first file may only fetch or unpack the real one.
- The browser plugin is gone. Run it with the standalone Flash projector, or with Ruffle if the game is simple enough.
- Flash asks for a policy file before opening a socket, on port 843 or on the game's own port. The client sends `<policy-file-request/>` and a zero byte. **With no valid answer it never connects, and says nothing.**
- Servers were usually SmartFox, ElectroServer, Red5, or plain sockets with XML or AMF. Public servers exist for several.
- Web calls may be AMF rather than JSON: use a library for it.
- Files fetched from the website when running are often not in the download. Check web archives for them early.
