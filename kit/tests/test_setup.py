import io
import json
import re
import tarfile
import types
import urllib.error
import zipfile

import detect
import fetch
import find_games
import main
import pytest

CATALOG = fetch.load_catalog()


def test_catalog_is_well_formed():
    ids = [t['id'] for t in CATALOG]
    assert len(ids) == len(set(ids))
    known = {'core'} | {e['id'] for e in detect.load_rules()['engines']}
    for t in CATALOG:
        assert t['why'] and (t.get('asset') and t['repo'] or t.get('package') or t.get('pip'))
        assert {f.split('/')[0] for f in t['for']} <= known
        patterns = t.get('asset', {})
        for where, pattern in ({'any': patterns} if isinstance(patterns, str) else patterns).items():
            re.compile(pattern)
            assert re.fullmatch(r'any|(windows|macos|linux)(-(x64|arm64))?', where)
        assert set(t.get('package', {})) <= {'winget', 'brew', 'apt', 'dnf', 'pacman'}


def test_tools_depend_on_engine_and_variant():
    def ids(engine, variant):
        return {t['id'] for group in fetch.wanted(CATALOG, engine, variant) for t in group}
    assert 'ghidra' in ids('native', None)
    assert 'cpp2il' in ids('unity', 'il2cpp') and 'cpp2il' not in ids('unity', 'mono')
    assert 'fmodel' in ids('unreal', None) and 'fmodel' not in ids('godot', None)


@pytest.mark.parametrize('system, arch, source', [('windows', 'arm64', 'github'), ('linux', 'x64', 'github'), ('linux', 'arm64', 'package'), ('macos', 'x64', None)])
def test_each_system_gets_its_own_source(monkeypatch, system, arch, source):
    monkeypatch.setattr(fetch, 'SYSTEM', system)
    monkeypatch.setattr(fetch, 'ARCH', arch)
    monkeypatch.setattr(fetch, 'manager', lambda: 'apt-get' if system == 'linux' else None)
    tool = {'id': 'x', 'for': ['core'], 'asset': {'windows': 'w', 'linux-x64': 'l'}, 'package': {'apt': 'p'}}
    assert fetch.source(tool) == source
    assert [len(group) for group in fetch.wanted([tool], 'native', None)] == ([1, 0, 0] if source else [0, 0, 1])


def test_a_game_is_found_by_name():
    games = [('Star Ship', 'a'), ('Star Ship 2: Online', 'b'), ('Other', 'c')]
    assert find_games.matching('starship', games) == [('Star Ship', 'a')]
    assert find_games.matching('ship online', games) == [('Star Ship 2: Online', 'b')]
    assert len(find_games.matching('star', games)) == 2
    assert find_games.matching('missing', games) == [] == find_games.matching('!', games)


def test_one_project_is_one_game(monkeypatch):
    monkeypatch.setattr(main.project, 'load', lambda: {'title': 'A', 'exe': 'bin/a.exe'})
    args = types.SimpleNamespace(switch_game=False)
    main.one_game_only({'exe': 'elsewhere/a.exe'}, args)
    with pytest.raises(SystemExit):
        main.one_game_only({'exe': 'b.exe'}, args)


def release(tag, names, prerelease=False):
    return {'tag_name': tag, 'draft': False, 'prerelease': prerelease, 'assets': [{'name': n} for n in names]}


def test_pick_asset_skips_prereleases_unless_wanted():
    releases = [release('2', ['a.zip'], True), release('1', ['a.zip'])]
    tool = {'asset': r'\.zip$', 'repo': 'x/y'}
    assert fetch.pick_asset(releases, tool)[0]['tag_name'] == '1'
    assert fetch.pick_asset(releases, {**tool, 'prerelease': True})[0]['tag_name'] == '2'
    with pytest.raises(fetch.ToolError):
        fetch.pick_asset(releases, {**tool, 'asset': 'nothing'})


def test_a_busy_github_is_retried(monkeypatch):
    answers = [urllib.error.HTTPError('u', 504, 'busy', None, None), 'ok']

    def urlopen(request, timeout):
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer
    monkeypatch.setattr(fetch.urllib.request, 'urlopen', urlopen)
    monkeypatch.setattr(fetch.time, 'sleep', lambda s: None)
    assert fetch.open_url('https://example.invalid/') == 'ok'


def make_zip(path, names):
    with zipfile.ZipFile(path, 'w') as z:
        for n in names:
            z.writestr(n, 'x')


def test_unpack_drops_a_single_top_folder(tmp_path):
    make_zip(tmp_path / 'a.zip', ['tool_1.0/bin/run.exe', 'tool_1.0/readme'])
    fetch.unpack(tmp_path / 'a.zip', 'a.zip', str(tmp_path / 'one'))
    assert (tmp_path / 'one' / 'bin' / 'run.exe').exists()
    make_zip(tmp_path / 'b.zip', ['run.exe', 'readme'])
    fetch.unpack(tmp_path / 'b.zip', 'b.zip', str(tmp_path / 'two'))
    assert (tmp_path / 'two' / 'run.exe').exists()


def test_unpack_reads_tar_files(tmp_path):
    (tmp_path / 'run').write_text('x')
    with tarfile.open(tmp_path / 'a.tar.xz', 'w:xz') as t:
        t.add(tmp_path / 'run', 'tool/run')
    fetch.unpack(tmp_path / 'a.tar.xz', 'a.tar.xz', str(tmp_path / 'out'))
    assert (tmp_path / 'out' / 'run').exists()


def test_an_archive_cannot_write_outside_its_folder(tmp_path):
    make_zip(tmp_path / 'bad.zip', ['../evil.txt'])
    with pytest.raises(fetch.ToolError):
        fetch.unpack(tmp_path / 'bad.zip', 'bad.zip', str(tmp_path / 'out'))


@pytest.mark.parametrize('size, digest', [(99, None), (4, 'sha256:' + '0' * 64)])
def test_a_bad_download_is_refused(tmp_path, monkeypatch, size, digest):
    monkeypatch.setattr(fetch, 'open_url', lambda url: io.BytesIO(b'data'))
    with pytest.raises(fetch.ToolError):
        fetch.download({'browser_download_url': 'x', 'size': size, 'digest': digest}, tmp_path / 'f')


def test_game_folder_accepts_quotes_and_files(tmp_path):
    (tmp_path / 'game.exe').write_bytes(b'x')
    assert main.game_folder(f'"{tmp_path}"') == str(tmp_path)
    assert main.game_folder(str(tmp_path / 'game.exe')) == str(tmp_path)
    assert main.game_folder('') is None and main.game_folder(str(tmp_path / 'missing')) is None


def test_steam_games_are_found(tmp_path):
    apps = tmp_path / 'steamapps'
    (apps / 'common' / 'A Game').mkdir(parents=True)
    escaped = str(tmp_path).replace('\\', '\\\\')
    (apps / 'libraryfolders.vdf').write_text(f'"libraryfolders" {{ "0" {{ "path" "{escaped}" }} }}')
    (apps / 'appmanifest_1.acf').write_text('"name" "A Game"\n"installdir" "A Game"')
    assert find_games.steam_games(str(tmp_path)) == [('A Game', str(apps / 'common' / 'A Game'))]


def test_claude_is_pointed_at_the_engine(tmp_path, monkeypatch):
    with open(f'{fetch.ROOT}/CLAUDE.md', encoding='utf-8') as f:
        (tmp_path / 'CLAUDE.md').write_text(f.read(), encoding='utf-8')
    monkeypatch.setattr(main, 'ROOT', str(tmp_path))
    for doc in ('unity.md', 'unreal.md'):       # twice: setup can be run again
        main.point_claude_at_engine(doc)
        text = (tmp_path / 'CLAUDE.md').read_text(encoding='utf-8')
        assert re.findall(r'^@docs/engines/(.+)$', text, re.M) == [doc]


def test_project_file_is_valid():
    with open(main.project.PROJECT, encoding='utf-8') as f:
        assert {'service', 'redirect_hosts'} <= set(json.load(f))
