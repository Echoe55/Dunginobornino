import asyncio
import json
import os
import subprocess
import sys

from aiohttp.test_utils import TestClient, TestServer

import content
import network
import new_part
import pytest
from core.app import build_app
from core.content import Content, Traits, load
from core.recorder import Recorder


def talk(tmp_path, conversation):
    """Run a conversation with the server and return what it recorded."""
    recorder = Recorder(str(tmp_path / 'requests.ndjson'))

    async def go():
        async with TestClient(TestServer(build_app(recorder))) as client:
            await conversation(client)
    asyncio.run(go())
    recorder.file.close()
    with open(recorder.path, encoding='utf-8') as f:
        return [json.loads(line) for line in f]


def test_an_unknown_request_is_refused_recorded_and_counted(tmp_path):
    async def conversation(client):
        for _ in range(2):
            r = await client.post('/who/knows?a=1', data='{"x": 1}')
            assert r.status == 404
        report = await (await client.get('/_custom/unhandled')).json()
        assert report == [{'request': 'POST /who/knows', 'count': 2}]
    first = talk(tmp_path, conversation)[0]
    assert (first['path'], first['query'], first['body'], first['status'], first['handled']) == ('/who/knows', 'a=1', '{"x": 1}', 404, False)


def test_binary_bodies_survive(tmp_path):
    async def conversation(client):
        await client.post('/x', data=b'\xff\x00')
    assert talk(tmp_path, conversation)[0]['body'] == 'base64:/wA='


def test_an_unknown_socket_is_accepted_and_recorded(tmp_path):
    async def conversation(client):
        async with client.ws_connect('/lobby', protocols=['v1']) as ws:
            assert ws.protocol == 'v1'
            await ws.send_str('hello')
    log = talk(tmp_path, conversation)
    assert ('received', 'hello') in [(e.get('direction'), e.get('data')) for e in log]


def test_content_defaults_change_nothing():
    assert 'example' not in load(content)       # it is only there to copy
    assert Content().traits == Traits()


def test_raw_messages_are_answered_and_recorded(tmp_path):
    def receive(data, reply, client):
        client['count'] = client.get('count', 0) + 1
        reply(data.upper() + b'%d' % client['count'])

    async def go():
        recorder = network.Recorder(str(tmp_path / 'm.ndjson'))
        opened = await network.listen({'bind': '127.0.0.1', 'tcp': [0], 'udp': [0]}, receive, recorder)
        reader, writer = await asyncio.open_connection(*opened[0].sockets[0].getsockname())
        for expected in (b'HI1', b'HI2'):
            writer.write(b'hi')
            assert await asyncio.wait_for(reader.readexactly(3), 5) == expected
        writer.close()
        answer = asyncio.get_running_loop().create_future()

        class Caller(asyncio.DatagramProtocol):
            def connection_made(self, transport):
                transport.sendto(b'yo')

            def datagram_received(self, data, peer):
                answer.set_result(data)
        caller, _ = await asyncio.get_running_loop().create_datagram_endpoint(Caller, remote_addr=opened[1].get_extra_info('sockname'))
        assert await asyncio.wait_for(answer, 5) == b'YO1'
        for o in [*opened, caller]:
            o.close()
        recorder.file.close()
    asyncio.run(go())
    with open(tmp_path / 'm.ndjson', encoding='utf-8') as f:
        log = [json.loads(line) for line in f]
    assert ('received', b'hi'.hex()) in [(e['direction'], e['hex']) for e in log] and ('sent', b'YO1'.hex()) in [(e['direction'], e['hex']) for e in log]


@pytest.mark.parametrize('starter', new_part.KINDS)
def test_a_part_can_be_added(tmp_path, monkeypatch, starter):
    monkeypatch.setattr(new_part, 'SRC', str(tmp_path))
    new_part.add('login', starter)
    assert (tmp_path / 'login' / 'README.md').exists()
    with pytest.raises(SystemExit):
        new_part.add('login', starter)
    with pytest.raises(SystemExit):
        new_part.add('../elsewhere', starter)


def test_a_part_can_be_called_anything_and_really_starts(tmp_path, monkeypatch):
    root = os.path.dirname(os.path.dirname(new_part.STARTERS))
    monkeypatch.setattr(new_part, 'SRC', str(tmp_path / 'src'))
    new_part.add('some-name', 'raw')
    r = subprocess.run([sys.executable, str(tmp_path / 'src' / 'some-name')], capture_output=True, text=True, cwd=root, timeout=30)
    assert 'lists no ports' in r.stderr


def engine_is(monkeypatch, engine):
    monkeypatch.setattr(new_part.project, 'load', lambda: {'engine': {'engine': engine, 'version': '1.2'}})


def test_a_match_server_is_not_written_by_hand_for_an_engine_that_has_its_own(monkeypatch):
    engine_is(monkeypatch, 'unreal')
    with pytest.raises(SystemExit, match='dedicated server on the same engine version'):
        new_part.check_fits('raw', None)
    new_part.check_fits('raw', 'the owner said so')
    new_part.check_fits('web', None)
    engine_is(monkeypatch, 'native')
    new_part.check_fits('raw', None)


def test_the_owners_reason_for_overruling_that_is_recorded(tmp_path, monkeypatch):
    engine_is(monkeypatch, 'unreal')
    monkeypatch.setattr(new_part.decision, 'FOLDER', str(tmp_path))
    new_part.record_override('world', 'it only relays chat')
    text = next(tmp_path.iterdir()).read_text(encoding='utf-8')
    assert 'it only relays chat' in text and 'made with Unreal' in text and 'Status: active' in text


def test_a_match_server_says_what_to_build_it_with(tmp_path, monkeypatch):
    engine_is(monkeypatch, 'unity')
    monkeypatch.setattr(new_part, 'SRC', str(tmp_path))
    new_part.add('world', 'match')
    text = (tmp_path / 'world' / 'README.md').read_text(encoding='utf-8')
    assert 'Unity, 1.2' in text and 'the same version' in text and '{' not in text
