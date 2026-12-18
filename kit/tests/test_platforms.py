import ast
import importlib.util
import os

import pytest
import redirect
from platforms import NAME, current

FOLDER = os.path.dirname(importlib.util.find_spec('platforms').origin)
SYSTEMS = ('windows', 'macos', 'linux')


def public_names(system):
    with open(os.path.join(FOLDER, system + '.py'), encoding='utf-8') as f:
        tree = ast.parse(f.read())
    out = {}
    for n in tree.body:
        if isinstance(n, ast.FunctionDef):
            out[n.name] = len(n.args.args)
        elif isinstance(n, ast.Assign):
            for target in getattr(n.targets[0], 'elts', n.targets):
                out[target.id] = None
    return out


def listed_names():
    """What __init__.py says every system has."""
    import platforms
    lines = [line.strip().split('  ')[0].split(' ->')[0] for line in platforms.__doc__.splitlines() if line.startswith('    ')][2:]
    return {line.split('(')[0] for line in lines if line.split('(')[0].replace('_', '').isalpha()}


@pytest.mark.parametrize('system', SYSTEMS)
def test_every_system_has_the_same_functions(system):
    here, first = public_names(system), public_names('windows')
    wanted = listed_names()
    assert len(wanted) >= 12 and wanted <= set(here)
    for name in wanted:
        if here[name] is not None and first[name] is not None:
            assert here[name] == first[name], f'{name} takes different arguments'


def test_no_other_file_asks_which_system_it_is_on():
    root = os.path.dirname(os.path.dirname(FOLDER))
    for folder in ('setup', 'tools', 'starters'):
        for here, _, names in os.walk(os.path.join(root, folder)):
            for n in names:
                if n.endswith('.py') and os.path.basename(here) != 'platforms':
                    with open(os.path.join(here, n), encoding='utf-8') as f:
                        assert not {'sys.platform', 'os.name', 'platform.system'} & set(f.read().replace('(', ' ').split()), n


def test_this_system_answers():
    assert NAME in SYSTEMS and os.path.isfile(current.HOSTS_FILE)
    assert isinstance(current.is_admin(), bool)
    assert all(isinstance(p, str) for p in current.steam_roots() + current.game_folders())


HOSTS = '127.0.0.1 localhost\n# a comment\n'


def test_the_redirect_can_be_undone_exactly():
    on = redirect.with_block(HOSTS, ['a.example.com', 'b.example.com'])
    assert '127.0.0.1 a.example.com\n127.0.0.1 b.example.com\n' in on
    assert redirect.without_block(on) == HOSTS + '\n' or redirect.without_block(on) == HOSTS
    assert redirect.with_block(on, ['a.example.com']).count(redirect.BEGIN) == 1


def test_another_projects_redirect_is_left_alone():
    other = '# BEGIN custom-server other-game\n127.0.0.1 x.example.com\n# END custom-server other-game\n'
    on = redirect.with_block(HOSTS + other, ['a.example.com'])
    assert other in on and other in redirect.without_block(on)
