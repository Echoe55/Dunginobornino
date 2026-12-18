"""Copy a running program's main module from memory to a file, where file offset == address - base.

    python kit/tools/dump_module.py <process name or id> <out.bin>
    python kit/tools/dump_module.py --diff before.bin after.bin      which pages became readable in between

The first thing to try before decompiling anything (docs/evidence.md): its strings, tables and data structures are in it as the game really
holds them. For a game whose code is packed or encrypted on disk: in memory it has to be readable to run. It only reads; it changes nothing in the
game. Use it on your own offline copy. Do not run it against a game with anti-cheat that is connected to a live service.
Works on Windows, and on Linux (usually with sudo), including Windows games under Proton or Wine. macOS does not allow it.

Some games decrypt one 4 KB page at a time, as it first runs. Then a page of zeros means "has not run yet", NOT "does not exist", and
diffing a dump from before an action with one from after it shows which code the action ran.

Writes <out.bin>.json with the base address; kit/tools/decompile.py reads it.
"""
import json
import os
import sys

import processes
from platforms import current

PAGE = 0x1000
MAX_MODULE = 4 << 30


def dump(name, out):
    memory = current.open_memory(processes.find(name))
    if not 0 < memory.size <= MAX_MODULE:
        sys.exit(f'that module has an impossible size: {memory.size:#x}')
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    failed = 0
    with open(out, 'wb') as f:
        for at in range(0, memory.size, PAGE):
            block = memory.read(memory.base + at, PAGE)
            failed += block is None
            f.write(block or bytes(PAGE))
    memory.close()
    readable, total = pages(out)
    with open(out + '.json', 'w', encoding='utf-8') as f:
        json.dump({'module': memory.module, 'base': hex(memory.base), 'size': memory.size}, f)
    print(f'{memory.module}  base {memory.base:#x}  size {memory.size:#x}\n'
          f'{len(readable)} of {total} pages hold data, {failed} could not be read, the rest are zero')
    if not readable:
        sys.exit('NOTHING was read: this dump is useless')


def pages(path):
    """(indexes of pages that are not all zero, page count)"""
    out, n = set(), 0
    with open(path, 'rb') as f:
        while block := f.read(PAGE):
            if any(block):
                out.add(n)
            n += 1
    return out, n


def runs(indexes):
    out = []
    for i in sorted(indexes):
        if out and i == out[-1][1]:
            out[-1][1] = i + 1
        else:
            out.append([i, i + 1])
    return out


def diff(before, after):
    (a, na), (b, nb) = pages(before), pages(after)
    if na != nb:
        sys.exit(f'these dumps are of different modules: {na} and {nb} pages')
    for label, changed in (('became readable', b - a), ('went away', a - b)):     # both ways: the later dump can also be the poorer one
        print(f'{len(changed)} pages {label}')
        for start, end in runs(changed):
            print(f'  {start * PAGE:#010x} - {end * PAGE:#010x}')


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == '--diff':
        diff(*sys.argv[2:])
    elif len(sys.argv) == 3:
        dump(*sys.argv[1:])
    else:
        sys.exit(__doc__)
