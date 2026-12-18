"""Decisions: why one thing was chosen over another. One file each in notes/decisions/, so that several agents can add them at once.

    python kit/tools/decision.py list [word]                        every decision, oldest first; or those that mention a word
    python kit/tools/decision.py new "Short title"                  start one; then fill in its headings
    python kit/tools/decision.py new "Short title" --supersedes 2030-01-31-old-title
"""
import argparse
import datetime
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FOLDER = os.path.join(ROOT, 'notes', 'decisions')

ENTRY = """# {title}

Date: {date}
Status: active

## Decision
{decision}
## Why (and what was rejected)
<!-- Label each claim MEASURED, DECOMPILED or INFERRED, and say from what (docs/evidence.md). -->
{why}
## Consequence
"""


def read(file):
    with open(os.path.join(FOLDER, file), encoding='utf-8') as f:
        return f.read()


def write(file, text, mode):
    with open(os.path.join(FOLDER, file), mode, encoding='utf-8', newline='\n') as f:
        f.write(text)


def file_name(title, date):
    return f"{date}-{re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:60].strip('-')}.md"


def new(title, supersedes, decision='', why=''):
    date = datetime.date.today().isoformat()
    file = file_name(title, date)
    if os.path.exists(os.path.join(FOLDER, file)):
        sys.exit(f'notes/decisions/{file} already exists')
    if supersedes:
        mark_superseded(supersedes.removesuffix('.md') + '.md', file)
    write(file, ENTRY.format(title=title, date=date, decision=decision and f'\n{decision}\n', why=why and f'\n{why}\n'), 'x')
    print(f'notes/decisions/{file}')


def mark_superseded(old, by):
    if not os.path.isfile(os.path.join(FOLDER, old)):
        sys.exit(f'there is no notes/decisions/{old}')
    text = read(old)
    if text.count('Status: active') != 1:
        sys.exit(f'notes/decisions/{old} is not an active decision')
    write(old, text.replace('Status: active', f'Status: superseded by {by}'), 'w')


def show(word):
    for file in sorted(f for f in os.listdir(FOLDER) if f.endswith('.md')):
        text = read(file)
        if word.lower() in text.lower():
            title = re.search(r'^# (.*)', text, re.M)
            status = re.search(r'^Status: (.*)', text, re.M)
            print(f"{file.removesuffix('.md')}: {title.group(1) if title else '(no title)'} [{status.group(1) if status else 'no status'}]")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='command', required=True)
    p = sub.add_parser('list')
    p.add_argument('word', nargs='?', default='')
    p = sub.add_parser('new')
    p.add_argument('title')
    p.add_argument('--supersedes', metavar='NAME')
    args = ap.parse_args()
    if args.command == 'list':
        show(args.word)
    else:
        new(args.title, args.supersedes)


if __name__ == '__main__':
    main()
