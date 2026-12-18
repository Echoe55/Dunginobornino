"""Claude Code asks before reading outside the project, so the game's own folders are listed for it (kit/tools/read_access.py)."""
import json
import types

import doctor
import pytest
import project
import read_access


@pytest.fixture
def machine(tmp_path, monkeypatch):
    """A pretend project, a pretend game folder and a pretend folder with the client's log, all in different places."""
    root = tmp_path / 'project'
    (root / 'local').mkdir(parents=True)
    game, log = tmp_path / 'My Game', tmp_path / 'logs of the game'
    game.mkdir()
    log.mkdir()
    monkeypatch.setattr(project, 'ROOT', str(root))
    monkeypatch.setattr(project, 'LOCAL', str(root / 'local' / 'settings.json'))
    monkeypatch.delenv('GAME_ROOT', raising=False)
    project.save_local({'game_root': str(game)})
    return types.SimpleNamespace(root=root, game=game, log=log, file=root / '.claude' / 'settings.local.json')


def listed(m):
    return json.loads(m.file.read_text(encoding='utf-8'))['permissions']['additionalDirectories']


def test_the_game_folder_becomes_readable_and_other_settings_are_kept(machine):
    machine.file.parent.mkdir()
    machine.file.write_text(json.dumps({'permissions': {'allow': ['Bash(ls)']}, 'model': 'x'}), encoding='utf-8')
    assert read_access.grant() == [str(machine.game)]
    settings = json.loads(machine.file.read_text(encoding='utf-8'))
    assert settings['permissions']['additionalDirectories'] == [str(machine.game)]
    assert settings['permissions']['allow'] == ['Bash(ls)'] and settings['model'] == 'x'


def test_running_it_again_adds_nothing(machine):
    read_access.grant()
    assert read_access.grant() == [] and listed(machine) == [str(machine.game)]


def test_the_clients_log_folder_is_added_with_add_and_is_then_protected_too(machine):
    read_access.grant()
    read_access.add(str(machine.log))
    assert listed(machine) == [str(machine.game), str(machine.log)]
    assert str(machine.log) in project.load_local()['client_dirs']
    read_access.add(str(machine.log))
    assert listed(machine) == [str(machine.game), str(machine.log)] and project.load_local()['client_dirs'] == [str(machine.log)]


def test_a_folder_that_is_not_there_is_never_listed(machine):
    project.save_local({'game_root': str(machine.game), 'client_dirs': [str(machine.log / 'gone')]})
    assert read_access.folders() == [str(machine.game)]
    with pytest.raises(SystemExit):
        read_access.add(str(machine.log / 'gone'))


def test_a_settings_file_that_is_broken_is_left_alone(machine):
    machine.file.parent.mkdir()
    machine.file.write_text('{ not json', encoding='utf-8')
    with pytest.raises(SystemExit):
        read_access.grant()
    assert machine.file.read_text(encoding='utf-8') == '{ not json'


def test_the_doctor_says_when_the_game_is_not_readable_yet(machine):
    assert doctor.unreadable_game() == [f'Claude Code will ask before reading {machine.game}: python kit/tools/read_access.py']
    read_access.grant()
    assert doctor.unreadable_game() == []
