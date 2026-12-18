"""Turns something that works now into a test that it goes on working.

    python kit/tools/regression.py keep <part> <name> --why "..." --match "POST /login"     for a part made from the web starter
    python kit/tools/regression.py keep <part> <name> --why "..."                           for one made from the raw starter
        --ignore time+token     fields that are different every time
        --replace               the answer was meant to change: keep the new one

Takes the newest matching exchange from the part's log, removes secrets, and saves it in src/<part>/tests/regression/. From then on it is
played back at every check. Raw messages cannot be cleaned of secrets automatically: look at them before committing.
"""
import argparse
import base64
import json
import os
import re
import sys

import project
import scrub

LOGS = os.path.join(project.ROOT, 'local', 'logs')
SRC = os.path.join(project.ROOT, 'src')


# --- comparing ------------------------------------------------------------------------------------------------------

def differences(expected, actual, ignore=(), where=''):
    """Every difference, in words, saying where. Fields named in `ignore` are not compared, at any depth."""
    if isinstance(expected, dict) and isinstance(actual, dict):
        out = []
        for key in [*expected, *(k for k in actual if k not in expected)]:
            at = f'{where}.{key}'.lstrip('.')
            if key in ignore:
                continue
            if key not in actual:
                out.append(f'{at} is missing')
            elif key not in expected:
                out.append(f'{at} is new: {actual[key]!r}')
            else:
                out += differences(expected[key], actual[key], ignore, at)
        return out
    if isinstance(expected, list) and isinstance(actual, list):
        out = [f'{where or "the list"} has {len(actual)} items, not {len(expected)}'] if len(expected) != len(actual) else []
        for i, (e, a) in enumerate(zip(expected, actual)):
            out += differences(e, a, ignore, f'{where}[{i}]')
        return out
    same = expected == actual and isinstance(expected, bool) == isinstance(actual, bool)        # in Python, 1 == True
    return [] if same else [f'{where or "it"} is {actual!r}, not {expected!r}']


# --- cases ----------------------------------------------------------------------------------------------------------

def cases(tests_folder):
    """[(name, case)] kept for a part."""
    folder = os.path.join(tests_folder, 'regression')
    names = sorted(n for n in os.listdir(folder) if n.endswith('.json')) if os.path.isdir(folder) else []
    return [(n.removesuffix('.json'), project.read_json(os.path.join(folder, n))) for n in names]


def as_data(text):
    """JSON if it is JSON."""
    try:
        return json.loads(text)
    except (TypeError, ValueError):
        return text


def body_bytes(text):
    return base64.b64decode(text[7:]) if text.startswith('base64:') else text.encode()


def read_log(part):
    """('web' | 'raw', [entries])"""
    for kind, file in (('web', 'requests.ndjson'), ('raw', 'messages.ndjson')):
        path = os.path.join(LOGS, part, file)
        if os.path.isfile(path):
            with open(path, encoding='utf-8') as f:
                return kind, [json.loads(line) for line in f if line.strip()]
    sys.exit(f'{part} has no log in local/logs/{part}/: start it, use it, then try again')


def web_case(entries, match):
    """The newest answered request that fits 'METHOD /path'."""
    if not match:
        sys.exit('say which request to keep: --match "POST /login"')
    found = [e for e in entries if e['kind'] == 'http' and f"{e['method']} {e['path']}" == match]
    if not found:
        sys.exit(f'nothing in the log is exactly "{match}"')
    e = found[-1]
    if not e['handled'] or e['status'] >= 500 or e.get('answer') is None:
        sys.exit(f'the newest "{match}" was not answered properly (status {e["status"]}), so there is nothing to keep')
    e = json.loads(scrub.clean(json.dumps({k: e[k] for k in ('method', 'path', 'query', 'body', 'status', 'answer')})))
    kept = {k.lower(): v for k, v in found[-1]['headers'].items() if k.lower() == 'content-type'}       # the rest can hold secrets
    return {'request': {'method': e['method'], 'path': e['path'], 'query': e['query'], 'headers': kept, 'body': e['body']},
            'expect': {'status': e['status'], 'answer': as_data(e['answer'])}}


def raw_case(entries, _match):
    """The newest connection that was answered."""
    sent = [e for e in entries if e['direction'] == 'sent']
    if not sent:
        sys.exit('nothing in the log was answered, so there is nothing to keep')
    peer, port = sent[-1]['peer'], sent[-1]['port']
    mine = [e for e in entries if (e['peer'], e['port']) == (peer, port)]
    opened = [i for i, e in enumerate(mine) if e['direction'] == 'open']
    talk = mine[opened[-1]:] if opened else mine
    return {'messages': [[e['direction'], e['hex']] for e in talk if e['direction'] in ('received', 'sent')]}


def keep(part, name, why, match='', ignore=(), replace=False):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', name):
        sys.exit(f'a name is lower case words with - between them, saying what works: {name}')
    tests = os.path.join(SRC, part, 'tests')
    if not os.path.isdir(os.path.join(SRC, part)):
        sys.exit(f'there is no src/{part}')
    path = os.path.join(tests, 'regression', name + '.json')
    if os.path.exists(path) != replace:
        sys.exit(f'{name} already exists: --replace if the change was meant' if not replace else f'there is no {name} to replace')
    kind, entries = read_log(part)
    case = (web_case if kind == 'web' else raw_case)(entries, match)
    project.write_json(path, {'why': why, 'ignore': list(ignore), **case})
    print(f'kept as src/{part}/tests/regression/{name}.json')
    print('LOOK AT IT before committing: it must hold nothing private, and the answer in it has to be the right one.')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('command', choices=['keep'])
    ap.add_argument('part')
    ap.add_argument('name')
    ap.add_argument('--why', required=True, help='what would be broken if this failed')
    ap.add_argument('--match', default='')
    ap.add_argument('--ignore', default='')
    ap.add_argument('--replace', action='store_true')
    args = ap.parse_args()
    keep(args.part, args.name, args.why, args.match, [f for f in args.ignore.split('+') if f], args.replace)


if __name__ == '__main__':
    main()
