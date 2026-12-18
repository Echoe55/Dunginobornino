"""Shared by the per-system files."""
import glob
import json
import os
import shutil
import subprocess
import sys
import time


class Memory:
    """A running program's main module. module = its file name, base and size = where it is in memory."""

    def __init__(self, module, base, size, read, close=lambda: None):
        self.module, self.base, self.size, self.read, self.close = module, base, size, read, close     # read(address, size) -> bytes or None


def run(*cmd):
    """Run a system command and stop with its own words if it fails."""
    r = subprocess.run(cmd, capture_output=True, text=True, errors='replace')
    if r.returncode:
        sys.exit(f"{' '.join(cmd)} failed: {(r.stderr or r.stdout).strip()}")
    return r.stdout


def need(program, how):
    if not shutil.which(program):
        sys.exit(f'{program} is needed for this: {how}')


def is_root():
    return os.geteuid() == 0


def home(*parts):
    return os.path.join(os.path.expanduser('~'), *parts)


def epic_games(folder):
    out = []
    for item in glob.glob(os.path.join(folder, '*.item')):
        try:
            with open(item, encoding='utf-8', errors='replace') as f:
                data = json.load(f)
            out.append((data['DisplayName'], data['InstallLocation']))
        except (OSError, ValueError, KeyError):
            continue            # a manifest that cannot be read is simply not offered
    return out


def burst(shoot, frames, every_ms):
    """Call shoot(index) -> path on a schedule; returns [(milliseconds, path)] with the times it really happened."""
    start, out = time.monotonic(), []
    for i in range(frames):
        wait = i * every_ms / 1000 - (time.monotonic() - start)
        if wait > 0:
            time.sleep(wait)
        at = round((time.monotonic() - start) * 1000)
        out.append((at, shoot(i)))
    return out
