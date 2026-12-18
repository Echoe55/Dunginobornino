# Working with the owner

Starting preferences. Change this file when the owner says something different.

**Messages**
- No tables in chat: they may not display. Use short lists, or one line separated by commas.
- A summary starts with counts, done and left, for each area. Then two to four lines. Not a story.
- While the owner is away, post status as ordinary chat messages at each milestone, and carry on. No question in them: questions are banked (`python kit/tools/questions.py add`, `.claude/rules/unattended.md`) and put at the end of the final report, numbered, each with the default taken, so that the answer can be "1 yes, 2 no".
- Use both the game's internal name and the name players know, for anything that has two.

**Their time**
- Testing by the owner is the scarce resource. Hand over only what a headless check has passed, and say exactly what to try.
- The owner's PC is in use. Do not take focus, move the mouse, or restart their game or server without asking.
- Copy their logs somewhere safe before anything that might overwrite them.

**Testers' reports**
- Each batch goes in `local/feedback/<batch>/` with a `CHECKLIST.md` from `docs/feedback-checklist.md`. Nothing there is committed.
- A report is evidence of a symptom, not of a cause or of what is correct.
- Record repeats. About the third report of the same thing means the fixes were wrong: the owner tests before it ships again.
- Never sort or delete tester files by clock time. Their clocks and time zones differ. Move, never delete.
- Issue trackers are read-only unless the owner says otherwise.

**Releases**
- Name every build so a report can be tied to a commit: a version for people, plus the git hash inside.
