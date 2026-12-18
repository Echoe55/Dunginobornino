"""Install the tools listed in catalog.json. Downloads go to local/tools/<id>/ and are never committed.

A tool that fails never stops the others; every result is reported at the end.
"""
import collections
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

from platforms import ARCH, NAME as SYSTEM

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOLS = os.path.join(ROOT, 'local', 'tools')
RECORD = os.path.join(TOOLS, 'installed.json')
USER_AGENT = 'custom-server-setup'
ATTEMPTS = 4                # GitHub answers 502 / 504 now and then
WINGET_NOTHING_TO_DO = {0x8A15002B, 0x8A150061}     # no newer version / already installed

MANAGERS = {            # tried in this order
    'winget': ['winget', 'install', '-e', '--accept-package-agreements', '--accept-source-agreements', '--disable-interactivity', '--id'],
    'brew': ['brew', 'install'],
    'apt-get': ['apt-get', 'install', '-y'],
    'dnf': ['dnf', 'install', '-y'],
    'pacman': ['pacman', '-S', '--noconfirm', '--needed'],
}
NEED_ROOT = ('apt-get', 'dnf', 'pacman')

# default = fetched unless declined, optional = only when asked for, unavailable = does not exist for this system
Tools = collections.namedtuple('Tools', 'default optional unavailable')


class ToolError(Exception):
    pass


def load_catalog():
    with open(os.path.join(ROOT, 'kit', 'setup', 'catalog.json'), encoding='utf-8') as f:
        return json.load(f)['tools']


def asset_pattern(tool):
    pattern = tool.get('asset')
    if isinstance(pattern, dict):
        return pattern.get(f'{SYSTEM}-{ARCH}') or pattern.get(SYSTEM)
    return pattern


def manager():
    return next((m for m in MANAGERS if shutil.which(m)), None)


def package_name(tool):
    return tool.get('package', {}).get({'apt-get': 'apt'}.get(manager(), manager()))


def source(tool):
    """Where this tool comes from on this computer: 'github', 'package', 'pip', or None when it cannot be had."""
    if asset_pattern(tool):
        return 'github'
    if package_name(tool):
        return 'package'
    return 'pip' if tool.get('pip') else None


def wanted(catalog, engine, variant):
    """The Tools for an engine, core ones first."""
    keys = {'core', engine, f'{engine}/{variant}'}
    mine = [t for t in catalog if keys & set(t['for']) and SYSTEM in t.get('systems', [SYSTEM])]
    here = [t for t in mine if source(t) or already_there(t)]
    return Tools([t for t in here if not t.get('optional')], [t for t in here if t.get('optional')], [t for t in mine if t not in here])


def read_record():
    try:
        with open(RECORD, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def write_record(record):
    os.makedirs(TOOLS, exist_ok=True)
    with open(RECORD, 'w', encoding='utf-8') as f:
        json.dump(record, f, indent=2)


def already_there(tool):
    """Where the tool already is, or None."""
    for p in tool.get('present', []):
        hit = next(iter(glob.glob(p)), None) if '/' in p else shutil.which(p)
        if hit:
            return os.path.normpath(hit)
    if tool['id'] not in read_record():
        return None
    if source(tool) == 'pip':
        return 'the project Python'
    folder = os.path.join(TOOLS, tool['id'])
    return folder if os.path.isdir(folder) and os.listdir(folder) else None


def open_url(url):
    headers = {'User-Agent': USER_AGENT}
    if os.environ.get('GITHUB_TOKEN') and url.startswith('https://api.github.com/'):
        headers['Authorization'] = 'Bearer ' + os.environ['GITHUB_TOKEN']
    request = urllib.request.Request(url, headers=headers)
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return urllib.request.urlopen(request, timeout=60)
        except urllib.error.HTTPError as e:
            if e.code < 500 or attempt == ATTEMPTS:
                raise
            time.sleep(2 ** attempt)


def find_release(tool):
    """(release, asset). The latest release first: the full list is a slow request that GitHub sometimes refuses."""
    api = f"https://api.github.com/repos/{tool['repo']}/releases"
    if not tool.get('prerelease'):
        try:
            with open_url(api + '/latest') as r:
                return pick_asset([json.load(r)], tool)
        except (ToolError, urllib.error.HTTPError):
            pass                            # nothing suitable in the latest one, so look further back
    with open_url(api + '?per_page=10') as r:
        return pick_asset(json.load(r), tool)


def pick_asset(releases, tool):
    """(release, asset) from the newest release that carries a matching file."""
    for rel in releases:
        if rel['draft'] or (rel['prerelease'] and not tool.get('prerelease')):
            continue
        for asset in rel['assets']:
            if re.search(asset_pattern(tool), asset['name']):
                return rel, asset
    raise ToolError(f"no recent release of {tool['repo']} has a file matching {asset_pattern(tool)}")


def show_progress(done, total):
    if sys.stdout.isatty():
        print(f'\r    {done / 1e6:.0f} of {total / 1e6:.0f} MB', end='', flush=True)


def download(asset, dest):
    """Save to dest; check the length, and the SHA-256 when GitHub publishes one. Returns the SHA-256."""
    sha, done, last = hashlib.sha256(), 0, 0.0
    with open_url(asset['browser_download_url']) as r, open(dest, 'wb') as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
            sha.update(chunk)
            done += len(chunk)
            if time.time() - last > 1:
                show_progress(done, asset['size'])
                last = time.time()
    if sys.stdout.isatty():
        print('\r' + ' ' * 40 + '\r', end='')
    if done != asset['size']:
        raise ToolError(f"the download was cut short: {done} of {asset['size']} bytes")
    if asset.get('digest') and asset['digest'] != 'sha256:' + sha.hexdigest():
        raise ToolError('the download does not match the checksum GitHub published')
    return sha.hexdigest()


def extract_zip(archive, folder):
    inside = os.path.realpath(folder) + os.sep
    with zipfile.ZipFile(archive) as z:
        for member in z.namelist():
            if not os.path.realpath(os.path.join(folder, member)).startswith(inside) and member.strip('/.'):
                raise ToolError(f'refusing an archive that writes outside its folder: {member}')
        z.extractall(folder)
        for member in z.infolist():             # Python's zip reader forgets which files are programs
            mode = member.external_attr >> 16 & 0o777
            if mode and not member.is_dir():
                os.chmod(os.path.join(folder, member.filename), mode | 0o600)


def unpack(archive, name, folder):
    """Put a download in its own new folder. An archive holding one single folder loses that layer."""
    if not name.endswith(('.zip', '.tar.gz', '.tar.xz')):
        os.makedirs(folder)
        shutil.copy(archive, os.path.join(folder, name))
        os.chmod(os.path.join(folder, name), 0o755)
        return
    staging = folder + '.unzip'
    if name.endswith('.zip'):
        extract_zip(archive, staging)
    else:
        with tarfile.open(archive) as t:
            t.extractall(staging, filter='data')        # 'data' refuses anything that would land outside the folder
    top = os.listdir(staging)
    single = os.path.join(staging, top[0]) if len(top) == 1 else ''
    shutil.move(single if os.path.isdir(single) else staging, folder)


def install_github(tool):
    release, asset = find_release(tool)
    print(f"    {asset['name']}  ({asset['size'] / 1e6:.0f} MB)")
    os.makedirs(TOOLS, exist_ok=True)
    folder = os.path.join(TOOLS, tool['id'])
    with tempfile.TemporaryDirectory(dir=TOOLS) as tmp:
        archive, fresh = os.path.join(tmp, 'download'), os.path.join(tmp, 'fresh')
        sha = download(asset, archive)
        unpack(archive, asset['name'], fresh)
        if os.path.isdir(folder):           # replaced only once the new copy is complete
            shutil.rmtree(folder)
        shutil.move(fresh, folder)
    return {'version': release['tag_name'], 'file': asset['name'], 'sha256': sha}


def package_command(tool):
    m = manager()
    prefix = ['sudo'] if m in NEED_ROOT and os.geteuid() else []
    return prefix + MANAGERS[m] + package_name(tool).split()


def install_package(tool):
    code = subprocess.run(package_command(tool)).returncode & 0xffffffff
    if code and code not in WINGET_NOTHING_TO_DO:
        raise ToolError(f'{manager()} failed with code {code:#x}')
    if tool.get('present') and not already_there(tool):      # an installer can report success and do nothing
        raise ToolError(f'{manager()} reported success but the program is not where it should be; try again in a new terminal')
    return {'version': manager(), 'file': package_name(tool)}


def install_pip(tool):
    if subprocess.run([sys.executable, '-m', 'pip', 'install', '--quiet', tool['pip']]).returncode:
        raise ToolError('pip failed')
    return {'version': 'pip', 'file': tool['pip']}


INSTALL = {'github': install_github, 'package': install_package, 'pip': install_pip}


def install(tool, update=False):
    """('ok' | 'already' | 'FAILED', detail)"""
    where = already_there(tool)
    if where and not update:
        return 'already', where
    try:
        entry = INSTALL[source(tool)](tool)
    except (ToolError, OSError, zipfile.BadZipFile, tarfile.TarError) as e:        # URLError is an OSError
        return 'FAILED', str(e)
    record = read_record()
    record[tool['id']] = entry
    write_record(record)
    return 'ok', entry['version']


def by_hand(tool):
    """What a person can do when the automatic install failed."""
    if tool.get('repo'):
        return f"https://github.com/{tool['repo']}/releases"
    return ' '.join(package_command(tool)) if source(tool) == 'package' else f"pip install {tool['pip']}"
