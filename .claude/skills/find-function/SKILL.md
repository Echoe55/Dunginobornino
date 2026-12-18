---
name: find-function
description: Last resort, after recordings, logs, shipped data and memory dumps have not answered it - find and read the function in the game's native code that does a particular thing. Use when the question is "what does the client do with this?" and the game is compiled (C or C++).
---
**Decompiling is a last resort.** First use the cheaper sources of `docs/evidence.md`: a recording, the client's log, a script or type shipped with the game, and above all a memory dump (step 1). A recording also hands you the anchor: the id or a string of the message the function reads. Read code only for what none of those can tell, and write what they said in the ledger before starting. What you read here is labelled DECOMPILED, and becomes MEASURED only when a dump or a recording agrees with it.

1. **Dump first, and search the dump before reading any code.** Get the game into the state where the feature is running, then `python kit/tools/dump_module.py <process> local/dumps/<state>.bin`, and again after the action. Strings, tables and structures are in it as the game really holds them, and the difference between the two dumps shows what the action touched. If setup noted packed or encrypted code, the file on disk is noise and the dump is the file. Offline copy only, never with anti-cheat, never while connected to the official servers. Still need the function? Decompile the dump, aimed at one address the search found.
2. **Find an anchor:** a log message, error, URL path or setting name. `python kit/tools/binstrings.py <file> --find "text" --control "<text you know is in there>"`
3. **Find what refers to it.** Look for (a) an instruction that loads its address; (b) its 8-byte address stored in a table, or in a log record which code then loads; (c) an entry pairing a name with a function, which is how reflection tables work. No direct reference is normal: try the next. In C++ a function may be reached only through a vtable, so "nothing calls it" needs both direct calls and vtable slots checked.
4. **Read it.** `python kit/tools/decompile.py <file> notes/research/<name>.c <rva> --depth 1`
5. **Check it is the right function.** Ghidra can swallow a neighbour. All zeros in a dump means it has not run yet.
6. Write down the address, the build it came from, and what it does in `notes/research/`, so that nobody has to find it twice.

Tells:
- Every stored value matches and it still behaves differently: something that looks like reading a field is a virtual call.
- Works for one thing and not another: run both, and compare. A working case is the best instrument there is.
