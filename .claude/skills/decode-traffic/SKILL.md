---
name: decode-traffic
description: Turn recorded network traffic into an understood message format, and check our own messages against the original's. Use when there is a recording (.pcap, .pcapng, .mitm, .har) or a log in local/logs to make sense of, when working out a game's packets or protocol, or when the game rejects or ignores what we send.
---
A recording of the real servers is the best evidence there is. Recordings hold login tokens: keep them in `local/captures/`, and quote only the bytes that matter.

Tools: `tshark` (with Wireshark; on Windows usually `C:\Program Files\Wireshark\tshark.exe`) and `mitmdump`. Our own parts already log every message in `local/logs/`.

**Use every recording, and go to the next source when one runs out** (`docs/evidence.md`). The order: every file in `local/captures/` (not only the biggest), our own logs in `local/logs/`, then what the game ships, decompiled code and public write-ups of the protocol. Trial and error against the client comes after all of those, and only as a prediction.

**No recording, or none that covers the question, and the service is live (`kit/config/project.json`)?** The owner's own play, recorded passively, is the best source there is, and it cannot be made after the shutdown. Write the exact request at the top of "Open questions for the owner": what to do in the game, in what order, and which question the result answers. Wireshark records everything and is the only tool with anti-cheat. `mitmdump --mode local:<game> -w local/captures/<what>.mitm` shows web and WebSocket traffic in the clear, not with anti-cheat (`docs/capture-before-shutdown.md`). Passive only: our code never sends the official servers a request of its own, replays included. Then carry on with the other sources while waiting.

## 1. See what is there

- **List and open every file:** `local/captures/`, with a line for each in the ledger. Note which moments each covers.
- **Is the file real?** One of about 130 bytes is a git-lfs pointer.
- **Who talked to whom:** `tshark -r <file> -q -z conv,udp -z conv,tcp`. The busiest conversation is usually the match itself.
- **Web traffic:** `mitmdump -nr <file> --flow-detail 3`. That is readable already, so go straight to step 4. Read the headers too.
- **Is the rest encrypted?** TLS shows up as such. Otherwise look at the bytes: readable text or repeated patterns mean it is not. Look before assuming: match traffic often is not, even when the web traffic is.
- **Is the protocol a known one?** Check the engine's notes in `docs/engines/`, and the networking library setup found. A known protocol has documentation, and often a decoder.

## 2. Get the messages out

- UDP: `tshark -r <file> -Y "udp.port == <port>" -T fields -e frame.time_relative -e udp.srcport -e udp.payload`
- TCP: `tshark -r <file> -q -z "follow,tcp,raw,<stream number>"`. TCP is one long stream, so a packet is not a message: find the lengths first.

Split them by direction. Start with the first few each way, which are the same in every session and have the least in them.

## 3. Work out the format

1. **The outline.** Line up several messages of the same kind. Bytes that never change are a marker or version. One that always equals the number of bytes left is a length. One that goes up by one is a sequence number. One with few values, each with its own shape of message, is the message id.
2. **One difference at a time.** Compare two recordings. If there are not two, list under "Open questions for the owner" in `notes/RESUME.md` the same thing done twice and then with one change, and carry on with what is already recorded. What moved is that field.
3. **Use what is known:** names, coordinates, item counts, the time. Search for them in both byte orders, as whole numbers and as decimals.
4. **Nothing lines up?** It may be packed in bits rather than bytes, compressed (zlib, LZ4, Zstandard, Oodle) or encrypted. High entropy throughout means one of the last two.
5. **Ask the program, in this order.** First a memory dump taken while the game handles the message: the buffer it parsed, and the structure it filled, are in it (`kit/tools/dump_module.py`, playbook 29). Only when that runs out, find the function that reads the message (the `find-function` skill, a last resort). Its order of reads IS the format, and it is DECOMPILED until a dump or a recording confirms it.

## 4. Write a decoder and prove it

- Put it in the part that needs it, with a test. Use made-up or scrubbed bytes in the test, never a real token.
- **It has to use up every byte of every message of its kind, across the whole recording.** Print how many it decoded out of how many there were, and the first one that failed. "It decoded the one I tried" is not proof.
- **Anything unknown stays visible,** as `unknown_1` with its raw value. Never skip it in silence, or name it on a guess.
- Write the format up in `notes/research/`: each field's position, size, meaning, and MEASURED, DECOMPILED or INFERRED (`docs/evidence.md`).

## 5. Check our side

Decode our own messages with the SAME decoder, next to the original's for the same moment. Compare field by field, in order, then the order and timing of the messages. The first difference is where to look. The right shape can still carry wrong values, such as leftover memory or a default the original never sent.

When a replay of a recorded answer works and ours does not, replace one field at a time until it breaks.
