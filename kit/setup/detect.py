"""Work out which engine a game uses, from its files. Reads only; never runs the game.

    python kit/setup/detect.py <game folder> [--json]

What to look for lives in engines.json. This file only does the looking.
"""
import argparse
import fnmatch
import json
import mmap
import os
import re
import sys

import executables

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_FILES = 200_000
HELPER_EXE = re.compile(r'crash|redist|setup|unins|easyanticheat|battleye|beservice|prereq|installer|subprocess|launcher|webhelper', re.I)
IL2CPP_MAGIC = bytes.fromhex('af1bb1fa')


def load_rules():
    with open(os.path.join(HERE, 'engines.json'), encoding='utf-8') as f:
        return json.load(f)


def list_files(root):
    """({lower-case '/rel/path': real path}, complete?). Links are not followed."""
    out = {}
    for folder, _, names in os.walk(root):
        for name in names:
            path = os.path.join(folder, name)
            out['/' + os.path.relpath(path, root).replace('\\', '/').lower()] = path
            if len(out) >= MAX_FILES:
                return out, False
    return out, True


def bytes_match(path, check):
    """True when the file starts with check['magic'] / ends with check['tail'] (hex)."""
    try:
        with open(path, 'rb') as f:
            magic, tail = bytes.fromhex(check.get('magic', '')), bytes.fromhex(check.get('tail', ''))
            if f.read(len(magic)) != magic:
                return False
            if tail:
                f.seek(-len(tail), os.SEEK_END)
                return f.read() == tail
        return True
    except OSError:
        return False


def first_match(files, glob, check=None):
    for rel, path in files.items():
        if fnmatch.fnmatchcase(rel, glob) and (check is None or bytes_match(path, check)):
            return rel
    return None


def score_engines(files, rules):
    """[(score, engine, [evidence])], best first; only engines with at least one marker present."""
    out = []
    for engine in rules['engines']:
        score, evidence = 0, []
        for glob, weight, *check in engine['markers']:
            hit = first_match(files, glob, check[0] if check else None)
            if hit:
                score += weight
                evidence.append(f'{hit}  (matches {glob})')
        if score:
            out.append((score, engine, evidence))
    return sorted(out, key=lambda x: -x[0])


def may_be_program(rel):
    """By name alone, so that not every file has to be opened. Programs on macOS and Linux usually have no extension."""
    extension = os.path.splitext(os.path.basename(rel))[1]
    return extension in ('', '.exe', '.x86_64', '.x86', '.arm64', '.bin') or '/contents/macos/' in rel


def main_exe(files):
    """The executable most likely to be the game: a Shipping build if there is one, else the largest that is not a helper."""
    exes = [(rel, p) for rel, p in files.items() if may_be_program(rel) and not HELPER_EXE.search(os.path.basename(rel)) and executables.kind(p)]
    if not exes:
        return None
    return max(exes, key=lambda e: ('shipping' in os.path.basename(e[0]), os.path.getsize(e[1])))[1]


def search_bytes(path, pattern):
    if os.path.getsize(path) == 0:
        return None
    with open(path, 'rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
        hit = re.search(pattern, m)
        return hit.group(0) if hit else None


def unreal_version(exe, exe_info):
    # "++UE5+Release-5.4", one regex step per character so the UTF-16 form (each followed by a zero) can be built from it
    steps = [rb'\+', rb'\+', b'U', b'E', rb'\d', rb'\+', *(bytes([c]) for c in b'Release'), b'-', rb'\d', rb'\.', rb'\d']
    for pattern in (b''.join(s + rb'\x00' for s in steps) + rb'(?:\d\x00)?', b''.join(steps) + rb'\d?'):
        hit = search_bytes(exe, pattern)
        if hit:
            return hit.replace(b'\0', b'').decode().split('-')[-1], 'branch name inside the executable'
    if exe_info.get('file_version'):
        return exe_info['file_version'], 'file version of the executable (no engine branch name found, so check it)'
    return None, None


def unity_version(files):
    for glob in ('*data/globalgamemanagers', '*data/data.unity3d', '*data/maindata'):
        rel = first_match(files, glob)
        hit = rel and search_bytes(files[rel], rb'(?:20\d\d|6000|[345])\.\d+\.\d+[abfp]\d+')
        if hit:
            return hit.decode(), rel
    return None, None


def engine_version(engine, files, exe, exe_info):
    if engine == 'unreal' and exe:
        return unreal_version(exe, exe_info)
    if engine == 'unity':
        return unity_version(files)
    return None, None


def il2cpp_note(files):
    rel = first_match(files, '*/global-metadata.dat')
    if not rel:
        return 'this is an IL2CPP build but there is no global-metadata.dat: it may be hidden or renamed'
    with open(files[rel], 'rb') as f:
        head = f.read(8)
    if head[:4] != IL2CPP_MAGIC:
        return 'global-metadata.dat does not start with the standard magic: it is probably encrypted'
    return f'IL2CPP metadata version {int.from_bytes(head[4:8], "little")}'


def choose_engine(ranked, rules, exe_info):
    """(engine, evidence, confidence)"""
    by_id = {e['id']: e for e in rules['engines']}
    if ranked and ranked[0][0] >= rules['min_score']:
        score, engine, evidence = ranked[0]
        runner_up = ranked[1][0] if len(ranked) > 1 else 0
        return engine, evidence, 'high' if score >= 5 and score >= 2 * runner_up else 'medium'
    if exe_info.get('dotnet'):
        return by_id['dotnet'], ['the executable is a .NET program'], 'medium'
    return by_id['native'], ['no known engine marker was found'], 'low'


def detect(root):
    rules = load_rules()
    files, complete = list_files(root)
    exe = main_exe(files)
    exe_info = executables.inspect(exe) if exe else {}
    ranked = score_engines(files, rules)
    engine, evidence, confidence = choose_engine(ranked, rules, exe_info)
    variant = next((v['id'] for v in engine.get('variants', []) if first_match(files, v['glob'])), None)
    version, version_from = engine_version(engine['id'], files, exe, exe_info)
    extras = {kind: [name for name, globs in names.items() if any(first_match(files, g) for g in globs)] for kind, names in rules['extras'].items()}
    notes = list(exe_info.get('packed', []))
    if exe_info.get('note'):
        notes.append(exe_info['note'])
    if variant == 'il2cpp':
        notes.append(il2cpp_note(files))
    if not complete:
        notes.append(f'the folder has more than {MAX_FILES} files and only the first {MAX_FILES} were looked at')
    return {
        'engine': engine['id'], 'engine_name': engine['name'], 'variant': variant, 'doc': engine['doc'],
        'version': version, 'version_from': version_from, 'confidence': confidence, 'evidence': evidence,
        'also_possible': [f"{e['name']} (score {s})" for s, e, _ in ranked if e['id'] != engine['id'] and s >= rules['min_score']],
        'exe': os.path.relpath(exe, root).replace('\\', '/') if exe else None, 'system': exe_info.get('system'), 'arch': exe_info.get('arch'),
        'files_scanned': len(files), 'notes': notes, **extras,
    }


def describe(r):
    """The report as plain lines for a person."""
    name = r['engine_name'] + (f" ({r['variant']})" if r['variant'] else '')
    lines = [('Engine', name), ('Version', f"{r['version']}  (from {r['version_from']})" if r['version'] else 'not found automatically'),
             ('Confidence', r['confidence']), ('Executable', (r['exe'] or 'not found') + (f" ({r['system']}, {r['arch']})" if r['arch'] else ''))]
    lines += [('Evidence', e) for e in r['evidence']]
    for key, label in (('also_possible', 'Or maybe'), ('anti_cheat', 'Anti-cheat'), ('online_sdk', 'Online SDKs')):
        if r[key]:
            lines.append((label, ', '.join(r[key])))
    lines += [('Note', n) for n in r['notes']]
    return [f'  {label + ":":<13}{text}' for label, text in lines]


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder')
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args()
    if not os.path.isdir(args.folder):
        sys.exit(f'not a folder: {args.folder}')
    report = detect(args.folder)
    print(json.dumps(report, indent=2) if args.json else '\n'.join(describe(report)))
