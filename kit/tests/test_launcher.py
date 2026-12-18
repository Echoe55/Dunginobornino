import json
import os
import sys
import zipfile

import pytest
import scrub

LAUNCHER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'starters', 'launcher')
sys.path.insert(0, LAUNCHER)
import addresses                                                # noqa: E402  (these need the path above)
import join_code                                                # noqa: E402
import log_export                                               # noqa: E402
import settings as launcher_settings                            # noqa: E402


@pytest.fixture
def settings():
    with open(os.path.join(LAUNCHER, 'settings.json'), encoding='utf-8') as f:
        return json.load(f)


def test_the_settings_it_comes_with_are_fine(settings):
    assert launcher_settings.problems(settings) == []
    assert launcher_settings.ways_to_play(settings) == ['join', 'host']


@pytest.mark.parametrize('change, says', [
    ({'version': 'one'}, 'version'),
    ({'ways_to_play': {}}, 'no way to play'),
    ({'default_way': 'online'}, 'default way'),
    ({'ways_to_play': {'online': {'enabled': True}}, 'default_way': 'online'}, 'no address'),
    ({'ways_to_play': {'join': {'enabled': True}}}, 'only make sense together'),
    ({'ports': [{'name': 'x', 'protocol': 'udp', 'port': 99999}]}, 'port x'),
    ({'ports': [{'name': n, 'protocol': 'udp', 'port': 1} for n in 'ab']}, 'the same'),
])
def test_mistakes_in_the_settings_are_explained(settings, change, says):
    assert any(says in p for p in launcher_settings.problems({**settings, **change}))


ADDRESSES = [('203.0.113.7', 7777), ('192.168.1.20', 7777), ('2001:db8::5', 65535)]


def test_a_code_survives_being_pasted_badly():
    code = join_code.make(ADDRESSES)
    for pasted in (code, code.lower(), f'  {code}\n', code.replace('-', ' '), code.replace('0', 'o').replace('1', 'l')):
        assert join_code.read(pasted) == ADDRESSES


@pytest.mark.parametrize('bad', ['', 'hello', '-', '!!!', 'U' * 20])
def test_nonsense_is_not_a_code(bad):
    with pytest.raises(join_code.BadCode):
        join_code.read(bad)


def test_half_a_code_or_a_wrong_letter_is_noticed():
    code = join_code.make(ADDRESSES)
    for wrong in (code[:-6], code[6:], ('2' if code[0] != '2' else '3') + code[1:]):
        with pytest.raises(join_code.BadCode):
            join_code.read(wrong)


@pytest.mark.parametrize('address, adapter, kind', [
    ('127.0.0.1', '', addresses.USELESS), ('169.254.1.1', 'Ethernet', addresses.USELESS), ('172.19.0.1', 'vEthernet (WSL)', addresses.USELESS),
    ('192.168.0.5', 'Wi-Fi', addresses.HOME), ('100.64.1.1', 'Ethernet', addresses.SHARED), ('100.64.1.1', 'Tailscale', addresses.VPN),
    ('26.1.2.3', 'Radmin VPN', addresses.VPN), ('8.8.8.8', 'Ethernet', addresses.INTERNET), ('fe80::1%eth0', 'eth0', addresses.USELESS),
])
def test_addresses_are_told_apart(address, adapter, kind):
    assert addresses.kind(address, adapter) == kind


def test_a_host_is_told_the_truth():
    assert 'VPN' in addresses.advice([addresses.SHARED, addresses.HOME])
    assert 'same home' in addresses.advice([addresses.HOME])
    assert 'not seem to be connected' in addresses.advice([])
    assert isinstance(addresses.mine(), list)


@pytest.mark.parametrize('secret', [
    'Authorization: Bearer abcdef123456', '"access_token": "abcdef123456"', 'https://x/?ticket=abcdef123456&b=1', 'password=abcdef123456',
    '{\\"password\\": \\"abcdef123456\\"}', '{\\\\\\"token\\\\\\":\\\\\\"abcdef123456\\\\\\"}',
    'eyJhbGciOi.eyJzdWIiOi.abcdef123456', 'Cookie: abcdef123456',
])
def test_secrets_are_taken_out(secret):
    assert 'abcdef123456' not in scrub.clean(f'before {secret} after')


def test_ordinary_text_is_left_alone():
    line = 'Frame 120: loaded map Arena, 3 players, ping=20, token count low'
    assert scrub.clean(line, 'sam') == line
    assert scrub.clean('C:\\Users\\Sam\\x and /home/sam/y and samurai', 'sam') == 'C:\\Users\\<player>\\x and /home/<player>/y and samurai'


def test_the_export(tmp_path, settings, monkeypatch):
    logs = tmp_path / 'logs'
    (logs / 'old').mkdir(parents=True)
    (logs / 'a.log').write_text('fine\npassword=abcdef123456\n')
    (logs / 'locked.log').write_text('x')
    (logs / 'save.dat').write_text('not a log')
    for age, name in ((200, 'old.dmp'), (100, 'new.dmp')):
        (logs / 'old' / name).write_bytes(b'x')
        os.utime(logs / 'old' / name, (1_000_000 - age, 1_000_000 - age))
    whole = log_export.read_end

    def locked(path):
        if path.endswith('locked.log'):
            raise PermissionError(13, 'in use')
        return whole(path)
    monkeypatch.setattr(log_export, 'read_end', locked)
    settings['logs'] = [{'from': str(logs), 'to': 'game'}, {'from': '', 'to': 'server'}]
    notes = log_export.export(settings, 'abc1234', tmp_path / 'out.zip')
    with zipfile.ZipFile(tmp_path / 'out.zip') as z:
        assert sorted(z.namelist()) == ['EXPORT.txt', 'game/a.log', 'game/old/new.dmp']
        assert 'abcdef' not in z.read('game/a.log').decode()
        about = z.read('EXPORT.txt').decode()
    assert '0.1.0 (abc1234)' in about and 'could not read game/locked.log' in about
    assert len(notes) == 3


def test_a_huge_log_keeps_its_end(tmp_path, monkeypatch):
    monkeypatch.setattr(log_export, 'MOST_BYTES', 10)
    (tmp_path / 'a.log').write_text('start' + '.' * 100 + 'the end')
    assert log_export.read_end(tmp_path / 'a.log').endswith('the end')
