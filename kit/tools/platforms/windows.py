"""Windows. See __init__.py for what each name is for."""
import ctypes
import os
import string
import subprocess
import sys

from platforms import base

SETUP_COMMAND = r'kit\setup.cmd'
ELEVATED = 'in a terminal opened with "Run as administrator"'
DETACHED = {'creationflags': subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP}
HOSTS_FILE = os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32', 'drivers', 'etc', 'hosts')
LOW_PORT_HELP = 'another program is probably using it: netstat -ano shows which'

CAPTURE_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'capture_windows.ps1')
EPIC_MANIFESTS = r'C:\ProgramData\Epic\EpicGamesLauncher\Data\Manifests'
PROCESS_QUERY_INFORMATION, PROCESS_VM_READ = 0x0400, 0x0010
TH32CS_SNAPMODULE, TH32CS_SNAPMODULE32 = 0x8, 0x10


def is_admin():
    return bool(ctypes.windll.shell32.IsUserAnAdmin())


def flush_dns():
    base.run('ipconfig', '/flushdns')


def trust(certificate, _project):
    base.run('certutil', '-f', '-addstore', 'Root', certificate)


def untrust(sha1, _project):
    base.run('certutil', '-delstore', 'Root', sha1)


def steam_roots():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam') as key:
            return [winreg.QueryValueEx(key, 'SteamPath')[0]]
    except OSError:
        return [r'C:\Program Files (x86)\Steam']


def other_games():
    return base.epic_games(EPIC_MANIFESTS)


def game_folders():
    drives = [f'{c}:\\' for c in string.ascii_uppercase[2:] if os.path.isdir(f'{c}:\\')]
    return [d + name for d in drives for name in ('Games', 'GOG Games', 'XboxGames', 'Program Files', 'Program Files (x86)')]


def capture(pid, frames, every_ms, folder):
    out = base.run('powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', CAPTURE_SCRIPT, str(pid), str(frames), str(every_ms), folder)
    shots = [line.split(' ', 1) for line in out.splitlines() if line.strip()]
    return [(int(at), path) for at, path in shots]


def open_memory(pid):
    import ctypes.wintypes as w

    class ModuleEntry(ctypes.Structure):
        _fields_ = [('size', w.DWORD), ('module_id', w.DWORD), ('pid', w.DWORD), ('usage', w.DWORD), ('usage2', w.DWORD), ('base', ctypes.c_void_p),
                    ('length', w.DWORD), ('handle', w.HMODULE), ('name', ctypes.c_wchar * 256), ('path', ctypes.c_wchar * 260)]

    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.CreateToolhelp32Snapshot.restype = k.OpenProcess.restype = w.HANDLE
    k.Module32FirstW.argtypes = [w.HANDLE, ctypes.POINTER(ModuleEntry)]
    k.ReadProcessMemory.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
    k.CloseHandle.argtypes = [w.HANDLE]

    def fail(what):
        sys.exit(f'{what} (Windows error {ctypes.get_last_error()}); try again {ELEVATED}')

    snapshot = k.CreateToolhelp32Snapshot(TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, pid)
    if snapshot == ctypes.c_void_p(-1).value:
        fail('cannot list the modules of that process')
    entry = ModuleEntry(size=ctypes.sizeof(ModuleEntry))
    found = k.Module32FirstW(snapshot, ctypes.byref(entry))         # the first one is always the program itself
    k.CloseHandle(snapshot)
    if not found:
        fail('that process has no main module')
    handle = k.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, pid)
    if not handle:
        fail('cannot open that process')

    def read(address, size):
        buf, got = ctypes.create_string_buffer(size), ctypes.c_size_t()
        return buf.raw if k.ReadProcessMemory(handle, address, buf, size, ctypes.byref(got)) and got.value == size else None

    return base.Memory(entry.name, entry.base, entry.length, read, lambda: k.CloseHandle(handle))
