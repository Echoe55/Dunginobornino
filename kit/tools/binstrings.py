"""Find text in a binary, in ASCII and UTF-16 both. Use this instead of 'strings' or 'grep -a'.

    python kit/tools/binstrings.py <file> --find "some text" [--control "text known to be in there"]
    python kit/tools/binstrings.py <file> --grep REGEX [--near N] [--min 6]

Why both encodings: a Windows program (on any system) stores much of its text as UTF-16, and an ASCII search finds none of it. Nothing found then looks
exactly like "it is not in there". --control guards against that: if the control is not found either, the search itself is broken and
this exits 2 without giving an answer.

--near N also prints the N strings either side, which is often the useful part: related names are usually stored next to each other.

Exit code: 0 found, 1 not found, 2 the search could not be trusted.
"""
import argparse
import mmap
import os
import re
import sys

ENCODINGS = (('ascii', 'latin1'), ('utf16', 'utf-16-le'))


def find(data, text):
    """[(offset, encoding)] of every exact occurrence."""
    out = []
    for label, codec in ENCODINGS:
        needle = text.encode(codec)
        at = data.find(needle)
        while at >= 0:
            out.append((at, label))
            at = data.find(needle, at + 1)
    return sorted(out)


def strings(data, minimum):
    """[(offset, encoding, text)] of every printable run, in file order."""
    n = b'%d' % minimum
    patterns = (('ascii', rb'[\x20-\x7e\t]{' + n + rb',}', 'latin1'), ('utf16', rb'(?:[\x20-\x7e\t]\x00){' + n + rb',}', 'utf-16-le'))
    out = [(m.start(), label, m.group().decode(codec)) for label, p, codec in patterns for m in re.finditer(p, data)]
    return sorted(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file')
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument('--find')
    what.add_argument('--grep')
    ap.add_argument('--control')
    ap.add_argument('--near', type=int, default=0)
    ap.add_argument('--min', type=int, default=6)
    args = ap.parse_args()
    if not os.path.isfile(args.file) or os.path.getsize(args.file) == 0:
        print(f'cannot search: {args.file} is missing or empty')
        return 2
    with open(args.file, 'rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        if data[:20] == b'version https://git-':
            print('cannot search: this is a git-lfs pointer, not the real file')
            return 2
        if args.control and not find(data, args.control):
            print(f'CANNOT TRUST THIS SEARCH: the control text {args.control!r} was not found either')
            return 2
        if args.find:
            hits = find(data, args.find)
            for at, enc in hits:
                print(f'{at:#012x}  {enc}')
            print(f'{len(hits)} found in ascii + utf16')
            return 0 if hits else 1
        runs = strings(data, args.min)
        matched = [i for i, (_, _, t) in enumerate(runs) if re.search(args.grep, t, re.I)]
        shown = sorted({j for i in matched for j in range(max(0, i - args.near), min(len(runs), i + args.near + 1))})
        for j in shown:
            at, enc, text = runs[j]
            print(f"{'>' if j in set(matched) else ' '} {at:#012x}  {enc}  {text}")
        print(f'{len(matched)} of {len(runs)} strings match')
        return 0 if matched else 1


if __name__ == '__main__':
    sys.exit(main())
