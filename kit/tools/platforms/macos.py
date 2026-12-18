"""macOS. See __init__.py for what each name is for."""
import os
import sys

from platforms import base

SETUP_COMMAND = 'sh kit/setup.sh'
ELEVATED = 'with sudo in front'
DETACHED = {'start_new_session': True}
HOSTS_FILE = '/etc/hosts'
LOW_PORT_HELP = 'macOS keeps ports below 1024 for root: start the server with sudo in front'

KEYCHAIN = '/Library/Keychains/System.keychain'

is_admin = base.is_root


def flush_dns():
    base.run('dscacheutil', '-flushcache')
    base.run('killall', '-HUP', 'mDNSResponder')


def trust(certificate, _project):
    base.run('security', 'add-trusted-cert', '-d', '-r', 'trustRoot', '-k', KEYCHAIN, certificate)


def untrust(sha1, _project):
    base.run('security', 'delete-certificate', '-Z', sha1, '-t', KEYCHAIN)


def steam_roots():
    return [base.home('Library/Application Support/Steam')]


def other_games():
    return base.epic_games(base.home('Library/Application Support/Epic/EpicGamesLauncher/Data/Manifests'))


def game_folders():
    return ['/Applications', base.home('Applications'), base.home('Games')]


def window_of(pid):
    """The id of a program's largest ordinary window."""
    import Quartz
    listed = Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionAll, Quartz.kCGNullWindowID)
    mine = [w for w in listed if w['kCGWindowOwnerPID'] == pid and w['kCGWindowLayer'] == 0]
    if not mine:
        sys.exit('that program has no window yet')
    return max(mine, key=lambda w: w['kCGWindowBounds']['Width'] * w['kCGWindowBounds']['Height'])['kCGWindowNumber']


def capture(pid, frames, every_ms, folder):
    """The whole window, title bar included. The terminal needs the Screen Recording permission, or the picture shows only the desktop."""
    window = window_of(pid)

    def shoot(i):
        path = os.path.join(folder, f'{i}.png')
        base.run('screencapture', '-x', '-o', '-l', str(window), path)
        return path
    return base.burst(shoot, frames, every_ms)


def open_memory(_pid):
    sys.exit('macOS does not let one program read another\'s memory unless system protection is switched off, so this tool does not support it.\n'
             'If the game also has a Windows version, dump that one on Windows, or on Linux through Wine.')
