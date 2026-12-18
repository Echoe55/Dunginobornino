"""Let Claude Code READ the game's folders without asking, and nothing more.

    python kit/tools/read_access.py               list the game's folders in .claude/settings.local.json (setup does this; safe to run again)
    python kit/tools/read_access.py add <folder>  also protect, and allow reading, a folder such as the one with the client's log or settings

Claude Code asks before it reads outside the project folder, and the game and its log live outside it, so every search of them would stop a
long job for an answer that nobody is there to give. This adds the game's folders to "additionalDirectories" in .claude/settings.local.json,
which holds this computer's paths and is never committed. It is for reading: guard.py still refuses an edit there, and game_files.py is still
the only way to change a file. The folders are the ones game_files.py protects: game_root and client_dirs in local/settings.json.
"""
import json
import os
import sys

import project

KEY = 'additionalDirectories'


def settings_file():
    return os.path.join(project.ROOT, '.claude', 'settings.local.json')


def read_settings():
    try:
        return project.read_json(settings_file())
    except json.JSONDecodeError as e:
        sys.exit(f'{settings_file()} is not valid JSON ({e}), so it was left alone. Fix it, then run this again.')


def folders():
    """The game's own folders on this computer that are there: the game, and the client's settings and logs."""
    local = project.load_local()
    found = [os.environ.get('GAME_ROOT'), local.get('game_root'), *local.get('client_dirs', [])]
    return [os.path.abspath(p) for p in found if p and os.path.isdir(p)]


def same(path):
    return os.path.normcase(os.path.abspath(path))


def missing():
    """The game's folders that Claude Code has not been told it may read."""
    have = {same(p) for p in read_settings().get('permissions', {}).get(KEY, [])}
    return [f for f in folders() if same(f) not in have]


def grant():
    """Add what is missing, keeping every other setting in the file. Returns what was added."""
    added = missing()
    if added:
        settings = read_settings()
        permissions = settings.setdefault('permissions', {})
        permissions[KEY] = [*permissions.get(KEY, []), *added]
        project.write_json(settings_file(), settings)
    return added


def add(folder):
    """Record another folder of the game's (its log, its settings) as the game's, then allow reading it."""
    path = os.path.abspath(folder)
    if not os.path.isdir(path):
        sys.exit(f'not a folder: {path}')
    local = project.load_local()
    if same(path) not in {same(p) for p in local.get('client_dirs', [])}:
        project.save_local({**local, 'client_dirs': [*local.get('client_dirs', []), path]})
    return grant()


def main():
    if len(sys.argv) == 3 and sys.argv[1] == 'add':
        added = add(sys.argv[2])
    elif len(sys.argv) == 1:
        added = grant()
    else:
        sys.exit(__doc__)
    print('Claude Code may now read: ' + ', '.join(added) if added else 'nothing to add: every folder of the game is already readable')


if __name__ == '__main__':
    main()
