# The debugging playbook

Every rule here cost at least a day to learn, and several cost a week. Add to it when a technique turns out to hold for more than one bug.

## Finding out what the client wants

**1. Look for what the client SENDS before working out what it holds.** Clients tell servers about themselves all the time: presence, telemetry, status updates. One of those is often a complete dump of the internal state you were about to spend a week decompiling. Empty path segments show missing state (`/parties/` with no id means it has no party). Query strings leak real ids. Very high request counts are a retry loop, and point at the broken thing.

**2. Request and upgrade HEADERS are part of the message.** Versions, protocol names and message markers are announced there.

**3. Check for a recording first.** A capture of the real thing beats any amount of inference. Web traffic is usually encrypted, but game traffic over UDP often is not: look before assuming. Open every file in `local/captures/`, and compare the same moment with ours before trying anything (39).

**4. No error does not mean it read your data.** Most JSON readers skip a field they do not recognise, and leave the default. A wrong name and a missing field look identical. Get positive proof: a value you sent has to show up somewhere.

**5. Send a superset, then narrow.** Because unknown fields are ignored, several plausible names can be sent at once. Once it works, remove them one at a time. Only a wrong TYPE on a right name fails loudly.

**6. Ids are often keys into a table.** An invented one is quietly rejected. Find the list of legal values: an enum, a string table, a data file. Grep the client's log for "failed to find".

**7. How often is it asked for?** Something polled every few seconds can be tested in seconds. Something read once at startup needs a restart. Know which before planning an experiment.

**8. Serve numbers that go up.** Many clients drop a document whose version is not higher than the one they have. Never send one in reply to a call that the document itself triggers: it loops.

**9. Ask someone who played it.**

## Not being fooled by your tools

**10. An empty result is a claim about the tool.** A missing program, a wrong encoding, a wrong key and a swallowed error all print nothing. Run the same search for something you know is there. If a tool says "nothing" for EVERY input, it is the tool.

**11. Compare names in order, never counts.** Three against three can still be two of them swapped. Print the first position that differs. An extra one at the end is harmless; an extra one in the middle shifts everything after it.

**12. Then check four more things,** because each hides from the one before: the byte width of each field, the parameter count and types of each call, the chain of parent classes, and the order of sending.

**13. A check that cannot fail is not a check.** If the expected value was computed from the same assumption as the thing tested, they agree even when both are wrong.

**14. A file list is not coverage.** "The file is in the patch" says nothing about whether the change is in the file.

**15. The instrument can BE the bug.** Verbose logging flushed on every line can slow a server several times over, and then you debug the slowness. Before treating lag as a bug, measure the frame time with the logging off.

**16. Look as often as the thing lasts.** Half a second on screen cannot be judged from one screenshot a second.

**17. A wrong result from a window you picked is a claim about the window.** Compare whole objects, or name the offset from the code first.

**18. Group the failures before reading any one of them.** Identical numbers on unrelated items point at what they share: a parent class, a build flag. Twenty errors are rarely twenty problems.

**19. A prediction that misses is first of all evidence about the prediction.** Test the model on a case whose answer you know before deciding that the data hides something.

## Cause and effect

**20. A timeline is not a bisect.** "It broke after that change" is a guess. Switch the change off and measure. Intermittent faults will produce whatever timeline you look for.

**21. Keep a control.** Run a case that works beside the one that does not, with the same instrument.

**22. When an error names nothing, make it name something.** Add the object, function and offset to the message. Cheap, and it usually points somewhere nobody was looking.

**23. If the client rejects a number, find the formula and search offline.** A checksum mismatch that takes ten minutes per try in the game takes milliseconds in a script. Port the algorithm, validate it on a known case, then try every candidate.

**24. A partly right screen says WHEN, not WHAT.** Parts that refresh recover from late data. Parts set once do not. The broken part is probably the one that was set once, before the data came.

**25. Send the object before anything that refers to it.** Being in the same packet is not soon enough.

**26. A value equal to the default may never be sent.** If both sides are supposed to share a default and do not, nothing is logged.

**27. Initialise everything that goes over the network.** A message with the right shape can still carry leftover memory.

**28. Capture your own server too,** and decode it with the same tool as the original. The difference is the bug.

## Reading compiled code

**29. Packed on disk? Dump it from memory.** It has to be readable to run. See `kit/tools/dump_module.py`. A page of zeros means "has not run yet", so make the game do the thing, and dump again. Comparing dumps from before and after shows what the action ran.

**30. No callers is not "never called".** It may be virtual: look in the vtables.

**31. Logged text may have no direct reference.** The code points at a record, and the record points at the text.

**32. Scripts beat native code.** If the game ships scripts, bytecode or type information, read those first (row 4 of `docs/evidence.md`). Decompiling native code is the last resort: dump first (43).

**33. A wrong answer is a probe.** A deliberately malformed reply shows whether the client reads that field at all, and where it complains.

## Running things

**34. Find the settings file the game really reads.** Set something visible in it and see the effect. Some games rewrite or delete their settings on exit.

**35. Read the client's own log first.** It often states the error outright. Find the real log: there may be an old one that looks like it.

**36. After a failed connection the client may be stuck.** Restart it before believing anything else it does. Restarting only the client is not a full reset if the server remembers the session.

**37. Read your settings back.** Log the value that was USED, compare it with the one asked for, and refuse the result if they differ.

**38. Reproduce without a person.** Build a way to run one ability or screen headlessly and check the result. The sooner this exists, the faster everything after it goes.

## Using everything

The full list, the labels and the ledger are in `docs/evidence.md`.

**39. Trial and error is the last source, not the first.** A try costs a restart and teaches one bit; a recording of the original holds the whole answer. Hours of tries were once ended by "compare with the recording". Before the first try, compare the same moment in every recording with ours, then read the other free sources. Each try after that says what the evidence predicts.

**40. Two misses of one kind: change source, not value.** A third variation of the same try is the same try. Take the next row of the list.

**41. "Cannot tell" is a claim about the list.** It holds only when every row is used, ruled out with a reason, or parked with the exact request. A source that needs the owner (a recording of the live game, a question) is parked, and the next one is taken up the same turn.

**42. A recording nobody knows about is as good as none.** List what is in `local/captures/` in `notes/RESUME.md`, with what each file covers, and name the relevant ones when briefing an agent.

**43. Dump before you decompile.** A memory dump holds what the game really has: strings, tables, structures, and code that is packed on disk. Two dumps around an action show what the action touched. Decompiling is slow, and the decompiler can merge two functions, mistype a field or miss a virtual call. Search the dump first, and decompile only the one address it points at.

**44. Label what a claim rests on: MEASURED, DECOMPILED or INFERRED.** DECOMPILED is a declaration read through a tool that can be wrong. It is promoted to MEASURED only when a dump or a recording agrees, and the note says which.
