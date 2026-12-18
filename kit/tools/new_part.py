"""Add a part to the project: a folder in src/ for one thing that has to be built.

    python kit/tools/new_part.py <name> web         web services: login, friends, matchmaking. Records every request
    python kit/tools/new_part.py <name> raw         a server for a game's own TCP or UDP protocol. Records every message
    python kit/tools/new_part.py <name> match       what runs the game itself. Says what it should be built with
    python kit/tools/new_part.py <name> launcher    building blocks for what players run
    python kit/tools/new_part.py <name> empty       just the folder, for anything else

Which parts a game needs depends on the game: see stage 2 of docs/roadmap.md. "raw" stops when the game's engine does its own
networking, as that is nearly always a hand-written match server. The owner can overrule that, and the reason is recorded as a decision:

    python kit/tools/new_part.py <name> raw --anyway "why this is right for this game"
"""
import argparse
import json
import os
import re
import shutil
import sys

import decision
import project

STARTERS = os.path.join(project.ROOT, 'kit', 'starters')
SRC = os.path.join(project.ROOT, 'src')
STARTER_KINDS = ('web', 'raw', 'launcher')
KINDS = (*STARTER_KINDS, 'match', 'empty')

EMPTY_README = '# {name}\n\nWhat this part is for, and how to build and start it.\n'
MATCH_README = """# {name}

Runs the game itself.

- **Made with:** {engine}, {version}
- **Build this with:** {build_with}

Before writing anything:

- [ ] Read `docs/parts/match-server.md` and `docs/engines/{doc}`
- [ ] Checked whether a server already exists, or the client can host
- [ ] Found out who decides what happens: a server, one player, or every player's computer
- [ ] Measured how often the original updates
- [ ] The owner agreed, and it is recorded: `python kit/tools/decision.py new "How matches are run"`
- [ ] The real client connects, and stays connected, in an empty world

Then: how to build it, start it and stop it, as steps in `kit/config/boot.json`.
"""


def add(name, starter):
    if not re.fullmatch(r'[a-z][a-z0-9_-]*', name):
        sys.exit(f'a name is lower case letters, digits, - and _: {name}')
    to = os.path.join(SRC, name)
    if os.path.exists(to):
        sys.exit(f'src/{name} already exists')
    if starter in STARTER_KINDS:
        shutil.copytree(os.path.join(STARTERS, starter), to, ignore=shutil.ignore_patterns('__pycache__'))
    else:
        os.makedirs(to)
        with open(os.path.join(to, 'README.md'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(MATCH_README.format(name=name, **engine()) if starter == 'match' else EMPTY_README.format(name=name))
    runs = os.path.isfile(os.path.join(to, '__main__.py'))
    print(f'src/{name}' + (f'   start it with: python src/{name}' if runs else ''))


def engine():
    """What this game is made with, and how a match server for it is built."""
    chosen = project.load().get('engine') or {}
    with open(os.path.join(project.ROOT, 'kit', 'setup', 'engines.json'), encoding='utf-8') as f:
        rules = {e['id']: e for e in json.load(f)['engines']}
    rule = rules.get(chosen.get('engine'), rules['native'])
    version = chosen.get('version') or 'version not known yet'
    return {'engine': rule['name'], 'version': version, 'doc': rule['doc'], **rule['match_server']}


def check_fits(starter, anyway):
    e = engine()
    if starter == 'raw' and e['own_network'] and not anyway:
        sys.exit(f"This game is made with {e['engine']}, which does its own networking. Its match server should be built with: {e['build_with']}.\n"
                 'Writing one by hand means rewriting the engine. Read docs/parts/match-server.md, and use "match" instead of "raw".\n'
                 'If the owner wants it anyway, or it is for something other than the match, add: --anyway "the reason"')


def record_override(name, reason):
    e = engine()
    decision.new(f'{name} is built by hand', None, f"src/{name} is a hand-written network server, although the game is made with {e['engine']}, for which the "
                 f"usual choice is: {e['build_with']}.", f'The owner decided: {reason}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('name')
    ap.add_argument('kind', choices=KINDS)
    ap.add_argument('--anyway', metavar='REASON', help='the owner\'s reason for going against the advice')
    args = ap.parse_args()
    check_fits(args.kind, args.anyway)
    add(args.name, args.kind)
    if args.anyway:
        record_override(args.name, args.anyway)


if __name__ == '__main__':
    main()
