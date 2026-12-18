"""Start everything from a clean state, or shut it down. What "everything" is grows with the project: it is a list of steps.

    python kit/tools/boot.py up                     check, stop our side, start our side, start the game
    python kit/tools/boot.py up --no-client         the same without the game
    python kit/tools/boot.py up --restart-client    closes the game first if it is running; without this, "up" refuses
    python kit/tools/boot.py down                   stop our side, last started first
    python kit/tools/boot.py down --client          close the game too
    python kit/tools/boot.py status                 what is running

Restarting only the game is not a clean boot: the server still remembers the old session. Nothing saved is deleted.

The steps are in kit/config/boot.json. While its list is empty, every starter part in src/ is started, and then the game. Each step has a
"name" and ONE of these, a command as a list of words, where {python} means the project's Python:

    "check"   has to succeed, or nothing is touched. All checks run first.
    "run"     does something once and has to succeed: a build, a copy, preparing a database.
    "start"   keeps running until shutdown. "ready" is text it prints once it can be used (READY unless given).
              "stop" is an optional command that asks it to stop, for a part that has to save something first.

"seconds" changes how long any of them may take. "not_started" names parts in src/ that booting leaves alone, such as a launcher. "client" says how to start the game: "launch" is a program, or a link such as
steam://rungameid/123; "args" its options; "process" its name when running.
"""
import argparse
import datetime
import glob
import os
import subprocess
import sys
import time
import webbrowser

import psutil

import game_files
import processes
import project
import redirect
from platforms import current

SRC = os.path.join(project.ROOT, 'src')
CONFIG = os.path.join(project.ROOT, 'kit', 'config', 'boot.json')
LOGS = os.path.join(project.ROOT, 'local', 'logs')
RUNNING = os.path.join(project.ROOT, 'local', 'running.json')
READY, READY_SECONDS, RUN_SECONDS = 'READY', 60, 1800
KINDS = ('check', 'run', 'start')
STOP_SECONDS, CLIENT_SECONDS, CONTACT_SECONDS = 10, 90, 60
POLL_SECONDS = 0.3
TAIL_LINES = 15


# --- the steps --------------------------------------------------------------------------------------------------------

def starter_parts():
    """The parts in src/ that came from a starter, by name."""
    return sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(SRC, '*', '__main__.py')))


def kind(step):
    found = [k for k in KINDS if k in step]
    if len(found) != 1 or not step.get('name') or not isinstance(step[found[0]], list):
        sys.exit(f'a step in kit/config/boot.json needs a "name" and exactly one of {", ".join(KINDS)}, as a list of words: {step}')
    return found[0]


def steps(*wanted):
    """The steps of these kinds, in order."""
    listed = project.read_json(CONFIG).get('steps') or [{'name': n, 'start': ['{python}', f'src/{n}']} for n in starter_parts()]
    names = [s.get('name') for s in listed]
    if len(set(names)) != len(names):
        sys.exit(f'two steps in kit/config/boot.json have the same name: {names}')
    return [s for s in listed if kind(s) in wanted]


def command_of(words):
    """Paths in src/ are made absolute, so that a part can be recognised by its command line whoever started it."""
    return [sys.executable if w == '{python}' else os.path.join(project.ROOT, *w.split('/')) if w.startswith('src/') else w for w in words]


def unlisted_parts():
    """Parts in src/ that no step mentions."""
    used = {w.split('/')[1] for s in steps(*KINDS) for w in s[kind(s)] if w.startswith('src/')}
    folders = [n for n in os.listdir(SRC) if os.path.isdir(os.path.join(SRC, n)) and n != '__pycache__'] if os.path.isdir(SRC) else []
    return sorted(set(folders) - used - set(project.read_json(CONFIG).get('not_started', [])))


def carry_out(step, words):
    """Run a command to its end. Returns what went wrong, or None."""
    try:
        r = subprocess.run(command_of(words), cwd=project.ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors='replace',
                           timeout=step.get('seconds', RUN_SECONDS))
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"{step['name']}: {e}"
    if r.returncode:
        return f"{step['name']}: " + '\n'.join((r.stdout + r.stderr).strip().splitlines()[-TAIL_LINES:])
    return None


# --- checking ---------------------------------------------------------------------------------------------------------

def configuration(with_client):
    """([what stops the boot], [what is worth knowing])"""
    data, wrong, notes = project.load(), [], []
    if not data.get('engine'):
        return ['the project is not set up yet'], []
    if with_client:
        root = project.game_root()
        if data['exe'] and project.fingerprint(root, data['exe']) != data['build']:
            wrong.append('the game has changed since setup, probably an update: run setup again to accept it')
    wrong += filter(None, (carry_out(s, s['check']) for s in steps('check')))
    names = redirect.host_names()
    wrong += [f'{n} leads to {redirect.reaches(n)}, not to this computer. The owner runs this {current.ELEVATED}: python kit/tools/redirect.py apply'
              for n in names if redirect.reaches(n) != redirect.HERE]
    if not names:
        notes.append('no server names are redirected, so the game will look for the official servers')
    if names and not os.path.isfile(redirect.CERTIFICATE):
        notes.append('there is no certificate, so HTTPS is off')
    if not steps('start'):
        notes.append('there is nothing of ours to start')
    notes += [f'src/{n} is in no step in kit/config/boot.json, so it is not started' for n in unlisted_parts()]
    return wrong, notes


# --- stopping ---------------------------------------------------------------------------------------------------------

def started_by_us():
    """[(step name, process)] this project started, last one first. A process id can be reused, so the start time has to match too."""
    out = {}
    for name, (pid, started) in reversed(project.read_json(RUNNING).items()):
        try:
            p = psutil.Process(pid)
            if abs(p.create_time() - started) < 1:
                out[p.pid] = (name, p)
        except psutil.Error:
            continue
    for p in psutil.process_iter(['cmdline', 'ppid']):          # left over from a boot that was not recorded
        if p.info['ppid'] in out:
            continue                # part of one already listed
        for a in p.info['cmdline'] or []:
            if os.path.isabs(a) and os.path.dirname(os.path.normpath(a)) == SRC:
                out.setdefault(p.pid, (os.path.basename(a), p))
    return list(out.values())


def stop(process):
    """Stop a process and everything it started."""
    try:
        family = [process, *process.children(recursive=True)]
    except psutil.NoSuchProcess:
        return
    for p in family:
        try:
            p.terminate()
        except psutil.Error:
            continue
    _, alive = psutil.wait_procs(family, timeout=STOP_SECONDS)
    for p in alive:
        try:
            p.kill()
        except psutil.Error:
            continue
    _, alive = psutil.wait_procs(alive, timeout=STOP_SECONDS)
    if alive:
        sys.exit(f'could not stop {[p.pid for p in alive]}')


def stop_parts():
    listed = project.read_json(CONFIG).get('steps') or []        # not steps(): a mistake in the list must never prevent stopping
    asks = {s.get('name'): s for s in listed if isinstance(s.get('stop'), list)}
    for name, p in started_by_us():
        if not p.is_running():
            continue                # it went with one already stopped
        if name in asks:
            problem = carry_out(asks[name], asks[name]['stop'])
            print(f'  its stop command failed, so it was stopped the hard way: {problem}' if problem else f'  asked {name} to stop')
            wait_until(lambda p=p: not p.is_running(), STOP_SECONDS)
        stop(p)
        print(f'  stopped {name}')
    project.write_json(RUNNING, {})


def close_client():
    for p in client_processes():
        print(f"  closed the game: {p.info['name']} ({p.pid})")
        stop(p)


# --- the game ---------------------------------------------------------------------------------------------------------

def client_processes():
    """The running game: anything run from its folder, or (under Wine) going by its name."""
    root = project.game_root()
    wanted = project.read_json(CONFIG).get('client', {}).get('process') or os.path.basename(project.load().get('exe') or '')
    stem = wanted.lower().removesuffix('.exe')
    return [p for p in psutil.process_iter(['name', 'cmdline', 'exe'])
            if p.info['exe'] and game_files.inside(p.info['exe'], root) or stem and stem in processes.names(p)]


def launch_client():
    settings = project.read_json(CONFIG).get('client', {})
    launch = settings.get('launch') or project.game_exe()
    if '://' in launch:
        webbrowser.open(launch)
        return
    subprocess.Popen([launch, *settings.get('args', [])], cwd=os.path.dirname(launch), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, **current.DETACHED)


def wait_until(check, seconds):
    """The first true answer from check(), or its last answer when the time is up."""
    deadline = time.monotonic() + seconds
    while not (answer := check()) and time.monotonic() < deadline:
        time.sleep(POLL_SECONDS)
    return answer


def message_logs():
    return {f: os.path.getsize(f) for f in glob.glob(os.path.join(LOGS, '*', '*.ndjson'))}


def contacted(before):
    """The parts whose message log has grown."""
    return sorted({os.path.basename(os.path.dirname(f)) for f, size in message_logs().items() if size > before.get(f, 0)})


def start_client():
    before = message_logs()
    launch_client()
    if not wait_until(client_processes, CLIENT_SECONDS):
        sys.exit(f'the game was started but is not running after {CLIENT_SECONDS} seconds. If it needs its launcher, set "launch" in kit/config/boot.json')
    print('  the game is running')
    heard = wait_until(lambda: contacted(before), CONTACT_SECONDS)
    print(f"  it has contacted: {', '.join(heard)}" if heard else
          f'  it has sent nothing to our parts in {CONTACT_SECONDS} seconds. It may need a click first; if not, see the connect skill')


# --- starting ---------------------------------------------------------------------------------------------------------

def read_text(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        return f.read()


def start_part(step, folder):
    """Start one part and wait until it says it is ready."""
    name, log = step['name'], os.path.join(folder, step['name'] + '.log')
    env = {**os.environ, 'PYTHONUNBUFFERED': '1'}
    with open(log, 'w', encoding='utf-8') as out:           # a file and never a pipe: a pipe would keep whoever started this waiting
        p = subprocess.Popen(command_of(step['start']), cwd=project.ROOT, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, **current.DETACHED)
    running = project.read_json(RUNNING)
    running[name] = [p.pid, psutil.Process(p.pid).create_time()]
    project.write_json(RUNNING, running)
    ready = step.get('ready', READY)
    wait_until(lambda: ready in read_text(log) or p.poll() is not None, step.get('seconds', READY_SECONDS))
    ended = p.poll() is not None
    if not ended and ready in read_text(log):
        print(f'  {name} is ready ({p.pid})')
        return
    print('\n'.join(read_text(log).splitlines()[-TAIL_LINES:]))
    give_up(f"{name} {'stopped by itself' if ended else 'never said it was ready'}; its log is {log}")


def give_up(why):
    """Half a boot is worse than none."""
    stop_parts()
    sys.exit(why)


def start_parts():
    folder = os.path.join(LOGS, 'boot', datetime.datetime.now().strftime('%Y-%m-%d_%H%M%S'))
    os.makedirs(folder, exist_ok=True)
    for step in steps('run', 'start'):
        if kind(step) == 'start':
            start_part(step, folder)
            continue
        print(f"  {step['name']} ...", flush=True)
        problem = carry_out(step, step['run'])
        if problem:
            give_up(problem)


def status():
    for name, p in started_by_us():
        print(f'  {name} is running ({p.pid})')
    for p in client_processes() if project.load_local().get('game_root') else []:
        print(f"  the game is running: {p.info['name']} ({p.pid})")


def up(with_client, restart_client):
    print('== Checks')
    wrong, notes = configuration(with_client)
    for n in notes:
        print(f'  note: {n}')
    if wrong:
        sys.exit('\n'.join(f'  WRONG: {w}' for w in wrong) + '\nNothing was stopped or started.')
    if with_client and not restart_client and client_processes():
        sys.exit('The game is already running. Nothing was stopped or started. To close it and go on: --restart-client')
    print('== Stopping')
    if with_client:
        close_client()
    stop_parts()
    print('== Starting')
    start_parts()
    if with_client:
        print('== The game')
        start_client()
    print('BOOTED')


def down(with_client):
    if with_client:
        close_client()
    stop_parts()
    left = started_by_us()
    if left:
        sys.exit(f'still running: {[(name, p.pid) for name, p in left]}')
    print('SHUT DOWN')
    elsewhere = [n for n in redirect.host_names() if redirect.reaches(n) == redirect.HERE]
    if elsewhere:
        print(f"  note: the game still looks for its servers on this computer. To use the official ones, the owner runs this {current.ELEVATED}: "
              'python kit/tools/redirect.py undo')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='command', required=True)
    p = sub.add_parser('up')
    p.add_argument('--no-client', action='store_true')
    p.add_argument('--restart-client', action='store_true')
    p = sub.add_parser('down')
    p.add_argument('--client', action='store_true')
    sub.add_parser('status')
    args = ap.parse_args()
    if args.command == 'up':
        up(not args.no_client, args.restart_client)
    elif args.command == 'down':
        down(args.client)
    else:
        status()


if __name__ == '__main__':
    main()
