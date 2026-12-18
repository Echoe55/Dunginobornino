"""What a shell command deletes and what it writes, read from its text. guard.py asks whether those places are the game's.

Naming a folder in a command is not touching it: reading it, copying out of it and searching it are all fine, and a guard that asks about them
stops long jobs for nothing. So this looks at where each command PUTS things (a redirect, the last argument of cp, the -d of unzip) and at what
each delete command is given, not at every word of the line. It reads text, so it catches mistakes and not disguises.

    deletes, writes, scripts = analyse(command, cwd)

deletes and writes are lists of (path as written, folder it was relative to). scripts is the text of here-documents, which are code and not commands.
"""
import os
import posixpath
import re

HEREDOC = re.compile(r'(<<-?\s*[\'"]?(\w+)[\'"]?[^\n]*)\n(.*?)\n[ \t]*\2[ \t]*(?=\n|$)', re.S)
HERE_STRING = re.compile(r'(@([\'"]))\n(.*?)\n\2@', re.S)
SEGMENT_BREAK = re.compile(r'&&|\|\||[;|\n]')
WORD = re.compile(r'(?:"[^"]*"|\'[^\']*\'|[^\s"\'])+')
REDIRECT = re.compile(r'(?<![0-9&=<>-])>{1,2}\s*(?!&|/dev/null|\$null)((?:"[^"]*"|\'[^\']*\'|[^\s"\'<>;&|])+)')
SWITCH = re.compile(r'^/[a-z?]{1,8}(:\S*)?$', re.I)
ABSOLUTE = re.compile(r'^([a-z]:)?[\\/]|^[a-z]:', re.I)

WRAPPERS = {'sudo', 'env', 'time', 'nohup', 'command', 'exec', 'call'}
SHELLS = {'bash', 'sh', 'zsh', 'dash', 'cmd', 'powershell', 'pwsh'}
SHELL_FLAGS = ('-c', '/c', '/k', '-command', '-commandwithargs')
CHANGE_DIRECTORY = {'cd', 'chdir', 'pushd', 'set-location', 'sl'}

DELETERS = {'rm', 'rmdir', 'unlink', 'shred', 'del', 'erase', 'rd', 'ri', 'remove-item'}
ROBOCOPY_REMOVES = {'/mir', '/purge', '/mov', '/move'}
CHANGES_EVERY_PATH = {'mv', 'move', 'move-item', 'ren', 'rename', 'rename-item', 'ln', 'mklink', 'touch', 'truncate', 'patch', 'chmod', 'chown', 'chgrp',
                      'icacls', 'attrib', 'new-item', 'set-content', 'add-content', 'clear-content', 'out-file', 'tee', 'mkdir', 'md'}
COPIES_TO_LAST_PATH = {'cp', 'copy', 'xcopy', 'rsync', 'install', 'copy-item', 'scp'}
TARGET_OPTIONS = ('-t', '--target-directory', '-destination', '-destinationpath')
EXTRACTORS = {'unzip': ('-d',), 'tar': ('-C', '--directory'), '7z': ('-o',), '7za': ('-o',), '7zr': ('-o',), 'expand-archive': ('-destinationpath', '-dest')}
ARCHIVE_MAKERS = {'a', 'u', 'd', 'rn'}


def split_heredocs(command):
    """(the command without the bodies of its here-documents, the bodies). A body is code that is only written, not run as commands."""
    bodies = []

    def cut(match):
        bodies.append(match.group(3))
        return match.group(1)
    return HERE_STRING.sub(cut, HEREDOC.sub(cut, command)), bodies


def segments(text):
    return [s.strip() for s in SEGMENT_BREAK.split(text) if s.strip()]


def unquote(word):
    """One level of quotes off a word that is wholly quoted (so a bash -c string keeps the quotes inside it), all of them off otherwise."""
    if len(word) > 1 and word[0] == word[-1] and word[0] in '"\'':
        return word[1:-1]
    return word.replace('"', '').replace("'", '')


def words(segment):
    return [unquote(w) for w in WORD.findall(segment)]


def joined(args):
    """Words back into a command line, quoting those that hold a space."""
    return ' '.join(f'"{a}"' if re.search(r'\s', a) else a for a in args)


def name_of(word):
    return re.sub(r'\.(exe|cmd|bat)$', '', word.replace('\\', '/').rsplit('/', 1)[-1].lower())


def verb_and_args(ws):
    """The command word, after sudo, env and variable assignments, and the words that follow it."""
    i = 0
    while i < len(ws) and (name_of(ws[i]) in WRAPPERS or re.match(r'\w+=', ws[i])):
        i += 1
    return (name_of(ws[i]), ws[i + 1:]) if i < len(ws) else ('', [])


def is_option(word):
    return word.startswith('-') or bool(SWITCH.match(word))


def paths_in(args):
    return [a for a in args if a and not is_option(a)]


def option_values(args, names):
    """The words given to any of these options: -d X, --directory=X, -DestinationPath:X, -oX."""
    found = []
    for i, arg in enumerate(args):
        for name in names:
            if arg.lower() == name.lower() and i + 1 < len(args):
                found.append(args[i + 1])
            elif name == '-o' and arg.startswith('-o') and len(arg) > 2:
                found.append(arg[2:])
            elif re.match(re.escape(name) + r'[=:].', arg, re.I):
                found.append(arg[len(name) + 1:])
    return found


def moved(cwd, verb, args):
    """The folder after a cd, so that a relative path later in the line is read against the right one."""
    if verb not in CHANGE_DIRECTORY or not paths_in(args):
        return cwd
    to = os.path.expanduser(paths_in(args)[0]).replace('\\', '/')
    return to if ABSOLUTE.match(to) else posixpath.join(cwd.replace('\\', '/'), to)


def inner_commands(verb, args):
    """Command lines hidden inside this one: bash -c "...", xargs rm, find -exec rm."""
    lowered = [a.lower() for a in args]
    if verb in SHELLS:
        starts = [i for i, a in enumerate(lowered) if a in SHELL_FLAGS]
        rest = args[starts[0] + 1:] if starts else []
        return [rest[0] if len(rest) == 1 else joined(rest)] if rest else []
    if verb == 'xargs':
        rest = [a for a in args if not a.startswith('-')]
        return [joined(rest)] if rest else []
    if verb == 'find' and any(a in ('-exec', '-execdir', '-ok') for a in lowered):
        start = next(i for i, a in enumerate(lowered) if a in ('-exec', '-execdir', '-ok'))
        return [joined(a for a in args[start + 1:] if a not in (';', '+', '\\;'))]
    return []


def commands(text, cwd, depth=0):
    """(verb, args, the folder it runs in, its own text) for every command in the line, hidden ones included."""
    for segment in segments(text):
        verb, args = verb_and_args(words(segment))
        yield verb, args, cwd, segment
        for inner in inner_commands(verb, args) if depth < 3 else []:
            yield from commands(inner, cwd, depth + 1)
        cwd = moved(cwd, verb, args)


def deleted_by(verb, args):
    if verb in DELETERS:
        return paths_in(args)
    if verb == 'find' and '-delete' in args:
        return paths_in(args[:1]) or ['.']
    if verb == 'robocopy' and ROBOCOPY_REMOVES & {a.lower() for a in args}:
        return paths_in(args)[:2]
    return []


def extracted_to(verb, args):
    """Where an unpacking tool puts what it unpacks: its destination option, else the folder it runs in."""
    if verb == 'tar' and not re.match(r'^-?[a-zA-Z]*x', args[0] if args else '') and '--extract' not in args:
        return option_values(args, ('-f', '--file')) or paths_in(args)[:1]            # making an archive: the archive is what gets written
    if verb.startswith('7z') and args and args[0] in ARCHIVE_MAKERS:
        return paths_in(args[1:2])
    return option_values(args, EXTRACTORS[verb]) or ['.']


def written_by(verb, args):
    paths = paths_in(args)
    if verb in CHANGES_EVERY_PATH or verb == 'sed' and any(re.match(r'-[a-zA-Z]*i|--in-place', a) for a in args):
        return paths
    if verb in COPIES_TO_LAST_PATH:
        return option_values(args, TARGET_OPTIONS) or paths[-1:]
    if verb == 'robocopy':
        return paths[1:2]
    if verb == 'zip':
        return paths[:1]
    if verb == 'dd':
        return [a[3:] for a in args if a.startswith('of=')]
    return extracted_to(verb, args) if verb in EXTRACTORS else []


def analyse(command, cwd):
    """(deletes, writes, scripts), see the top of this file."""
    shell_part, scripts = split_heredocs(command)
    deletes, writes = [], []
    for verb, args, here, segment in commands(shell_part, cwd):
        deletes += [(p, here) for p in deleted_by(verb, args)]
        writes += [(p, here) for p in written_by(verb, args)]
        writes += [(unquote(m.group(1)), here) for m in REDIRECT.finditer(segment)]
    return deletes, writes, scripts
