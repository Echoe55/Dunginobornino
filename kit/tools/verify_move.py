"""Prove that a refactor only MOVED code: every line of code that was removed has to turn up again somewhere.

    python kit/tools/verify_move.py [REF]      compare a git ref (HEAD unless given) with the files now

For splitting a long function into named steps, or moving code between files. Spacing and comments are ignored. Lines that leave or skip
(return, continue, break) are listed separately, because splitting a function has to rewrite those: read each one. Exit code 1 if anything
else is missing.

It cannot see code that was put back in a different ORDER, or a name that now means a different variable. Tests have to.
"""
import collections
import re
import sys

import code_quality

CONTROL = re.compile(r'\b(return|continue|break|yield|await)\b')


def code_lines(text, file):
    """How often each line of code occurs, without spacing or comments."""
    if file.endswith('.py'):
        text = re.sub(r'(?m)^\s*#.*$', '', text)
    else:
        text = code_quality.COMMENT_OR_STRING.sub(lambda m: '' if m.group(0)[0] == '/' else m.group(0), text)
    squeezed = (re.sub(r'\s+', '', line) for line in text.split('\n'))
    originals = {re.sub(r'\s+', '', line): line.strip() for line in text.split('\n')}
    return collections.Counter(s for s in squeezed if len(s) > 2), originals


def compare(before, after):
    """([(file, line) missing], [(file, line) of control flow to read]) between two {file: text}."""
    added, removed, words = collections.Counter(), [], {}
    for file in sorted(set(before) | set(after)):
        old, originals = code_lines(before.get(file, ''), file)
        new, _ = code_lines(after.get(file, ''), file)
        words.update(originals)
        added += new - old
        removed += [(file, line) for line, n in (old - new).items() for _ in range(n)]
    missing, control = [], []
    for file, line in removed:
        if added[line] > 0:
            added[line] -= 1
        else:
            (control if CONTROL.search(words[line]) else missing).append((file, words[line]))
    return missing, control


def main():
    cfg = code_quality.load_config()
    missing, control = compare(code_quality.sources(sys.argv[1] if len(sys.argv) > 1 else 'HEAD', cfg), code_quality.sources(None, cfg))
    for title, found in (('MISSING', missing), ('control flow, read each one', control)):
        print(f'{title}: {len(found)}')
        for file, line in found:
            print(f'  {file}: {line}')
    return 1 if missing else 0


if __name__ == '__main__':
    sys.exit(main())
