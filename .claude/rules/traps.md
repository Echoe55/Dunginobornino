# Traps

Each of these has cost hours, usually by looking like a finding. Most are from Windows; the ones for other systems are at the end.

**Searching**
- `strings` is not installed in Git Bash, and `grep -a` cannot see UTF-16 text. Both look like "not found". Use `kit/tools/binstrings.py`.
- `grep` does not read `\t`. Use `grep -P`.
- Git Bash rewrites arguments that start with `/`. For such a path set `MSYS_NO_PATHCONV=1`.

**Files**
- Files may be CRLF. A multi-line search string built with `\n` then never matches. Read with `newline=''` and check.
- Anything compared byte for byte (patches, recorded packets) needs a line in `.gitattributes`, or checkout changes it.
- A file of 130 bytes that should be large is a git-lfs pointer: `git lfs pull`.
- Windows PowerShell 5.1: pass `-Encoding utf8` when writing. No `&&`, `||` or `?:`.
- A list argument with commas arrives as one item or only the first. Use `+` between values.

**Processes**
- Never pipe a server start into anything (`| tail`). The server keeps the pipe open and the command never returns. Redirect to a file.
- Git Bash `ps` and `pkill` do not see Windows processes. Use `Get-CimInstance Win32_Process` and match the command line.
- Do not end a background command with `&`: its children die with it, possibly half-way through writing a file.
- Before booting anything for the owner, stop leftover background chains by command line. One can restart or replace what they are using.
- "Started" is not "listening". Check the port, and ask it something.

**Builds**
- Build, deploy-to-test-folder and run are separate steps. Skipping the middle one runs the OLD build, and everything looks right. Check that text only the new code has is in the file that runs.
- An installer or build can exit 0 having done nothing. Check the file it should have made: its time AND its size.
- After a hard crash of the PC, files written just before can be the right length and full of zeros.
- Windows asks for firewall permission once per program path. A renamed copy asks again, and waits forever if nobody is there.

**Driving a game's window**
- A window without focus still highlights buttons under the mouse but ignores clicks. Prove input arrives with a click whose effect is unmistakable before deciding a button is dead.
- With a second monitor, screen coordinates can start below zero.

**macOS and Linux**
- File names are case-sensitive on Linux, and the game's own references may not match its files' case.
- `sudo` forgets the project's Python: use `sudo .venv/bin/python ...`.
- macOS ships BSD versions of `sed`, `grep` and `date`, whose options differ. Prefer Python.
- macOS gives an empty or desktop-only picture, not an error, when the terminal lacks the Screen Recording permission.
- Under Wine or Proton a process shows Wine's name; the game's is in its command line. Its Windows folders are in its prefix: `docs/platforms.md`.
