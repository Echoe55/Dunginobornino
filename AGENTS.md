# For any AI agent

The instructions for this project are in `CLAUDE.md`, and they apply to you whichever tool you are. Read these before doing anything:

1. `CLAUDE.md`
2. `.claude/rules/safety.md`: **the game's files are read-only, and changing one is the last resort**: only when the owner explicitly asks (or the unattended exception there applies), and then only with `kit/tools/game_files.py`
3. `docs/evidence.md`: every source of evidence, in order. Recordings first, memory dumps before decompiling, trial and error and game-file changes last
4. `.claude/rules/agents.md`: other agents may be working here too. Subagents only read, and you commit only your own files
5. `notes/RESUME.md`: where things stand

If asked to set up, or given the name of a game, follow `.claude/skills/setup/SKILL.md`. The other skills in `.claude/skills/` are instructions too.

Claude Code runs `kit/tools/guard.py` automatically before each edit and command. If your tool does not, nothing will stop you: keep to the rules yourself.
