"""The project's settings, and the ONE place that knows where the game is.

    python kit/tools/project.py root      print the game folder
    python kit/tools/project.py check     has the game changed since setup? (exit 1 if it has)

kit/config/project.json is committed. local/settings.json holds this PC's paths and is not. Scripts in any language ask this file for the
game folder, so two tools can never read two different copies. The GAME_ROOT environment variable wins over local/settings.json.
"""
import hashlib
import json
import os
import re
import sys

from platforms import current

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROJECT = os.path.join(ROOT, 'kit/config/project.json')
LOCAL = os.path.join(ROOT, 'local/settings.json')


def read_json(path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, indent=2)
        f.write('\n')


def identity():
    """A short name for this project, so that two of them on one computer never mix up what they have changed on it."""
    return re.sub(r'[^a-z0-9]+', '-', os.path.basename(ROOT).lower()).strip('-')


def load():
    return read_json(PROJECT)


def save(data):
    write_json(PROJECT, data)


def load_local():
    return read_json(LOCAL)


def save_local(data):
    write_json(LOCAL, data)


def game_root():
    """The game folder. Stops with a plain message when it is not known or not there."""
    path = os.environ.get('GAME_ROOT') or load_local().get('game_root')
    if not path:
        sys.exit(f'the game folder is not set: run {current.SETUP_COMMAND}')
    if not os.path.isdir(path):
        sys.exit(f'the game folder is not there any more: {path} (run {current.SETUP_COMMAND} again)')
    return path


def game_exe():
    exe = load().get('exe')
    if not exe:
        sys.exit(f'the game executable is not known: run {current.SETUP_COMMAND}')
    return os.path.join(game_root(), exe)


def fingerprint(folder, exe):
    """Identifies the exact game build, so an update is noticed instead of being measured by accident."""
    if not exe:
        return None
    sha = hashlib.sha256()
    with open(os.path.join(folder, exe), 'rb') as f:
        while chunk := f.read(1 << 20):
            sha.update(chunk)
    return {'exe_sha256': sha.hexdigest(), 'exe_size': os.path.getsize(os.path.join(folder, exe))}


def check():
    data = load()
    if not data.get('build'):
        sys.exit(f'no build was recorded: run {current.SETUP_COMMAND}')
    if fingerprint(game_root(), data['exe']) != data['build']:
        sys.exit(f'THE GAME HAS CHANGED since setup. Every address and layout measured before may be wrong. Run {current.SETUP_COMMAND} to accept the new build.')
    print('same build as at setup')


if __name__ == '__main__':
    command = sys.argv[1] if len(sys.argv) == 2 else ''
    if command == 'root':
        print(game_root())
    elif command == 'check':
        check()
    else:
        sys.exit(__doc__)
