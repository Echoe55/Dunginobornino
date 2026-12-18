"""Scores our own code out of 10 on three things. No change may take a score below its gate.

    python kit/tools/code_quality.py                   the numbers
    python kit/tools/code_quality.py --check           scores against the gates; exit 1 and an ALERT when one is below
    python kit/tools/code_quality.py --raise-gates     after an improvement: today's scores become the gates
    python kit/tools/code_quality.py --compare HEAD    numbers at a git ref -> numbers now
    python kit/tools/code_quality.py --sites           every place shared code names one piece of content
    python kit/tools/code_quality.py --worst 10        the most complex functions

  separation     Shared code must not name one hero, map, mode or item: that belongs in a content/ folder. Names come from the files
                 and folders under content/, plus kit/config/quality.json "aliases". It only sees rules gated BY NAME: a change to shared code
                 made for one piece of content but not named after it is invisible here.
  complexity     Share of all branches that sit in functions with more than 50 of them.
  function size  How many functions are over 300 lines.

A function whose name says nothing about what it does (doThing2, handlePartB) is an alert too.

The gates are in kit/config/quality_gates.json and only go up. If a score drops, fix the code: lowering a gate or re-tuning a weight is the owner's
decision. Python is measured exactly; languages with braces are measured approximately but consistently, which is what comparing needs.
"""
import argparse
import ast
import bisect
import collections
import io
import json
import os
import re
import subprocess
import sys
import tarfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BRACES = ('.c', '.cc', '.cpp', '.cs', '.go', '.h', '.hpp', '.java', '.js', '.kt', '.mjs', '.rs', '.ts')
GATES = 'kit/config/quality_gates.json'
COMPLEX, LONG = 50, 300
WEIGHTS = {'site_per_kloc': 1.6, 'mixed_function': 0.08, 'complex_percent': 0.19, 'long_function': 0.25}
EMPTY_WORDS = 'part|step|helper|func|function|method|chunk|section'
EMPTY_NAME = re.compile(rf'(^| )({EMPTY_WORDS})(\d+| \d+| [a-z]| one| two| three)$|(^| )(stuff|thing|misc)\d*$')

Function = collections.namedtuple('Function', 'complexity lines name start end file')
Site = collections.namedtuple('Site', 'file line unit text function')

COMMENT_OR_STRING = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|`(?:\\.|[^`\\])*`', re.S)
BRANCH = re.compile(r'\b(?:if|for|while|case|catch|match)\b|&&|\|\||\?')
CALLABLE = re.compile(r'([A-Za-z_~][\w:~]*)\s*(?:<[^()]*>)?\s*\(')
ARROW = re.compile(r'(?:const|let|var)\s+(\w+)\s*=[^;]*=>\s*$', re.S)
CONTAINER = re.compile(r'\b(?:class|struct|interface|namespace|enum|record|trait|impl|mod|extern|union)\b[^()=;]*$')


def load_config():
    with open(os.path.join(ROOT, 'kit/config/quality.json'), encoding='utf-8') as f:
        return json.load(f)


# --- reading source -------------------------------------------------------------------------------------------------

def measurable(path, cfg):
    return path.endswith(BRACES + ('.py',)) and not any(re.search(p, path) for p in cfg['exclude'])


def from_ref(ref, roots):
    tracked = [r for r in roots if subprocess.run(['git', '-C', ROOT, 'cat-file', '-e', f'{ref}:{r}'], capture_output=True).returncode == 0]
    if not tracked:
        sys.exit(f'refusing: none of {roots} exist at {ref}')
    raw = subprocess.run(['git', '-C', ROOT, 'archive', ref, *tracked], check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        for m in tar.getmembers():
            if m.isfile():
                yield m.name, tar.extractfile(m).read()


def from_disk(roots):
    for root in roots:
        for folder, _, names in os.walk(os.path.join(ROOT, root)):
            for n in names:
                path = os.path.join(folder, n)
                rel = os.path.relpath(path, ROOT).replace('\\', '/')
                if rel.endswith(BRACES + ('.py',)):
                    with open(path, 'rb') as f:
                        yield rel, f.read()


def sources(ref, cfg):
    files = from_ref(ref, cfg['roots']) if ref else from_disk(cfg['roots'])
    out = {p: b.decode('utf-8', 'replace').replace('\r\n', '\n') for p, b in files if measurable(p, cfg)}
    if not out:
        sys.exit(f"refusing to score: no source files under {cfg['roots']}. A score of nothing is not a score.")
    return out


# --- functions ------------------------------------------------------------------------------------------------------

PY_BRANCHES = (ast.If, ast.IfExp, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.comprehension, ast.match_case)
PY_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


def python_functions(text, file):
    def branches(node):
        n = 0
        for child in ast.iter_child_nodes(node):
            if isinstance(child, PY_FUNCTIONS):
                continue                                # counted on its own
            n += isinstance(child, PY_BRANCHES)
            n += len(child.values) - 1 if isinstance(child, ast.BoolOp) else 0
            n += branches(child)
        return n
    return [Function(1 + branches(n), n.end_lineno - n.lineno + 1, n.name, n.lineno, n.end_lineno, file)
            for n in ast.walk(ast.parse(text)) if isinstance(n, PY_FUNCTIONS)]


def blank(text):
    """Comments removed and strings emptied, with every line kept in place."""
    def one(m):
        s = m.group(0)
        return ('""' if s[0] in '"\'`' else '') + '\n' * s.count('\n')
    return re.sub(r'(?m)^[ \t]*#.*$', '', COMMENT_OR_STRING.sub(one, text))


def function_name(head):
    """The function a '{' opens, given the text before it; None when it opens something else."""
    arrow = ARROW.search(head)
    if arrow:
        return arrow.group(1)
    call = CALLABLE.search(head)
    return call.group(1) if call and '=' not in head.split('(')[0] else None


def brace_functions(text, file):
    code = blank(text)
    out, seg, start, depth, name = [], 0, None, 0, None
    for i, ch in enumerate(code):
        if ch == '{':
            if start is not None:
                depth += 1
                continue
            head = code[seg:i].strip()
            if not head or CONTAINER.search(head):      # look inside classes and namespaces
                seg = i + 1
                continue
            start, depth, name = i, 1, function_name(head)
        elif ch == '}':
            seg = i + 1
            if start is None:
                continue
            depth -= 1
            if depth == 0:
                if name:
                    body = code[start:i]
                    first = code.count('\n', 0, start) + 1
                    out.append(Function(1 + len(BRANCH.findall(body)), body.count('\n') + 1, name, first, first + body.count('\n'), file))
                start = None
        elif ch == ';' and start is None:
            seg = i + 1
    return out


def functions(text, file):
    if not file.endswith('.py'):
        return brace_functions(text, file)
    try:
        return python_functions(text, file)
    except SyntaxError as e:
        sys.exit(f'refusing to score: {file} does not parse: {e}')


# --- separation -----------------------------------------------------------------------------------------------------

def words(name):
    """'iceMage_v2' -> ('ice', 'mage', 'v2')"""
    return tuple(w.lower() for w in re.findall(r'[A-Z]+(?![a-z])|[A-Z]?[a-z]+\d*|\d+', name))


def content_units(paths, cfg):
    """{word tuple: content unit} from the files and folders directly under each content directory, plus the aliases."""
    units = {}
    for path in paths:
        unit = owner(path, cfg)
        if unit and not unit.startswith('_'):
            units[words(unit)] = unit
    for unit, aliases in cfg['aliases'].items():
        units.update({words(a): unit for a in aliases})
    return {w: u for w, u in units.items() if w}


def named_units(text, units):
    """The units whose whole name appears, word for word, in an identifier or string."""
    w = words(text)
    return {u for key, u in units.items() if any(w[i:i + len(key)] == key for i in range(len(w) - len(key) + 1))}


PY_TOKEN = re.compile(r'#[^\n]*|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|[A-Za-z_]\w*')
BRACE_TOKEN = re.compile(COMMENT_OR_STRING.pattern + r'|[A-Za-z_]\w*', re.S)


def sites(text, file, units, funcs):
    """Every identifier or short string in this file that names a content unit."""
    out = []
    line_starts = [0] + [m.end() for m in re.finditer('\n', text)]
    for m in (PY_TOKEN if file.endswith('.py') else BRACE_TOKEN).finditer(text):
        token = m.group(0)
        if token.startswith(('#', '//', '/*')) or ' ' in token:     # a comment, or a sentence for people
            continue
        for unit in named_units(token, units):
            line = bisect.bisect_right(line_starts, m.start())
            fn = next((f.name for f in funcs if f.start <= line <= f.end), '')
            out.append(Site(file, line, unit, token[:60], fn))
    return out


def owner(file, cfg):
    """The content unit a file belongs to, or None for shared code."""
    for d in cfg['content_dirs']:           # a * stands for any one folder
        m = re.match(re.escape(d).replace(r'\*', '[^/]+') + '/([^/]+)', file)
        if m:
            return m.group(1).rsplit('.', 1)[0]
    return None


def says_nothing(name):
    """Is this function named for its place in a list instead of what it does?"""
    return bool(EMPTY_NAME.search(' '.join(words(name))))


# --- scores ---------------------------------------------------------------------------------------------------------

def score(penalty):
    return round(max(0.0, 10.0 - penalty), 1)


def percent(part, whole):
    return round(100 * part / whole, 1) if whole else 0.0


def measure(ref=None):
    cfg = load_config()
    src = sources(ref, cfg)
    units = content_units(src, cfg)
    all_funcs, shared, cross = [], [], []
    for file, text in sorted(src.items()):
        funcs = functions(text, file)
        all_funcs += funcs
        found = sites(text, file, units, funcs)
        mine = owner(file, cfg)
        if mine:
            cross += [s for s in found if s.unit != mine]
        elif not any(re.search(p, file) for p in cfg['separation_exempt']):
            shared += found
    per_function = collections.defaultdict(set)
    for s in shared:
        per_function[(s.file, s.function)].add(s.unit)
    mixed = sum(len(u) > 1 for (_, fn), u in per_function.items() if fn)
    lines = sum(t.count('\n') + 1 for t in src.values())
    branches = sum(f.complexity for f in all_funcs)
    complex_percent = percent(sum(f.complexity for f in all_funcs if f.complexity > COMPLEX), branches)
    long_functions = sum(f.lines > LONG for f in all_funcs)
    numbers = {
        'source lines': lines, 'functions': len(all_funcs), 'content units': len(set(units.values())),
        'most complex function': max((f.complexity for f in all_funcs), default=0),
        'longest function': max((f.lines for f in all_funcs), default=0),
        f'% of branches in functions over {COMPLEX}': complex_percent,
        f'functions over {LONG} lines': long_functions,
        'functions whose names say nothing': sum(says_nothing(f.name) for f in all_funcs),
        'content names in shared code': len(shared), 'shared functions mixing content': mixed,
        'content naming other content': len(cross),
        'SCORE separation': score((len(shared) + len(cross)) * 1000 / lines * WEIGHTS['site_per_kloc'] + mixed * WEIGHTS['mixed_function']),
        'SCORE complexity': score(complex_percent * WEIGHTS['complex_percent']),
        'SCORE function size': score(long_functions * WEIGHTS['long_function']),
    }
    return numbers, shared, cross, sorted(all_funcs, reverse=True)


def lowered_gates(gates):
    """Gates that are lower than in the last commit. Gates only go up."""
    r = subprocess.run(['git', '-C', ROOT, 'show', f'HEAD:{GATES}'], capture_output=True, text=True)
    if r.returncode:
        return []           # nothing has been committed yet
    return [f'the {k} gate was lowered from {v} to {gates.get(k)}' for k, v in json.loads(r.stdout).items() if gates.get(k, 0) < v]


def problems(numbers, gates):
    """What is wrong, in words."""
    scores = scores_of(numbers)
    if set(scores) != set(gates):
        return [f'{GATES} lists {sorted(gates)} and the scores are {sorted(scores)}']
    low = [f'{k} is {v}, below its gate of {gates[k]}' for k, v in scores.items() if v < gates[k]]
    empty = numbers.get('functions whose names say nothing', 0)
    return low + ([f'{empty} function names say nothing about what they do'] if empty else [])


def scores_of(numbers):
    return {k.removeprefix('SCORE '): v for k, v in numbers.items() if k.startswith('SCORE ')}


def load_gates():
    with open(os.path.join(ROOT, GATES), encoding='utf-8') as f:
        return json.load(f)


def check(numbers, raise_gates=False):
    gates, scores = load_gates(), scores_of(numbers)
    print('code quality: ' + ', '.join(f'{k} {v} (gate {gates.get(k)})' for k, v in scores.items()))
    wrong = problems(numbers, gates) + lowered_gates(gates)
    for w in wrong:
        print(f'CODE QUALITY ALERT: {w}')
    if wrong:
        print('fix this before committing. See: python kit/tools/code_quality.py --sites / --worst 10')
        return 1
    if raise_gates:
        with open(os.path.join(ROOT, GATES), 'w', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps(scores, indent=2) + '\n')
        print(f'the gates are now {scores}')
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--raise-gates', action='store_true')
    ap.add_argument('--compare', metavar='REF')
    ap.add_argument('--sites', action='store_true')
    ap.add_argument('--worst', type=int, default=0)
    args = ap.parse_args()
    numbers, shared, cross, funcs = measure()
    if args.check or args.raise_gates:
        return check(numbers, args.raise_gates)
    before = measure(args.compare)[0] if args.compare else None
    for k, v in numbers.items():
        print(f'{k:<44}' + (f'{before[k]:>8} -> {v:>8}' if before else f'{v:>8}'))
    if args.sites:
        for kind, found in (('shared code', shared), ('other content', cross)):
            for s in found:
                print(f"{s.file}:{s.line}  names {s.unit}: {s.text}  in {s.function or '(file scope)'}  [{kind}]")
    for f in funcs[:args.worst]:
        print(f'{f.file}:{f.start}  {f.name}  complexity {f.complexity}, {f.lines} lines')
    return 0


if __name__ == '__main__':
    sys.exit(main())
