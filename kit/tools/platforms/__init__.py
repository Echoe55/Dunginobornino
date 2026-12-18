"""Everything that differs between Windows, macOS and Linux. No other file may ask which system it is on.

    from platforms import current
    current.flush_dns()

`current` is one of windows.py, macos.py or linux.py. They all have the same names, and kit/tests/test_platforms.py checks that:

    SETUP_COMMAND               what a person runs to set up
    ELEVATED                    how a person runs something as administrator, in words
    HOSTS_FILE                  path of the hosts file
    DETACHED                    options for subprocess.Popen, for a program that outlives this one
    LOW_PORT_HELP               what to do when a port below 1024 is refused
    is_admin()                  -> bool
    flush_dns()
    trust(certificate, project) make this PC accept a certificate authority (a .pem file)
    untrust(sha1, project)      undo that, by the certificate's SHA-1
    steam_roots()               -> [folder]
    other_games()               -> [(name, folder)] from launchers other than Steam
    game_folders()              -> [folder] where games without a launcher are usually put
    open_memory(pid)            -> Memory, see base.py
    capture(pid, frames, every_ms, folder) -> [(milliseconds, image path)]
"""
import importlib
import platform
import sys

NAME = {'win32': 'windows', 'darwin': 'macos'}.get(sys.platform, 'linux')
ARCH = 'arm64' if platform.machine().lower() in ('arm64', 'aarch64') else 'x64'

# a terminal that cannot show a character (a game's name, say) gets an escape instead of a crash
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, 'reconfigure'):
        stream.reconfigure(errors='backslashreplace')

current = importlib.import_module(f'platforms.{NAME}')
