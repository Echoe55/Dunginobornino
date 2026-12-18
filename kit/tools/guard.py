"""Claude Code runs this before every edit and every shell command. It protects the game, its backups, and the rest of the computer.

  - Editing a file that belongs to the game is refused. kit/tools/game_files.py is the way, and that asks the owner, except in unattended
    mode (see may_change_game_files). A change to a game file is the last resort, so that way wants --tried: what else was ruled out.
  - Editing a file outside this project, or the quality gates, asks the owner. So does skipping the checks on a commit.
  - A subagent may write its report and nothing else, and may not commit, push, or start or stop anything.
  - A shell command that deletes inside the game's folder is refused; one that writes there asks the owner. Only where a command PUTS things
    counts (see command_effects.py): reading the game, searching it and copying out of it are never interrupted.

For edits this is exact. For shell commands it reads the text of the command, so it catches mistakes and not disguises: a script that
builds a path as it runs is not seen. The rules in CLAUDE.md apply whether or not this catches something.
"""
import json
import os
import posixpath
import re
import sys
import tempfile

import code_quality
import command_effects
import game_files
import preferences
import project

# Code inside a command or a here-document that deletes or writes files by itself. Only a path in the same command makes these count.
SCRIPT_DELETES = re.compile(r'\bshutil\.rmtree\(|\bos\.(remove|unlink|rmdir|removedirs)\(|\.unlink\(|\brmtree\(')
SCRIPT_WRITES = re.compile(r'\bwrite_(text|bytes)\(|\bopen\([^)]*["\'][rbt]*[wax+][rwxabt+]*["\']|\bshutil\.(copy\w*|move)\(|\bos\.(rename|replace)\(')
BACKUPS_NAME = re.compile(r'(^|/)backups(/|$)')
BACKUPS_IN_CALL = re.compile(r'\w\([^)]*["\'][^"\'\s)]*backups')      # a path to the backups inside a call, not the word in prose
UNRESOLVED = re.compile(r'[$`%]')
PUT = re.compile(r'game_files\.py\W+put\b')
LAST_RESORT = re.compile(r'--tried(\s+|=)["\']?[^\s"\'-]')
GAME_FILE_CHANGE = (re.compile(r'game_files\.py\W+(put|revert)\b'),
                    'This changes a file that belongs to the game, which is a last resort. Did you ask for that? The original is kept in local/backups/. '
                    '(Unattended mode allows it only once everything else in docs/evidence.md is ruled out, and put says so with --tried.)')
ASKS_OWNER = [(re.compile(r'redirect\.py\W+(apply|undo)\b'), 'This changes the hosts file and trusted certificates of this computer.'),
              (re.compile(r'new_part\.py\b.*--anyway\b'), 'This goes against the advice on what to build the match server with (docs/parts/match-server.md). Is that what you want?'),
              (re.compile(r'\bgit\s+add\s+([^|;&]*\s)?(-A|--all|-u|--update|\.|\*)(\s|$)|\bgit\s+commit\s+([^|;&]*\s)?(-[b-z]*a[a-z]*|--all)\b'),
               'This takes in every change in the folder, including anything another agent has not finished. Name the files instead.'),
              (re.compile(r'\bgit\s+(stash(?!\s+(list|show))|clean|reset\s+--hard|checkout\s+(--\s|\.)|restore\s+(?!--staged))'),
               'This can throw away changes, including another agent\'s.'),
              (re.compile(r'preferences\.py\W+set\b'), 'This changes how you have said you like to work.'),
              (re.compile(r'regression\.py\b.*--replace\b'), 'This changes what a regression test expects. Was the change in behaviour meant?'),
              (re.compile(r'\bgit\b[^|;&]*\bcommit\b[^|;&]*(--no-verify|\s-\w*n\w*\b)|core\.hooksPath', re.I), 'This would skip the tests and quality gates.')]
GAME_FOLDER_STANDINS = re.compile(r'project\.py\W+root\b|\bGAME_ROOT\b|project\.game_root\(')

REFUSE_GAME = ('This belongs to the game, and its files are only ever changed through the one tool that keeps the original. Edit a copy and '
               'use: python kit/tools/game_files.py put <edited copy> <game file> --reason "..." --tried "what else was ruled out"  (a last resort: it asks '
               'the owner, unless unattended mode is on, the game has no anti-cheat, and --tried is given)')
WRITES_INTO = "This command writes into the game's folder or local/backups/. Reading, searching and copying out are fine; changing it is not."
SUBAGENT_CHANGES = re.compile(r'\bgit\s+(add|commit|push|pull|merge|rebase|reset|checkout|switch|restore|stash|clean|tag|cherry-pick|revert)\b'
                              r'|boot\.py\W+(up|down)\b|game_files\.py\W+(put|revert)\b|redirect\.py\W+(apply|undo)\b|new_part\.py\b', re.I)
REFUSE_SUBAGENT = 'Subagents only read. Put this in your report, and the main agent will do it (.claude/rules/agents.md).'
PUSH = re.compile(r'\bgit\s+push\b([^|;&]*)')
RISKY_PUSH = re.compile(r'\s(-\w*[fd]\w*|--force\S*|--delete|--mirror|--prune|--no-verify|[+:]\S+|\S+://\S+|\S+@\S+:\S+)(\s|$)')
REFUSE_BACKUP = 'local/backups/ holds the only originals of changed game files. Only kit/tools/game_files.py touches it.'
REFUSE = {'game': REFUSE_GAME, 'backups': REFUSE_BACKUP}


def plain(text):
    """Text with every way of writing a path made the same: c:/some/path"""
    text = re.sub(r'[\\/]+', '/', text.lower())
    return re.sub(r'(?<![\w.:/])/(?:mnt/)?([a-z])/', r'\1:/', text)


def edit(path):
    """('deny' | 'ask', reason), or None to let it through."""
    if any(game_files.inside(path, f) for f in game_files.protected_folders()):
        return 'deny', REFUSE_GAME
    if game_files.inside(path, game_files.STORE):
        return 'deny', REFUSE_BACKUP
    if os.path.basename(path) == os.path.basename(preferences.FILE):
        return 'ask', 'This changes how you have said you like to work.'
    if os.path.basename(path) == os.path.basename(code_quality.GATES):
        return 'ask', 'This changes the quality gates. They only go up, and --raise-gates does that.'
    fine = (project.ROOT, tempfile.gettempdir(), os.path.join(os.path.expanduser('~'), '.claude'))
    if not any(game_files.inside(path, f) for f in fine):
        return 'ask', f'This file is outside the project: {path}'
    return None


def push(options):
    """Why a push should be asked about, or None."""
    if RISKY_PUSH.search(options + ' '):
        return 'This push could overwrite or delete what is already there, or send it somewhere else.'
    if not project.load().get('engine'):
        return 'The project is not set up yet, so nothing is pushed automatically.'
    return None if preferences.is_on('commit_and_push') else 'You have chosen to be asked before anything is pushed.'


def may_change_game_files(command):
    """Unattended mode lets the project's own tool change a game file without asking, because the tool keeps a checked copy of the original and
    can put it back. Not for a game with anti-cheat, where a ban cannot be undone; not when nothing says there is none (the check did not run);
    and a put only with --tried, because changing the game is the last resort, after every other source (docs/evidence.md)."""
    if not preferences.is_on('unattended'):
        return False
    if PUT.search(command) and not LAST_RESORT.search(command):
        return False
    report = project.read_json(os.path.join(project.ROOT, 'notes', 'research', 'engine_detection.json'))
    return 'anti_cheat' in report and not report['anti_cheat']


def names_protected(command, cwd):
    """Does the command name the game's folder anywhere, or run from inside the game? The words "local" and "backups" in its text do not count:
    an edit of a document that talks about them is not a write to them."""
    text = plain(command)
    in_game = any(plain(f) in text or cwd and game_files.inside(cwd, f) for f in game_files.protected_folders())
    return in_game or bool(GAME_FOLDER_STANDINS.search(command))


def code_aims_at_protected(command, named):
    """Code in the command (python -c, a here-document) that is given the game's folder or a path to the backups, so that what it writes or deletes counts."""
    return named or bool(BACKUPS_IN_CALL.search(command)) and 'game_files' not in command


def under(path, folder):
    return path == folder or path.startswith(folder.rstrip('/') + '/')


def place_of(path, cwd, named, deleting):
    """'game', 'backups' or None: what a path, as a command wrote it, points into. A path made up as the command runs ($x, $(...)) cannot be
    read, so it counts when the command names the game somewhere. A command that deletes also counts when it deletes a folder that holds them."""
    if GAME_FOLDER_STANDINS.search(path) or UNRESOLVED.search(path) and named:
        return 'game'
    where = plain(os.path.expanduser(path)).rstrip('*').rstrip('/') or '.'
    if not re.match(r'([a-z]:)?/', where):
        where = plain(cwd) + '/' + where
    where = posixpath.normpath(where)
    for folder, kind in [(plain(f), 'game') for f in game_files.protected_folders()] + [(plain(game_files.STORE), 'backups')]:
        if under(where, folder) or deleting and under(folder, where):
            return kind
    if BACKUPS_NAME.search(where) or where == plain(os.path.join(project.ROOT, 'local')):
        return 'backups'
    return None


def shell(command, cwd):
    asks = ASKS_OWNER if may_change_game_files(command) else [GAME_FILE_CHANGE, *ASKS_OWNER]
    for pattern, reason in asks:
        if pattern.search(command):
            return 'ask', reason
    pushes = [p for p in (push(m.group(1)) for m in PUSH.finditer(command)) if p]
    if pushes:
        return 'ask', pushes[0]
    named = names_protected(command, cwd)
    deletes, writes, _ = command_effects.analyse(command, cwd)
    for path, here in deletes:
        place = place_of(path, here, named, deleting=True)
        if place:
            return 'deny', REFUSE[place]
    aimed = code_aims_at_protected(command, named)
    if aimed and SCRIPT_DELETES.search(command):
        return 'deny', REFUSE_GAME
    if any(place_of(path, here, named, deleting=False) for path, here in writes) or aimed and SCRIPT_WRITES.search(command):
        return 'ask', WRITES_INTO
    return None


def subagent_may_not(path, command):
    if path:
        return not any(game_files.inside(path, f) for f in (os.path.join(project.ROOT, 'notes', 'research'), tempfile.gettempdir()))
    return bool(SUBAGENT_CHANGES.search(command))


def decide(event):
    given = event.get('tool_input', {})
    cwd = event.get('cwd') or project.ROOT
    path = given.get('file_path') or given.get('notebook_path')
    path = path and os.path.join(cwd, path)
    if event.get('agent_id') and subagent_may_not(path, given.get('command', '')):
        return 'deny', REFUSE_SUBAGENT
    if path:
        return edit(path)
    return shell(given.get('command', ''), cwd)


def main():
    try:
        answer = decide(json.load(sys.stdin))
    except Exception as e:          # never let it through just because the guard is broken
        answer = 'ask', f'kit/tools/guard.py failed, so nothing was checked: {e!r}'
    if answer:
        print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': answer[0], 'permissionDecisionReason': answer[1]}}))


if __name__ == '__main__':
    main()
