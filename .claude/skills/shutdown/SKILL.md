---
name: shutdown
description: Stop everything this project runs, cleanly, and leave the computer as it was. Use when the owner says "shut down", "stop everything", "close it", "kill the server" or "I'm done", wants to play on the official servers, or before something that needs our side to be off. Also use it to add to what shutting down does, when the project gains something that has to be saved or put away.
---
1. **Is anybody playing?** If others are connected, do not cut them off: stop nothing, say who is connected, and carry on with other work. The owner repeating the instruction after being told is the go-ahead.
2. **Save what would be lost:** copy any log that the next boot overwrites to `local/logs/`.
3. **Stop it:** `python kit/tools/boot.py down`. This stops our parts, last started first. Add `--client` only when the owner wants the game closed too.
4. **`SHUT DOWN` is the only success.** If something is still running, say what. Never stop a program this project did not start.
5. **Going further, only if the owner asks:**
   - To reach the official servers again: they run `python kit/tools/redirect.py undo` as an administrator.
   - To put back game files that were changed: `python kit/tools/game_files.py status`, then `revert`.
6. **Tell the owner** what was stopped, and anything left changed: the redirect, or game files.

"Stop" can also mean "stop what you are doing". If it is not clear which, take it as "stop what you are doing" and say so; nothing is shut down on a guess. Shutting down is not the end of the session: carry on with whatever does not need the server.

## Keeping it complete

Shutting down uses the same list as booting (`kit/config/boot.json`), backwards. When a part has to save, sign off or tidy up before it stops, give its step a `"stop"` command. If a shutdown left something behind, fix that in the list rather than by hand.
