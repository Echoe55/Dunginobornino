"""Linux, including Windows games running through Proton or Wine. See __init__.py for what each name is for."""
import json
import os
import re
import shutil
import sys

from platforms import base

SETUP_COMMAND = 'sh kit/setup.sh'
ELEVATED = 'with sudo in front'
DETACHED = {'start_new_session': True}
HOSTS_FILE = '/etc/hosts'
LOW_PORT_HELP = ('Linux keeps ports below 1024 for root. Until the next restart this allows it: sudo sysctl net.ipv4.ip_unprivileged_port_start=443')

# (folder for extra certificates, command that applies a change), by distribution family
TRUST_STORES = [('/usr/local/share/ca-certificates', ['update-ca-certificates', '--fresh']),    # Debian, Ubuntu
                ('/etc/pki/ca-trust/source/anchors', ['update-ca-trust']),                      # Fedora
                ('/etc/ca-certificates/trust-source/anchors', ['update-ca-trust'])]             # Arch, SteamOS
HEROIC = ('.config/heroic/legendaryConfig/legendary/installed.json',
          '.var/app/com.heroicgameslauncher.hgl/config/heroic/legendaryConfig/legendary/installed.json')
PE_DLL, PE_EXECUTABLE = 0x2000, 0x0002

is_admin = base.is_root


def flush_dns():
    if shutil.which('resolvectl'):
        os.system('resolvectl flush-caches >/dev/null 2>&1')       # not every system has a cache to flush


def trust_store():
    for folder, command in TRUST_STORES:
        if os.path.isdir(folder) and shutil.which(command[0]):
            return folder, command
    sys.exit('do not know how to add a certificate on this distribution: add local/certs/ca.pem to its trusted certificates by hand')


def trust(certificate, project):
    folder, command = trust_store()
    shutil.copy(certificate, os.path.join(folder, f'{project}-ca.crt'))
    base.run(*command)


def untrust(_sha1, project):
    folder, command = trust_store()
    path = os.path.join(folder, f'{project}-ca.crt')
    if os.path.exists(path):
        os.remove(path)
        base.run(*command)


def steam_roots():
    return [base.home(p) for p in ('.local/share/Steam', '.steam/steam', '.var/app/com.valvesoftware.Steam/.local/share/Steam',
                                   'snap/steam/common/.local/share/Steam')]


def other_games():
    out = []
    for path in HEROIC:
        try:
            with open(base.home(path), encoding='utf-8') as f:
                out += [(g['title'], g['install_path']) for g in json.load(f).values()]
        except (OSError, ValueError, KeyError):
            continue
    return out


def game_folders():
    return [base.home('Games'), base.home('games'), '/opt', base.home('.wine/drive_c/Program Files'), base.home('.wine/drive_c/Program Files (x86)')]


def capture(pid, frames, every_ms, folder):
    if not os.environ.get('DISPLAY'):
        sys.exit('there is no X display. Games under Wine or Proton use X even on a Wayland desktop; a native Wayland window cannot be captured this way')
    base.need('xdotool', 'install it with your package manager')
    base.need('import', 'install ImageMagick with your package manager')
    windows = base.run('xdotool', 'search', '--onlyvisible', '--pid', str(pid)).split()
    if not windows:
        sys.exit('that program has no visible window')

    def shoot(i):
        path = os.path.join(folder, f'{i}.png')
        base.run('import', '-silent', '-window', windows[-1], path)
        return path
    return base.burst(shoot, frames, every_ms)


# --- memory ---------------------------------------------------------------------------------------------------------

def regions(pid):
    """[(start, end, permissions, path)] of everything mapped in a process."""
    with open(f'/proc/{pid}/maps', encoding='utf-8', errors='replace') as f:
        rows = [re.match(r'([0-9a-f]+)-([0-9a-f]+) (\S+) \S+ \S+ \S+\s*(.*)', line) for line in f]
    return [(int(m[1], 16), int(m[2], 16), m[3], m[4]) for m in rows if m]


def windows_program(maps, read):
    """(base, size) of the .exe inside a Wine process: the largest loaded image that is a program and not a library."""
    best = (0, 0)
    for start, end, permissions, _ in maps:
        head = read(start, 0x1000) if permissions[0] == 'r' and end - start >= 0x1000 else None
        if not head or head[:2] != b'MZ':
            continue
        pe = int.from_bytes(head[0x3c:0x40], 'little')
        if pe + 84 > len(head) or head[pe:pe + 4] != b'PE\0\0':
            continue
        flags, size = int.from_bytes(head[pe + 22:pe + 24], 'little'), int.from_bytes(head[pe + 80:pe + 84], 'little')
        if flags & PE_EXECUTABLE and not flags & PE_DLL:
            best = max(best, (start, size), key=lambda b: b[1])
    return best


def open_memory(pid):
    try:
        program, maps = os.readlink(f'/proc/{pid}/exe'), regions(pid)
        f = open(f'/proc/{pid}/mem', 'rb', buffering=0)
    except PermissionError:
        sys.exit(f'not allowed to read that process: run this again {ELEVATED}')

    def read(address, size):
        try:
            f.seek(address)
            data = f.read(size)
        except (OSError, ValueError, OverflowError):
            return None
        return data if len(data) == size else None

    if 'wine' in os.path.basename(program):
        start, size = windows_program(maps, read)
        name = 'Windows program under Wine'
    else:
        mine = [r for r in maps if r[3] == program]
        start, name = mine[0][0] if mine else 0, os.path.basename(program)
        size = mine[-1][1] - start if mine else 0
    if not size:
        sys.exit('could not find the main program in that process')
    return base.Memory(name, start, size, read, f.close)
