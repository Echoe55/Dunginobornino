---
name: boot
description: Start everything from a clean state - check the configuration, restart everything we run, then start the game. Use when the owner says "boot", "clean boot", "start everything", "launch the game", "restart" or "let me test", asks what is running, or after a change that only takes effect on a restart. Also use it to add to what booting does, whenever the project gains a part, a build, or something that has to be ready first.
---
Booting is a list of steps in `kit/config/boot.json`. It starts out empty and grows with the project. `kit/tools/boot.py` carries it out.

## Booting

1. **Run it in the background** and read the output when it finishes:
   - The owner asked: `python kit/tools/boot.py up --restart-client`. It closes their game if it is running, which is what a clean boot means.
   - It is for your own testing: `python kit/tools/boot.py up --no-client`. Do not start or close the owner's game unasked: leave it alone, and say so.
2. **`BOOTED` is the only success.** Anything else stopped early, left nothing of ours running, and says why:
   - `WRONG: ... leads to ...`: the redirect is off. The owner has to switch it on (the `connect` skill): park it, and test our side directly (`curl` to the port) meanwhile.
   - `WRONG: the game has changed`: an update. Addresses found before may be wrong, so do not trust them: re-check them (`python kit/tools/project.py check`), note it for the owner, and carry on with what does not depend on them.
   - `... stopped by itself`: its last lines are printed above. Often a port in use: find out what has it, and never stop a program this project did not start.
   - `The game is already running`: it is the owner's. Boot with `--no-client` and carry on.
3. **Tell the owner** what is running, whether the game has contacted us, and exactly what to try. If it has sent nothing by its first screen, go to the `connect` skill.

A boot deletes nothing that was saved. Wiping accounts or progress is a separate request.

## Keeping it complete

**Anything done by hand to get the game running belongs in the list.** Update it in the same change as the thing itself, when:

- **A part is added** that did not come from a starter, or the order matters: a `start` step. What others rely on goes first. Once the list has any step, starter parts have to be in it too; the boot notes any that are missing.
- **Something has to be built, copied or prepared** before it runs: a `run` step, ahead of what needs it. An old build looks exactly like a fix that did not work.
- **A part has to save before it stops:** a `stop` command on its step.
- **A boot failed, or a test was wasted, over something a check would have caught:** a `check` step, so that it can only happen once.
- **The game needs its launcher:** `"launch"` under `"client"`. A Windows game on Linux or a Mac always does.

Keep each step small and named for what it does. Put real work in a script in the part it belongs to, with a test, and only the command in the list. Wait for `ready` text and never for a fixed time. Try the boot after changing it, and shut down again too.

No step may change the computer's settings without the owner's say-so, or a game file at all: that is a last resort, and never part of booting (`.claude/rules/safety.md`).
