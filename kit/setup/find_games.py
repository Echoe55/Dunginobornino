"""Find games installed on this computer, so nobody has to type a path. Looks only where games are normally installed."""
import glob
import os
import re

from platforms import current

NOT_GAMES = re.compile(r'redistributable|^proton|steamworks|steam linux runtime', re.I)


def vdf_values(text, key):
    return [v.replace('\\\\', '\\') for v in re.findall(rf'"{key}"\s+"([^"]*)"', text)]


def read_text(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        return f.read()


def steam_games(root):
    out = []
    try:
        libraries = vdf_values(read_text(os.path.join(root, 'steamapps', 'libraryfolders.vdf')), 'path')
    except OSError:
        return out
    for library in libraries:
        for manifest in glob.glob(os.path.join(glob.escape(library), 'steamapps', 'appmanifest_*.acf')):
            text = read_text(manifest)
            name, folder = vdf_values(text, 'name'), vdf_values(text, 'installdir')
            if name and folder:
                out.append((name[0], os.path.join(library, 'steamapps', 'common', folder[0])))
    return out


def tidy(found):
    """[(name, folder)], sorted by name; only folders that really exist, each once."""
    games = {}
    for name, path in found:
        if os.path.isdir(path) and not NOT_GAMES.search(name):
            games.setdefault(os.path.realpath(path), name)
    return sorted(((n, p) for p, n in games.items()), key=lambda g: g[0].lower())


def installed_games():
    """Everything the launchers know about."""
    return tidy([g for root in current.steam_roots() for g in steam_games(root)] + current.other_games())


def loose_folders():
    """Folders that sit where games without a launcher are usually put."""
    out = []
    for folder in current.game_folders():
        try:
            out += [(e.name.removesuffix('.app'), e.path) for e in os.scandir(folder) if e.is_dir()]
        except OSError:
            continue
    return out


def letters(name):
    return re.sub(r'[\W_]+', '', name.lower())


def matching(wanted, games):
    """The games with exactly that name, or else those whose name contains every word of it."""
    exact = [g for g in games if letters(g[0]) == letters(wanted)]
    words = [letters(w) for w in wanted.split() if letters(w)]
    return exact or [g for g in games if words and all(w in letters(g[0]) for w in words)]


def search(wanted):
    """[(name, folder)] that fit a name. The launchers are asked first."""
    return matching(wanted, installed_games()) or matching(wanted, tidy(loose_folders()))
