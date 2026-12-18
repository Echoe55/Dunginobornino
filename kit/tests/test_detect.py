import os
import sys

import detect
import executables
import pytest
from platforms import NAME


def make(root, files):
    for rel, data in files.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(data)
    return str(root)


GAMES = {
    'unreal': {'Game/Content/Paks/game.pak': b'x', 'Game/Binaries/Win64/Game-Win64-Shipping.exe': b'MZ' + '++UE5+Release-5.3'.encode('utf-16-le') + b'..'},
    'unreal3': {'Game/CookedPC/Core.upk': b'x'},
    'unity': {'UnityPlayer.dll': b'x', 'Game_Data/globalgamemanagers': b'\0\0002021.3.16f1\0', 'GameAssembly.dll': b'x'},
    'godot': {'game.exe': b'MZ', 'game.pck': b'GDPC1234'},
    'gamemaker': {'data.win': b'FORM1234'},
    'source2': {'game/bin/win64/engine2.dll': b'x', 'game/mod/gameinfo.gi': b'x'},
    'source': {'mod/gameinfo.txt': b'x', 'bin/engine.dll': b'x'},
    'cryengine': {'Bin64/CrySystem.dll': b'x'},
    'frostbite': {'Data/layout.toc': b'x'},
    'dotnet': {'MonoGame.Framework.dll': b'x'},
    'java': {'game.jar': b'PK\3\4'},
    'android': {'game.apk': b'PK\3\4'},
    'flash': {'game.swf': b'CWS'},
    'web': {'resources/app.asar': b'x'},
    'native': {'game.exe': b'MZ', 'readme.txt': b'x'},
}


@pytest.mark.parametrize('engine', GAMES)
def test_every_engine_is_recognised(tmp_path, engine):
    assert detect.detect(make(tmp_path, GAMES[engine]))['engine'] == engine


def test_every_listed_engine_has_a_test_and_a_document():
    engines = detect.load_rules()['engines']
    assert {e['id'] for e in engines} == set(GAMES)
    for e in engines:
        assert e['match_server']['build_with'] and isinstance(e['match_server']['own_network'], bool)
        assert os.path.isfile(os.path.join(detect.HERE, '..', '..', 'docs', 'engines', e['doc'])), e['doc']


def test_versions_and_variant(tmp_path):
    assert detect.detect(make(tmp_path / 'a', GAMES['unreal']))['version'] == '5.3'
    unity = detect.detect(make(tmp_path / 'b', GAMES['unity']))
    assert (unity['version'], unity['variant']) == ('2021.3.16f1', 'il2cpp')


def test_another_engines_pck_file_is_not_godot(tmp_path):
    assert detect.detect(make(tmp_path, {'sound.pck': b'AKPK1234'}))['engine'] == 'native'


def test_the_game_is_not_mistaken_for_a_bigger_helper(tmp_path):
    report = detect.detect(make(tmp_path, {'game.exe': b'MZ', 'vc_redist.x64.exe': b'MZ' * 100, 'CrashReporter.exe': b'MZ' * 100}))
    assert report['exe'] == 'game.exe'


def test_anti_cheat_is_reported(tmp_path):
    assert detect.detect(make(tmp_path, {'EasyAntiCheat/x.dll': b'x'}))['anti_cheat'] == ['EasyAntiCheat']


MAC_AND_LINUX = [
    ('unity', {'Game.app/Contents/MacOS/Game': b'\xcf\xfa\xed\xfe' + bytes(60), 'Game.app/Contents/Resources/Data/globalgamemanagers': b'6000.0.1f1\0',
               'Game.app/Contents/Frameworks/GameAssembly.dylib': b'x'}),
    ('unity', {'UnityPlayer.so': b'x', 'Game_Data/globalgamemanagers': b'x'}),
    ('unreal', {'Game.app/Contents/UE/Game/Content/Paks/a.pak': b'x'}),
    ('unreal', {'Game/Binaries/Linux/Game-Linux-Shipping': b'\x7fELF' + bytes(60), 'Game/Content/Paks/a.pak': b'x'}),
    ('godot', {'game.x86_64': b'\x7fELF' + bytes(60) + b'GDPC'}),
    ('source', {'mod/gameinfo.txt': b'x', 'bin/linux64/engine.so': b'x'}),
    ('web', {'Game.app/Contents/Resources/app.asar': b'x'}),
]


@pytest.mark.parametrize('engine, files', MAC_AND_LINUX)
def test_mac_and_linux_builds(tmp_path, engine, files):
    assert detect.detect(make(tmp_path, files))['engine'] == engine


def test_the_program_is_found_without_an_extension(tmp_path):
    report = detect.detect(make(tmp_path, {'game': b'\x7fELF' + bytes(60), 'lib/big.so': b'\x7fELF' + bytes(600), 'readme': b'x' * 900}))
    assert report['exe'] == 'game'


def test_this_python_can_be_inspected():
    info = executables.inspect(os.path.realpath(sys.executable))      # whichever system the tests run on, its own format is read
    assert info['system'] == {'windows': 'Windows', 'macos': 'macOS', 'linux': 'Linux'}[NAME] and info['code'] and not info['packed']


def test_entropy_tells_random_from_ordinary():
    assert executables.entropy(os.urandom(65536)) > executables.PACKED_ENTROPY > executables.entropy(b'ordinary text ' * 100)
