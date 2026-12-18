"""One zip of every log, to send with a bug report. Nothing is sent: the player gets a file and decides.

Passwords, login tokens and the player's account name are taken out of text. Anything else in a log stays, so show the player the zip.
"""
import datetime
import os
import zipfile

import scrub       # kit/tools/scrub.py: it has to be packed along with the launcher

TEXT = ('.log', '.txt', '.json', '.ndjson', '.xml', '.ini', '.cfg')
DUMPS = ('.dmp', '.mdmp')
DUMPS_KEPT = 1                          # the newest: each can be hundreds of megabytes
MOST_BYTES = 50 * 1024 * 1024           # of any one text file. The end is kept, as that is where the trouble is


def read_end(path):
    with open(path, 'rb') as f:
        size = f.seek(0, os.SEEK_END)
        f.seek(max(0, size - MOST_BYTES))
        return f.read().decode('utf-8', 'replace')


def find(sources):
    """([(file, name in the zip)], [what was skipped and why]) for [{"from": folder, "to": name}]."""
    files, dumps, notes = [], [], []
    for source in sources:
        if not os.path.isdir(source['from']):
            notes.append(f"there is no folder {source['from'] or '(not set)'} for the {source['to']} logs")
            continue
        for folder, _, names in os.walk(source['from']):
            for name in names:
                path = os.path.join(folder, name)
                inside = f"{source['to']}/{os.path.relpath(path, source['from'])}".replace('\\', '/')
                if name.lower().endswith(TEXT):
                    files.append((path, inside))
                elif name.lower().endswith(DUMPS):
                    dumps.append((path, inside))
    dumps.sort(key=lambda d: os.path.getmtime(d[0]), reverse=True)
    notes += [f'left out an older crash dump: {inside}' for _, inside in dumps[DUMPS_KEPT:]]
    return files + dumps[:DUMPS_KEPT], notes


def export(settings, commit, to):
    """Write the zip. Returns what could not be included, which is also listed inside."""
    files, notes = find(settings['logs'])
    with zipfile.ZipFile(to, 'w', zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
        for path, inside in files:
            try:
                if path.lower().endswith(DUMPS):
                    z.write(path, inside)
                else:
                    z.writestr(inside, scrub.clean(read_end(path)))
            except OSError as e:            # the game may be holding it; one file must not cost us the rest
                notes.append(f'could not read {inside}: {e.strerror}')
        about = [f"{settings['name']} {settings['version']} ({commit})", f'exported {datetime.datetime.now().astimezone().isoformat(timespec="seconds")}', '', *notes]
        z.writestr('EXPORT.txt', scrub.clean('\n'.join(about) + '\n'))
    return notes
