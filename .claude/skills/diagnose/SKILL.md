---
name: diagnose
description: Work out why something does not work, in a fixed order that avoids the usual dead ends. Use when the owner says something is broken, stuck, crashing, slow, ignored or "not working", when the game goes quiet after we answer it, when a search or tool finds nothing, or when a fix made no difference.
---
Do these in order. Most wasted days come from skipping to the theory.

1. **Say what is wrong in one line:** what was done, what should have happened, what did. If that takes a guess, look again before going on.
2. **Is the thing being tested really running?** Is it listening, is it the new build, did the setting arrive? Read it back from the program's own log. Has the game updated (`python kit/tools/project.py check`)? A client that failed to connect may be stuck, so a restart of the game is needed before believing what it does next: put that request under "Open questions for the owner" in `notes/RESUME.md`, do not restart their game yourself, and keep what the client did since as unconfirmed.
3. **Read the game's own log first,** then ours in `local/logs/`. Read everything around the moment it went wrong, not only lines that say "error". Copy logs somewhere safe before anything that could overwrite them.
4. **Compare with the original's recordings, before any theory and before any experiment.** List `local/captures/` and what `notes/RESUME.md` says each file covers. Open every one that could hold this moment, find the same moment, and compare it field by field with ours, with the same decoder (the `decode-traffic` skill). A recording of the original has settled in minutes what hours of trial and error did not. None exist, or none covers this? Write that in the ledger, and if the service is live, ask for one (`docs/evidence.md`, "While the service is live").
5. **Then the rest of the sources that cost no experiment,** in the order of `docs/evidence.md`: what the client sent us, what the game ships (scripts, data, type information), what the project already knows, memory dumps, public documentation and existing servers. Decompiled code comes after all of those, and trial and error after that. Start the ledger at your first miss, and keep it current.
6. **Group the symptoms.** Several failures with something in common usually have one cause, in what they share. If only part of something is wrong, ask when that part is set, not only what it holds.
7. **Found nothing? Test the tool.** Run the same search for something you know is there. If that fails too, the tool is the problem, and nothing it has said so far counts.
8. **Find a case that works,** as close as possible to the one that does not, and compare the two with the same instrument. The first difference is the best lead there is.
9. **Write down the theory and what would prove it wrong.** Then check that. If a change is suspected, switch it off and measure: that it broke "after" the change proves nothing.
10. **If the error names nothing, make it name something:** log which object, message or function, and run it again.
11. **Only now, experiments: one change at a time,** each with a prediction from the evidence ("if this is right, changing Y makes Z visible") and how you will know it worked. No error is not success. Something visible has to change. A try that no evidence predicted is a guess: go back to the list.

Then:
- Keep it fixed: a test that fails without the fix and passes with it (the `regression-test` skill).
- Look for the same fault elsewhere.
- If the cause would have been found sooner by some general rule, add that rule to `docs/playbook.md`.

## When to change approach

Two tries of one kind have missed, the instrument has failed twice on its own plumbing, the same kind of fault has turned up twice, or three theories have been wrong: **take the next source in `docs/evidence.md`, not another variation.** Do not stop and wait. Say what is known and what has been ruled out, then go on down the list. Rows that need the owner (a recording of the live game, a question) are parked under "Open questions for the owner" with the exact request, and the next row is taken up the same turn.

"I cannot tell" ends the work only when the ledger shows every row used, ruled out with a reason, or parked. Put the ledger in the report.
