"""The setup. Run it through kit/setup.cmd (Windows) or kit/setup.sh (macOS, Linux), which prepare Python first.

With no options it asks questions. Safe to run again at any time: it only fetches what is missing.
It never changes anything in the game's folder.
"""
import argparse
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'kit', 'tools'))

import detect                                                   # noqa: E402  (these need the path above)
import fetch                                                    # noqa: E402
import find_games                                               # noqa: E402
import preferences                                              # noqa: E402
import project                                                  # noqa: E402
import read_access                                              # noqa: E402
from platforms import NAME as SYSTEM                            # noqa: E402

ENGINE_BLOCK = re.compile(r'(<!-- engine:start -->\r?\n).*?(<!-- engine:end -->)', re.S)
SERVICE_CHOICES = {'d': 'dead', 'l': 'live'}
NEEDS_A_CHOICE = 2              # exit code: several games match, or none


def ask(question, default=''):
    suffix = f' [{default}]' if default else ''
    try:
        return input(f'{question}{suffix}: ').strip() or default
    except EOFError:
        sys.exit('\nNo answer was given. To run without questions: --find "<game>" --yes, or --game <folder> --yes')


def heading(text):
    print(f'\n== {text}')


# --- 1. the game ----------------------------------------------------------------------------------------------------

def game_folder(answer):
    """A folder from whatever was typed or dragged in (quotes, ~, a path to a file inside it), or None."""
    text = answer.strip().strip('"\'')
    if os.sep == '/':
        text = text.replace('\\ ', ' ')         # how a Mac or Linux terminal writes a dragged-in path
    path = os.path.expanduser(os.path.expandvars(text))
    if os.path.isfile(path):
        path = os.path.dirname(path)
    return os.path.abspath(path) if path and os.path.isdir(path) else None


def list_games(games):
    for i, (name, folder) in enumerate(games, 1):
        print(f'  {i:>3}  {name:<40}  {folder}')


def find_by_name(wanted):
    """(name, folder) of the one game that fits. Stops, listing them, when it is not exactly one."""
    games = find_games.search(wanted)
    if len(games) == 1:
        return games[0]
    if games:
        print(f'{len(games)} games match "{wanted}". Say which, with --game <folder>:')
        list_games(games)
    else:
        print(f'No installed game matches "{wanted}". --list-games shows what was found; or give the folder with --game <folder>.')
    sys.exit(NEEDS_A_CHOICE)


def ask_game(default):
    """(name or None, folder)"""
    games = find_games.installed_games()
    if games:
        print('Games found on this computer:')
        list_games(games)
    while True:
        answer = ask('Type a number, or the path of the game folder', default)
        if answer.isdigit() and 1 <= int(answer) <= len(games):
            return games[int(answer) - 1]
        folder = game_folder(answer)
        if folder:
            return None, folder
        print(f'  There is no folder at: {answer or "(nothing was typed)"}')


def choose_game(args, old_root):
    """(name or None, folder)"""
    if args.find:
        return find_by_name(args.find)
    given = args.game or (old_root if args.yes or args.plan else None)
    if given:
        folder = game_folder(given)
        return (None, folder) if folder else sys.exit(f'there is no folder at: {given}')
    if args.yes or args.plan:
        sys.exit('which game? --find "<name>" or --game <folder>')
    return ask_game(old_root)


def one_game_only(report, args):
    """One project is one game: its findings would be wrong for any other."""
    old = project.load().get('exe')
    if not old or args.switch_game or os.path.basename(old) == os.path.basename(report['exe'] or ''):
        return
    sys.exit(f'This project is already set up for {project.load()["title"]} ({old}), and one project is one game.\n'
             'Make a new project from the template for another one. If this really is the same game, add --switch-game.')


def ask_service(default):
    print('Is the official online service still running?')
    print('  d = dead, it has shut down        l = live, or closing soon')
    while True:
        answer = ask('d or l', default[:1]).lower()[:1]
        if answer in SERVICE_CHOICES:
            return SERVICE_CHOICES[answer]


# --- 2. the engine --------------------------------------------------------------------------------------------------

def engine_ids():
    return [e['id'] for e in detect.load_rules()['engines']]


def ask_engine(suggested):
    while True:
        answer = ask('Press Enter if that is right, or type one of: ' + ', '.join(engine_ids()), suggested).lower()
        if answer in engine_ids():
            return answer
        print(f'  "{answer}" is not in the list.')


def override_engine(report, engine_id):
    """The report, corrected to an engine the person named."""
    if engine_id == report['engine']:
        return report
    engine = next(e for e in detect.load_rules()['engines'] if e['id'] == engine_id)
    return {**report, 'engine': engine_id, 'engine_name': engine['name'], 'doc': engine['doc'], 'variant': None,
            'version': None, 'version_from': None, 'confidence': 'set by hand', 'evidence': []}


# --- 3. saving ------------------------------------------------------------------------------------------------------

def point_claude_at_engine(doc):
    """Make CLAUDE.md load the notes for this engine."""
    path = os.path.join(ROOT, 'CLAUDE.md')
    with open(path, encoding='utf-8', newline='') as f:
        text = f.read()
    new, n = ENGINE_BLOCK.subn(lambda m: f'{m.group(1)}@docs/engines/{doc}\n{m.group(2)}', text)
    if n != 1:
        sys.exit(f'CLAUDE.md should have exactly one engine:start / engine:end block, found {n}')
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(new)


def save(title, folder, service, report):
    data = project.load()
    data.update(title=title, service=service, engine={k: report[k] for k in ('engine', 'engine_name', 'variant', 'version', 'doc')},
                exe=report['exe'], build=project.fingerprint(folder, report['exe']))
    project.save(data)
    project.save_local({**project.load_local(), 'game_root': folder})
    read_access.grant()             # reading the game must never stop a long job for a question
    point_claude_at_engine(report['doc'])
    with open(os.path.join(ROOT, 'notes', 'research', 'engine_detection.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(report, f, indent=2)


def choose_preferences(args):
    values, names = preferences.load(), list(preferences.OPTIONS)
    if args.yes:
        chosen = args.off.split('+') if args.off else []
        unknown = [n for n in chosen if n not in names]
        if unknown:
            sys.exit(f"not a preference: {', '.join(unknown)}. They are: {', '.join(names)}")
        preferences.save({**values, **{n: False for n in chosen}})
        return
    print('How would you like to work? You can change these at any time.')
    for i, name in enumerate(names, 1):
        print(f"  {i}  {'on ' if values[name] else 'off'}  {preferences.OPTIONS[name].label}")
    picked = {int(n) for n in re.findall(r'\d+', ask('Press Enter to keep them, or type the numbers to switch'))}
    preferences.save({n: on != (i in picked) for i, (n, on) in enumerate(values.items(), 1)})


def switch_on_commit_checks():
    """Tests and quality gates before every commit. This is a setting of this repository only."""
    if os.path.isdir(os.path.join(ROOT, '.git')):
        subprocess.run(['git', '-C', ROOT, 'config', 'core.hooksPath', '.githooks'], check=False)


# --- 4. tools -------------------------------------------------------------------------------------------------------

def show_tools(title, tools):
    if tools:
        print(title)
    for t in tools:
        state = '   (already here)' if fetch.already_there(t) else '   (installs on this computer itself)' if fetch.source(t) == 'package' else ''
        print(f"  {t['id']:<18}{t['why']}{state}")


def show_all_tools(tools):
    show_tools('Tools for this game:', tools.default)
    show_tools('Optional:', tools.optional)
    if tools.unavailable:
        print(f'Not made for {SYSTEM}: ' + ', '.join(t['id'] for t in tools.unavailable))


def choose_tools(tools, args):
    everything = {t['id']: t for t in tools.default + tools.optional}
    if args.only:
        names = args.only.split('+')
        unknown = [n for n in names if n not in everything]
        if unknown:
            sys.exit(f"not available here: {', '.join(unknown)}. Choose from: {', '.join(everything)}")
        return [everything[n] for n in names]
    show_all_tools(tools)
    if args.inside_only:
        return [t for t in tools.default if fetch.source(t) != 'package']
    if args.yes:
        return tools.default
    chosen = tools.default if ask('Install the first list? y or n', 'y').lower()[:1] == 'y' else []
    extra = ask('Optional ones to add, by name, separated by spaces (Enter for none)').split() if tools.optional else []
    return chosen + [t for t in tools.optional if t['id'] in extra]


def install_tools(tools, update):
    """Install each tool and return the ids of those that failed."""
    failed = []
    for t in tools:
        print(f"  {t['id']} ...", flush=True)
        status, detail = fetch.install(t, update)
        print(f'    {status}: {detail}')
        if status == 'FAILED':
            print(f'    by hand: {fetch.by_hand(t)}')
            failed.append(t['id'])
    return failed


def next_steps(service, report, failed, left):
    heading('Done' if not failed else f"Done, but these tools failed: {', '.join(failed)} (run setup again to retry)")
    steps = []
    if left:
        steps.append('These install on the computer itself, so they were left for the owner to agree to: --only ' + '+'.join(left))
    if service == 'live':
        steps.append('The service is still up, so RECORD IT FIRST: docs/capture-before-shutdown.md. This cannot be done later.')
    if report['anti_cheat']:
        steps.append(f"This game ships {', '.join(report['anti_cheat'])}. Read \"Anti-cheat\" in README.md before running any tool against the game.")
    how = next(e for e in detect.load_rules()['engines'] if e['id'] == report['engine'])['match_server']['build_with']
    steps.append(f'If a match server turns out to be needed, build it with: {how}. See docs/parts/match-server.md.')
    steps += [f'Read docs/engines/{report["doc"]} for what to expect from this engine.', 'Open this folder in Claude Code and say: start']
    for i, step in enumerate(steps, 1):
        print(f'  {i}. {step}')


# --- putting it together --------------------------------------------------------------------------------------------

def parse_args():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--find', metavar='NAME', help='use the installed game with this name')
    ap.add_argument('--game', metavar='FOLDER', help='use the game in this folder')
    ap.add_argument('--list-games', action='store_true', help='list the installed games, and stop')
    ap.add_argument('--plan', action='store_true', help='say what would be done, and stop: nothing is saved or installed')
    ap.add_argument('--title')
    ap.add_argument('--engine', choices=engine_ids(), help='override the engine that was detected')
    ap.add_argument('--service', choices=sorted(SERVICE_CHOICES.values()), help='is the official service dead or live?')
    ap.add_argument('--only', metavar='ID+ID', help='install just these tools')
    ap.add_argument('--inside-only', action='store_true', help='only tools that stay in this folder; nothing is installed on the computer itself')
    ap.add_argument('--skip-tools', action='store_true')
    ap.add_argument('--update', action='store_true', help='fetch tools again even if present')
    ap.add_argument('--switch-game', action='store_true', help='allow pointing an existing project at a different program')
    ap.add_argument('--off', metavar='NAME+NAME', help='with --yes: preferences to switch off. ' + ', '.join(preferences.OPTIONS))
    ap.add_argument('--yes', action='store_true', help='no questions: take the defaults')
    return ap.parse_args()


def get_tools(tools, args):
    """(ids that failed, ids left for the owner to agree to)"""
    if args.skip_tools:
        print('  skipped')
        return [], []
    failed = install_tools(choose_tools(tools, args), args.update)
    left = [t['id'] for t in tools.default if fetch.source(t) == 'package' and not fetch.already_there(t)] if args.inside_only else []
    return failed, left


def main():
    args = parse_args()
    if args.list_games:
        list_games(find_games.installed_games())
        return 0
    old, old_root = project.load(), project.load_local().get('game_root', '')
    quiet = args.yes or args.plan

    heading('1 of 4  The game')
    name, folder = choose_game(args, old_root)
    print(f'Folder: {folder}')

    heading('2 of 4  The engine')
    print('Looking through it ...', flush=True)
    report = detect.detect(folder)
    print('\n'.join(detect.describe(report)))
    one_game_only(report, args)
    report = override_engine(report, args.engine or (report['engine'] if quiet else ask_engine(report['engine'])))
    tools = fetch.wanted(fetch.load_catalog(), report['engine'], report['variant'])
    if args.plan:
        heading('What setup would fetch')
        show_all_tools(tools)
        print('\nThis was only the plan: nothing has been saved or installed.')
        return 0

    heading('3 of 4  Saving')
    title = args.title or name or old.get('title') or os.path.basename(folder)
    if not quiet and not args.title:
        title = ask('Name of the game', title)
    service = args.service or (old.get('service', 'dead') if quiet else ask_service(old.get('service', 'dead')))
    save(title, folder, service, report)
    choose_preferences(args)
    switch_on_commit_checks()
    print('  kit/config/project.json (shared) and local/settings.json (this computer only)')

    heading('4 of 4  Tools')
    failed, left = get_tools(tools, args)
    next_steps(service, report, failed, left)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
