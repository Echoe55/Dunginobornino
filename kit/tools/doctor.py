"""What state is this project in? Runs at the start of every Claude Code session, and needs nothing installed.

    python kit/tools/doctor.py              everything
    python kit/tools/doctor.py --strict     exit 1 if anything needs attention
"""
import os
import re
import subprocess
import sys

import code_quality
import game_files
import preferences
import project
import questions
import read_access
import untested
from platforms import current

# These files are read into every session. Letting them grow without limit is how they stop being read.
MAX_LINES = {'CLAUDE.md': 200, 'notes/RESUME.md': 200}
MAX_COMMITTED_BYTES = 10_000_000
RECORDING = re.compile(r'\.(pcap|pcapng|mitm|har)$', re.I)
LABEL = re.compile(r'\b(MEASURED|DECOMPILED|INFERRED)\b')
HTML_COMMENT = re.compile(r'<!--.*?-->', re.S)


def path(*parts):
    return os.path.join(project.ROOT, *parts)


def setup_state():
    """(summary, [problems])"""
    data = project.load()
    if not data.get('engine'):
        return 'NOT SET UP YET: no game has been chosen. Claude: when the owner asks for setup or names a game, use the setup skill.', []
    e = data['engine']
    name = e['engine_name'] + (f" ({e['variant']})" if e['variant'] else '') + (f" {e['version']}" if e['version'] else '')
    problems = []
    root = os.environ.get('GAME_ROOT') or project.load_local().get('game_root')
    if not root or not os.path.isdir(root):
        problems.append(f'the game folder is not set on this computer, or is gone: run {current.SETUP_COMMAND}')
    if data['service'] == 'live':
        problems.append('the official service is still up: is everything in docs/capture-before-shutdown.md recorded yet? (set "service": "dead" once it closes)')
    return f"{data['title']}: {name}. Official service: {data['service']}.", problems


def long_documents():
    out = []
    for file, limit in MAX_LINES.items():
        with open(path(file), encoding='utf-8') as f:
            n = sum(1 for _ in f)
        if n > limit:
            out.append(f'{file} is {n} lines, the limit is {limit}: move old parts to docs/ or notes/research/')
    return out


def waiting_questions():
    """A line for the start of a session when questions are banked, so that they go at the end of the next report (.claude/rules/unattended.md)."""
    n = questions.count()
    if not n:
        return None
    return f"{n} question{' for the owner is' if n == 1 else 's for the owner are'} banked in notes/RESUME.md: put {'it' if n == 1 else 'them'} at the end of your report (python kit/tools/questions.py list)"


def unreadable_game():
    """Folders of the game that Claude Code would stop to ask about before reading them (kit/tools/read_access.py)."""
    return [f'Claude Code will ask before reading {folder}: python kit/tools/read_access.py' for folder in read_access.missing()]


def unlabelled_notes():
    """Decisions and research notes with no MEASURED, DECOMPILED or INFERRED in them: the next reader cannot tell how far to trust them (docs/evidence.md)."""
    out = []
    for folder in ('notes/decisions', 'notes/research'):
        for here, _, names in os.walk(path(folder)):
            for name in sorted(n for n in names if n.endswith('.md')):
                with open(os.path.join(here, name), encoding='utf-8') as f:
                    if not LABEL.search(HTML_COMMENT.sub('', f.read())):
                        out.append(f'{os.path.relpath(os.path.join(here, name), project.ROOT)} has no MEASURED, DECOMPILED or INFERRED label (docs/evidence.md)'.replace(os.sep, '/'))
    return out


def unlisted_recordings():
    """Recordings of the original that notes/RESUME.md does not name. Someone who does not know a recording exists will try things out instead of comparing with it (docs/evidence.md)."""
    folder = path('local', 'captures')
    if not os.path.isdir(folder):
        return []
    with open(path('notes', 'RESUME.md'), encoding='utf-8') as f:
        notes = f.read()
    unlisted = []
    for here, _, names in os.walk(folder):
        unlisted += [os.path.relpath(os.path.join(here, n), folder).replace(os.sep, '/') for n in names if RECORDING.search(n) and n not in notes]
    return [f'a recording is not listed under "Evidence we hold" in notes/RESUME.md: local/captures/{n}' for n in sorted(unlisted)]


def unwanted_in_git():
    """Large files, and file types that usually are the game's own."""
    r = subprocess.run(['git', '-C', project.ROOT, 'ls-files', '-z'], capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        return []
    out = []
    for f in filter(None, r.stdout.split('\0')):
        if re.search(r'\.(pak|ucas|utoc|uasset|umap|assets|bundle|pcapng?|exe|dll|bin|dmp|pem|key)$', f, re.I):
            out.append(f'{f} is committed, and that file type should not be')
        elif os.path.exists(path(f)) and os.path.getsize(path(f)) > MAX_COMMITTED_BYTES:
            out.append(f'{f} is committed and over {MAX_COMMITTED_BYTES // 1_000_000} MB')
    return out


def changed_game_files():
    return [f'a game file is {state}: {file} (python kit/tools/game_files.py status)' for file, _, state in game_files.changed() if state != 'original']


def quality():
    numbers = code_quality.measure()[0]
    scores = code_quality.scores_of(numbers)
    gates = code_quality.load_gates()
    low = [f'CODE QUALITY ALERT: {p}' for p in code_quality.problems(numbers, gates) + code_quality.lowered_gates(gates)]
    return 'Code quality: ' + ', '.join(f'{k} {v}' for k, v in scores.items()) + '.', low


def main():
    summary, problems = setup_state()
    quality_line, low = quality()
    problems += long_documents() + unreadable_game() + unlisted_recordings() + unlabelled_notes() + unwanted_in_git() + changed_game_files() + low
    print(summary)
    print(quality_line)
    if untested.summary():
        print(untested.summary())
    if waiting_questions():
        print(waiting_questions())
    print('Preferences (the owner\'s choice; they decide between these and anything else that says otherwise):')
    for line in preferences.told_to_ai():
        print(f'  - {line}')
    for p in problems:
        print(f'  ! {p}')
    return 1 if problems and '--strict' in sys.argv else 0


if __name__ == '__main__':
    sys.exit(main())
