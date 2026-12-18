# Working with other agents

Assume somebody else is working in this folder: a subagent, or another session. Anything changed that you did not change is theirs.

## Subagents are read-only

- **The main agent does all the changing:** edits, builds, booting, staging, committing and pushing. A subagent looks things up and reports back.
- **A subagent writes one file,** its report in `notes/research/`, at a path you give it. Anything temporary goes in the temporary folder.
- **It never** commits, stages, pushes, builds, starts or stops anything, runs something heavy, or edits `notes/RESUME.md`, `notes/decisions/` or `CLAUDE.md`.
- **Say so in its instructions.** It does not know unless you tell it. The `researcher` agent has all this built in; use it where you can.
- **Give it what it needs:** one question, what is already known, what has been ruled out, where to look, and where to write the report. It sees nothing of your conversation. Give it the ledger (`docs/evidence.md`): which sources are used and what they gave, and list the recordings in `local/captures/` that may cover the question, by name. An agent that is not told about a recording does not look for one.
- **Check what comes back** before relying on it, the surprising parts first. It sounds just as sure when it is wrong.
- **While it works, do not do the same thing yourself.** If it goes quiet, look for its report before starting another.

If the owner wants agents that write code, give each its own worktree, and bring the work together yourself.

## Committing

- **Only the main agent commits and pushes.**
- **When:** the `commit_and_push` preference decides. On (the default), commit and push each finished piece of work without asking. Off, do either only when the owner asks, and treat them as two questions. It only starts once the project is set up.
- **A finished piece of work** is one thing that works, with the checks passing: not a half-done change, and not a day's worth at once. The message says what changed and why.
- **Before the first push,** check that the repository is private (`gh repo view --json visibility`). If it is public, or that cannot be found out, do not push: bank the question and carry on committing.
- **Before every push,** look through what is going out for anything private: names, tokens, paths, the game's own files. What has been pushed cannot be taken back.
- **Push the current branch to its own remote, and never with force.** If it is refused because someone else has pushed, and nothing in the folder is another agent's, bring theirs in and run the checks again. Otherwise bank it for the owner and carry on with work that does not need the push.
- **Stage your own files, by name.** Never `git add -A`, `git add .` or `git commit -a`: they take in other people's half-finished work.
- **Name them in the commit too:** `git commit -m "..." -- <your files>`. Somebody else may have staged something, and a plain commit would include it. New files have to be added first.
- **Look before and after:** `git status` and `git diff -- <your files>` first, `git show --stat` afterwards. If anything there is not yours, say so.
- **Somebody else's change is in the same file?** Do not commit that file. Bank it for the owner.
- **Never undo what is not yours.** No `git stash`, `git reset --hard`, `git checkout -- .`, `git restore .` or `git clean`: that is how work gets lost for good. The same for switching branch, rebasing or pulling while there are changes that are not yours.
- **The checks fail because of somebody else's unfinished work?** Carry on with other work, and bank it for the owner. Do not repair it, and do not skip the checks.
- **Never rewrite what has been pushed.**

## Sharing the computer

Only one agent builds, boots or uses the game at a time, and that is the main one. A second build can corrupt the first, and a boot ends whatever the owner or another agent was testing. Before booting, see what is running: `python kit/tools/boot.py status`.
