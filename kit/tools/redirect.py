"""Send the game's server names to this computer instead, or undo it.

    python kit/tools/redirect.py show
    python kit/tools/redirect.py apply      as administrator
    python kit/tools/redirect.py undo       as administrator

Uses kit/config/project.json "redirect_hosts". Two changes, both undone by "undo": a marked block in the hosts file, and trust for this project's own
certificate authority, which can only vouch for those names. Other projects' changes are left alone.
"""
import hashlib
import os
import re
import shutil
import socket
import ssl
import sys

import project
from platforms import current

CERTIFICATE = os.path.join(project.ROOT, 'local', 'certs', 'ca.pem')
BEGIN, END = f'# BEGIN custom-server {project.identity()}', f'# END custom-server {project.identity()}'
BLOCK = re.compile(rf'\n?{re.escape(BEGIN)}\n.*?{re.escape(END)}\n', re.S)
HERE = '127.0.0.1'


def without_block(text):
    return BLOCK.sub('', text)


def with_block(text, names):
    lines = ''.join(f'{HERE} {n}\n' for n in names)
    return without_block(text).rstrip('\n') + f'\n\n{BEGIN}\n{lines}{END}\n'


def host_names():
    names = project.load().get('redirect_hosts') or []
    for n in names:
        if not re.fullmatch(r'[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+', n):
            sys.exit(f'kit/config/project.json "redirect_hosts" has something that is not a server name: {n}')
    return names


def read_hosts():
    with open(current.HOSTS_FILE, encoding='utf-8', errors='surrogateescape') as f:
        return f.read()


def write_hosts(text):
    shutil.copy(current.HOSTS_FILE, f'{current.HOSTS_FILE}.{project.identity()}-backup')
    with open(current.HOSTS_FILE, 'w', encoding='utf-8', errors='surrogateescape') as f:
        f.write(text)


def fingerprint(path):
    with open(path, encoding='ascii') as f:
        return hashlib.sha1(ssl.PEM_cert_to_DER_cert(f.read())).hexdigest()


def set_trust(wanted):
    """Trust the current certificate, or none. What was trusted is remembered, so it can be removed after a new one is made."""
    local = project.load_local()
    old, new = local.get('trusted_certificate'), fingerprint(CERTIFICATE) if wanted else None
    if old == new:
        return
    if old:
        current.untrust(old, project.identity())
    if new:
        current.trust(CERTIFICATE, project.identity())
    project.save_local({**local, 'trusted_certificate': new})


def reaches(name):
    try:
        return socket.gethostbyname(name)
    except OSError:
        return 'nothing'


def report(names):
    for n in names:
        print(f'  {n} -> {reaches(n)}')


def apply(names):
    if not names:
        sys.exit('kit/config/project.json "redirect_hosts" is empty: list the game\'s server names there first')
    write_hosts(with_block(read_hosts(), names))
    if os.path.isfile(CERTIFICATE):
        set_trust(True)
    else:
        print('There is no certificate yet. If the game uses HTTPS: python kit/tools/make_cert.py, then this again')
    current.flush_dns()
    report(names)
    missed = [n for n in names if reaches(n) != HERE]       # read it back rather than assume
    if missed:
        sys.exit(f"NOT redirected: {', '.join(missed)}")


def undo(names):
    write_hosts(without_block(read_hosts()))
    set_trust(False)
    current.flush_dns()
    report(names)


def main():
    command = sys.argv[1] if len(sys.argv) == 2 else ''
    if command not in ('show', 'apply', 'undo'):
        sys.exit(__doc__)
    names = host_names()
    if command == 'show':
        print('The redirect is ' + ('ON' if BEGIN + '\n' in read_hosts() else 'OFF'))
        report(names)
        return
    if not current.is_admin():
        sys.exit(f'this changes system settings: run it {current.ELEVATED}')
    (apply if command == 'apply' else undo)(names)


if __name__ == '__main__':
    main()
