"""The bank of questions for the owner. A question is never asked while work is waiting on it: it is banked here with the default that was
taken, work carries on with the default, and the whole bank goes at the end of the report (.claude/rules/unattended.md).

    python kit/tools/questions.py add "the question" --default "what was assumed" [--affects "what depends on it"] [--undo "how to overturn it"]
    python kit/tools/questions.py list             numbered: put this at the end of every report
    python kit/tools/questions.py done N           the owner answered number N: take it out (record a direction with decision.py first)

The bank is the section "Open questions for the owner" of notes/RESUME.md, so it survives a restart. What only the owner can do (a command that
needs an administrator, an install) is banked the same way: the question is whether to, the default is "not done", and --undo holds the command.
"""
import argparse
import os
import re
import sys

import project

HEADING = '## Open questions for the owner'
EMPTY = 'None.'


def resume_file():
    return os.path.join(project.ROOT, 'notes', 'RESUME.md')


def read():
    with open(resume_file(), encoding='utf-8', newline='') as f:
        return f.read()


def write(text):
    with open(resume_file(), 'w', encoding='utf-8', newline='') as f:
        f.write(text)


def span(text):
    """(where the section's body starts, where it ends). Stops with a message when the heading is not there."""
    start = text.find(HEADING)
    if start < 0:
        sys.exit(f'notes/RESUME.md has no "{HEADING[3:]}" section to bank questions in')
    begin = text.index('\n', start) + 1
    nxt = re.search(r'^## ', text[begin:], re.M)
    return begin, begin + nxt.start() if nxt else len(text)


def items(text=None):
    """The banked questions, as the bullets of the section."""
    text = read() if text is None else text
    begin, end = span(text)
    return [line[2:].strip() for line in text[begin:end].splitlines() if line.startswith('- ')]


def count():
    try:
        return len(items())
    except (OSError, SystemExit):
        return 0


def entry(question, default, affects, undo):
    parts = [question.strip(), f'Default taken: {default.strip()}.']
    parts += [f'Affects: {affects.strip()}.'] if affects else []
    parts += [f'To overturn: {undo.strip()}.'] if undo else []
    return ' '.join(parts)


def rebuild(text, bullets):
    """The text with the section holding exactly these bullets. Anything else somebody wrote there is kept; "None." goes when there is a question."""
    begin, end = span(text)
    prose = [line for line in text[begin:end].splitlines() if line.strip() and not line.startswith('- ') and line.strip() != EMPTY]
    body = '\n'.join([*prose, *[f'- {b}' for b in bullets]] or [EMPTY])
    return text[:begin] + '\n' + body + '\n' + ('\n' if end < len(text) else '') + text[end:]


def add(question, default, affects=None, undo=None):
    if not default or not default.strip():
        sys.exit('a banked question needs the default that was taken, so that nothing waits for the answer: --default "..."')
    bullets = items() + [entry(question, default, affects, undo)]
    write(rebuild(read(), bullets))
    return len(bullets)


def done(number):
    bullets = items()
    if not 1 <= number <= len(bullets):
        sys.exit(f'there is no question {number}: there are {len(bullets)}')
    removed = bullets.pop(number - 1)
    write(rebuild(read(), bullets))
    return removed


def listing():
    bullets = items()
    return '\n'.join(f'{i}. {b}' for i, b in enumerate(bullets, 1)) if bullets else 'no open questions'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='command', required=True)
    p = sub.add_parser('add')
    p.add_argument('question')
    p.add_argument('--default', required=True)
    p.add_argument('--affects')
    p.add_argument('--undo')
    sub.add_parser('list')
    sub.add_parser('done').add_argument('number', type=int)
    args = ap.parse_args()
    if args.command == 'add':
        print(f'banked as number {add(args.question, args.default, args.affects, args.undo)}')
    elif args.command == 'done':
        print(f'removed: {done(args.number)}')
    else:
        print(listing())


if __name__ == '__main__':
    main()
