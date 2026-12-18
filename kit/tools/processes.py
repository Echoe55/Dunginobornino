"""Find a running program by name or id, the same way on every system."""
import re
import sys

import psutil


def names(process):
    """Every name a program goes by. Under Wine the real one is only in the command line, as a Windows path."""
    command = process.info['cmdline'] or ['']
    return {re.split(r'[/\\]', n)[-1].lower().removesuffix('.exe') for n in (process.info['name'] or '', command[0])}


def find(wanted):
    """The process id."""
    if wanted.isdigit():
        return int(wanted)
    stem = wanted.lower().removesuffix('.exe')
    found = [p for p in psutil.process_iter(['name', 'cmdline']) if stem in names(p)]
    if len(found) != 1:
        listed = ''.join(f"\n  {p.pid}  {' '.join(p.info['cmdline'] or [p.info['name']])[:100]}" for p in found)
        sys.exit(f'expected one program called {wanted}, found {len(found)}{": give the id instead" if found else ""}{listed}')
    return found[0].pid
