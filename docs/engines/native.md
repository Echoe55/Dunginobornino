# Custom or unknown engine

Setup did not recognise the engine, or it is one with no special tools. Expect more work, in this order.

1. **Name it.** Run Detect It Easy (`local/tools/die`) on the executable: compiler, packer, protector. Search the text in it (`python kit/tools/binstrings.py <exe> --grep "engine|version|copyright"`) and look at credits and licence files.
2. **Look for leftovers:** `.pdb` or `.map` files, a debug build, a server program, scripts (`.lua`, `.py`, `.js`), type names in the text (`.?AV` marks a C++ class name, which gives its vtable), `-server` or `-dedicated` style options.
3. **File formats.** The first four bytes usually name the format. ImHex helps. High entropy throughout means compressed or encrypted: try zlib, LZ4, Zstandard and Oodle before assuming a custom one. Check whether modders have already written a reader.
4. **Network.** Capture, then vary one thing at a time and compare: same action twice, then one difference. Look for length, sequence number and message id in the first bytes. Find the function around `recv` / `recvfrom`, and the big `switch` on the message id behind it.
5. **Encryption.** Find where the plain bytes go in, and read them there in your own client, rather than attacking the cipher.

If you work out which engine it is, add it to `kit/setup/engines.json`, with notes here for next time.
