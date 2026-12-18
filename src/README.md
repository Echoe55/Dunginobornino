# What we are building

Empty to begin with, because games differ in what they need. Each part gets its own folder here:

    python kit/tools/new_part.py <name> web|raw|match|launcher|empty

[Stage 2 of the roadmap](../docs/roadmap.md) is how to tell which. For [a match server](../docs/parts/match-server.md), use the game's own engine. For [a launcher](../docs/parts/launcher.md), keep it simple. Inside a part:

- `content/`: one file or folder for each hero, map, mode or item, if it has any. Shared code never names one.
- `tests/`: run by `kit/tools/check.py`.
- `engine/`: code that is not ours, which the quality checks leave alone.
