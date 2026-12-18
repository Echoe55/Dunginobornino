"""Decompile functions with Ghidra, without opening Ghidra. A LAST RESORT for native code (docs/evidence.md): search a memory dump first
(kit/tools/dump_module.py), and aim this at the one address that search found. What it prints is labelled DECOMPILED, not MEASURED.

    python kit/tools/decompile.py <file> <out.c> <rva> [<rva> ...] [--depth N]

<file> is an .exe / .dll, or a dump made by kit/tools/dump_module.py. An rva is an address relative to the module base, in hex.
--depth N also decompiles what those functions call, N levels down.

The first run on a file imports it (minutes for a large one); later runs reuse the import. Ghidra uses a whole CPU core or more: do not
run it while something timing-sensitive is being measured.
"""
import argparse
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys

from platforms import NAME, current

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROJECTS = os.path.join(ROOT, 'local', 'ghidra')
SCRIPTS = os.path.join(ROOT, 'kit', 'tools', 'ghidra')
TIMEOUT_SECONDS = 3600
JAVA_HOMES = ('C:/Program Files/Eclipse Adoptium/jdk-2[1-9]*', '/usr/lib/jvm/*2[1-9]*', '/opt/homebrew/opt/openjdk@2[1-9]/libexec/openjdk.jdk/Contents/Home',
              '/usr/local/opt/openjdk@2[1-9]/libexec/openjdk.jdk/Contents/Home', '/Library/Java/JavaVirtualMachines/*2[1-9]*/Contents/Home')


def find_ghidra():
    path = os.path.join(ROOT, 'local', 'tools', 'ghidra', 'support', 'analyzeHeadless' + ('.bat' if NAME == 'windows' else ''))
    if not os.path.isfile(path):
        sys.exit(f'Ghidra is not installed here: run  {current.SETUP_COMMAND} --only ghidra+jdk21')
    return path


def java_environment():
    """Ghidra's environment, pointed at a Java 21 or newer when the normal one is not set."""
    env = dict(os.environ)
    homes = [h for pattern in JAVA_HOMES for h in sorted(glob.glob(pattern))]
    if not env.get('JAVA_HOME') and homes:
        env['JAVA_HOME'] = os.path.normpath(homes[-1])
    if not env.get('JAVA_HOME') and not shutil.which('java'):
        sys.exit(f'Java 21 is not installed: run  {current.SETUP_COMMAND} --only jdk21')
    return env


def import_arguments(file):
    """Extra import options. A memory dump is raw bytes and has to be told where it was loaded."""
    note = file + '.json'
    if not os.path.isfile(note):
        return []
    with open(note, encoding='utf-8') as f:
        base = json.load(f)['base']
    return ['-loader', 'BinaryLoader', '-loader-baseAddr', base, '-processor', 'x86:LE:64:default']


def run(cmd, env, log):
    with open(log, 'w', encoding='utf-8') as f:
        code = subprocess.run(cmd, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=TIMEOUT_SECONDS).returncode
    if code:
        sys.exit(f'Ghidra failed with code {code}; see {log}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file')
    ap.add_argument('out')
    ap.add_argument('rva', nargs='+')
    ap.add_argument('--depth', type=int, default=0)
    args = ap.parse_args()
    file, out = os.path.abspath(args.file), os.path.abspath(args.out)
    if not os.path.isfile(file):
        sys.exit(f'no such file: {file}')
    for rva in args.rva:
        int(rva, 16)
    os.makedirs(PROJECTS, exist_ok=True)
    stat = os.stat(file)                    # part of the name, so a new build or a new dump is imported afresh
    name = 'p' + hashlib.sha256(f'{file}|{stat.st_size}|{stat.st_mtime_ns}'.encode()).hexdigest()[:12]
    headless, env = find_ghidra(), java_environment()
    log = os.path.join(PROJECTS, name + '.log')
    if not os.path.isfile(os.path.join(PROJECTS, name + '.gpr')):
        print(f'importing {os.path.basename(file)} (first time only) ...', flush=True)
        run([headless, PROJECTS, name, '-import', file, '-noanalysis', *import_arguments(file)], env, log)
    if os.path.exists(out):
        os.remove(out)                      # so an old result can never be read as a new one
    run([headless, PROJECTS, name, '-process', os.path.basename(file), '-noanalysis', '-scriptPath', SCRIPTS,
         '-postScript', 'DecompileRVAs.java', out, str(args.depth), *args.rva], env, log)
    if not os.path.isfile(out):
        sys.exit(f'Ghidra finished but wrote nothing; see {log}')
    print(f'wrote {out}')


if __name__ == '__main__':
    main()
