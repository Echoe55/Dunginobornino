"""What has no test? Lists every feature and piece of content in src/ that no test in its part mentions by name.

    python kit/tools/untested.py

It finds what nobody has tested at all. It cannot tell whether a test is any good. This is a report and not a gate: it blocks nothing.
"""
import os
import re

import code_quality
import project

SRC = os.path.join(project.ROOT, 'src')
HOLDERS = ('features', 'content')
MOST_BYTES = 1_000_000


def units(part):
    """[(kind, name)] of everything in a part that should have a test."""
    out = []
    for holder in HOLDERS:
        folder = os.path.join(SRC, part, holder)
        names = os.listdir(folder) if os.path.isdir(folder) else []
        out += [(holder, n.rsplit('.', 1)[0]) for n in sorted(names) if not n.startswith(('_', '.'))]
    return list(dict.fromkeys(out))


def test_words(part):
    """Every word in a part's tests, file names included."""
    found = set()
    top = os.path.join(SRC, part, 'tests')
    for folder, dirs, names in os.walk(top):
        dirs[:] = [d for d in dirs if d != '__pycache__']
        for n in names:
            path = os.path.join(folder, n)
            found.update(re.findall(r'[\w-]+', os.path.relpath(path, top)))
            if os.path.getsize(path) <= MOST_BYTES:
                with open(path, encoding='utf-8', errors='ignore') as f:
                    found.update(re.findall(r'[\w-]+', f.read()))
    return found


def report():
    """(how many there are, ['src/part: features/name', ...] without a test)"""
    total, without = 0, []
    for part in sorted(os.listdir(SRC)) if os.path.isdir(SRC) else []:
        mine = units(part)
        total += len(mine)
        wanted = {code_quality.words(name): name for _, name in mine}
        tested = {u for word in test_words(part) for u in code_quality.named_units(word, wanted)} if mine else set()
        without += [f'src/{part}/{holder}/{name}' for holder, name in mine if name not in tested]
    return total, without


def summary():
    total, without = report()
    return f'Tests: {total - len(without)} of {total} features and pieces of content have one.' if total else ''


if __name__ == '__main__':
    print(summary() or 'There is nothing in src/ to test yet.')
    for name in report()[1]:
        print(f'  no test: {name}')
