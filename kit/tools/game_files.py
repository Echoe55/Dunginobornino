"""The ONLY way to change a file that belongs to the game, and a LAST RESORT: use it only when the owner has explicitly asked for that change, or
in unattended mode for a game with no anti-cheat found, and then only once every other source has been used (.claude/rules/safety.md,
docs/evidence.md, kit/tools/guard.py).

    python kit/tools/game_files.py status                                   what has been changed, why, and what else was tried first
    python kit/tools/game_files.py copy <game file> <to>                    take a copy out, to edit
    python kit/tools/game_files.py put <edited file> <game file> --reason "what the work needs" --tried "what else was ruled out, and where"
    python kit/tools/game_files.py revert <game file> | --all               put the original back

--tried names the sources of docs/evidence.md that were used and what they gave (or "the owner asked for exactly this change"). A blank one is refused.

<game file> is relative to the game folder, or a full path inside it. The game's settings folders count too: list them in local/settings.json as
"client_dirs".

Before the first change the original is copied to local/backups/, which is never committed, and the copy is checked before the game is touched.
That original is kept for good, through any number of later changes. If something else (an update, the game itself) has changed the file
since, put and revert stop instead of overwriting it.
"""
import argparse
import datetime
import hashlib
import os
import shutil
import sys

import project

STORE = os.path.join(project.ROOT, 'local', 'backups')
MANIFEST = os.path.join(STORE, 'manifest.json')


def protected_folders():
    """Every folder that belongs to the game, as far as this computer knows."""
    local = project.load_local()
    found = [os.environ.get('GAME_ROOT'), local.get('game_root'), *local.get('client_dirs', [])]
    return [os.path.realpath(p) for p in found if p]


def inside(path, folder):
    path, folder = os.path.normcase(os.path.realpath(path)), os.path.normcase(os.path.realpath(folder))
    return path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def game_file(name):
    """The full path of a file in the game. Links are followed first, so one cannot lead out of it."""
    path = os.path.realpath(os.path.join(project.game_root(), name))
    if not any(inside(path, f) for f in protected_folders()):
        sys.exit(f'not inside the game: {path}')
    return path


def checksum(path):
    """None when there is no such file."""
    if not os.path.isfile(path):
        return None
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest() if hasattr(hashlib, 'file_digest') else hashlib.sha256(f.read()).hexdigest()


def load():
    return project.read_json(MANIFEST)


def save(manifest):
    os.makedirs(STORE, exist_ok=True)
    project.write_json(MANIFEST, manifest)


def keep(path):
    """Copy a file into local/backups/, under its checksum, and prove the copy is good. Returns the checksum."""
    wanted = checksum(path)
    if wanted is None:
        return None
    os.makedirs(STORE, exist_ok=True)
    copy = os.path.join(STORE, wanted)
    if checksum(copy) != wanted:
        shutil.copyfile(path, copy)
    if checksum(copy) != wanted:
        sys.exit(f'the backup of {path} is not a true copy, so nothing was changed')
    return wanted


def write(source, path):
    """Replace a file in one step, so that a crash leaves either the old one or the new one."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    part = path + '.custom-server-part'
    shutil.copyfile(source, part)
    os.replace(part, path)
    if checksum(path) != checksum(source):
        sys.exit(f'{path} was not written correctly')


def foreign(path, entry):
    """Has anything but this tool changed the file?"""
    return checksum(path) not in (entry['original'], entry['ours'])


def put(new, name, reason, tried):
    path, manifest = game_file(name), load()
    if not os.path.isfile(new):
        sys.exit(f'no such file: {new}')
    if not tried.strip():
        sys.exit('changing a game file is the last resort: say with --tried what else was ruled out first (docs/evidence.md), or that the owner asked for exactly this')
    entry = manifest.get(path) or {'original': keep(path), 'ours': None}
    if path in manifest and foreign(path, entry):
        sys.exit(f'{path} was changed by something else, probably a game update. Ask the owner; see "status".')
    entry.update(ours=checksum(new), reason=reason, tried=tried, time=datetime.datetime.now().isoformat(timespec='seconds'))
    manifest[path] = entry
    save(manifest)                  # before the game is touched, so there is always a record
    write(new, path)
    print(f'changed {path}\nto undo: python kit/tools/game_files.py revert "{name}"')


def revert(path, manifest):
    entry = manifest[path]
    if foreign(path, entry):
        sys.exit(f'{path} was changed by something else since, probably a game update, so it was left alone. The original is local/backups/{entry["original"]}')
    if entry['original'] is None:
        if os.path.exists(path):
            os.remove(path)         # it did not exist before us, and it is still exactly what we wrote
    else:
        write(os.path.join(STORE, entry['original']), path)
    del manifest[path]
    save(manifest)
    print(f'put back {path}')


def changed():
    """[(path, entry, state)] of every game file this project has changed."""
    out = []
    for path, entry in load().items():
        now = checksum(path)
        state = 'changed by us' if now == entry['ours'] else 'original' if now == entry['original'] else 'CHANGED BY SOMETHING ELSE'
        out.append((path, entry, state))
    return out


def status():
    rows = changed()
    for path, entry, state in rows:
        print(f"{state}: {path}\n  {entry['time']}  {entry['reason']}\n  last resort, after: {entry.get('tried', 'not recorded')}")
    if not rows:
        print('no game file has been changed')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='command', required=True)
    sub.add_parser('status')
    p = sub.add_parser('copy')
    p.add_argument('name')
    p.add_argument('to')
    p = sub.add_parser('put')
    p.add_argument('new')
    p.add_argument('name')
    p.add_argument('--reason', required=True)
    p.add_argument('--tried', required=True)
    p = sub.add_parser('revert')
    p.add_argument('name', nargs='?')
    p.add_argument('--all', action='store_true')
    args = ap.parse_args()
    if args.command == 'status':
        status()
    elif args.command == 'copy':
        shutil.copyfile(game_file(args.name), args.to)
    elif args.command == 'put':
        put(args.new, args.name, args.reason, args.tried)
    else:
        manifest = load()
        paths = list(manifest) if args.all else [game_file(args.name)] if args.name else sys.exit('name a file, or --all')
        for path in paths:
            if path not in manifest:
                sys.exit(f'this project has not changed {path}')
            revert(path, manifest)


if __name__ == '__main__':
    main()
