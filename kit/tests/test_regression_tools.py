import json
import os
import shutil
import subprocess
import sys

import new_part
import project
import pytest
import regression
import untested

TOOLS = os.path.dirname(os.path.abspath(regression.__file__))


@pytest.mark.parametrize('expected, actual, ignore, says', [
    ({'a': 1}, {'a': 1}, (), []),
    ({'a': 1}, {'a': 2}, (), ['a is 2, not 1']),
    ({'a': 1}, {'a': True}, (), ['a is True, not 1']),
    ({'a': 1}, {}, (), ['a is missing']),
    ({}, {'a': 1}, (), ['a is new: 1']),
    ({'x': {'time': 1, 'b': [1, 2]}}, {'x': {'time': 9, 'b': [1, 3]}}, ('time',), ['x.b[1] is 3, not 2']),
    ([1, 2], [1], (), ['the list has 1 items, not 2']),
    ('a', {'b': 1}, (), ["it is {'b': 1}, not 'a'"]),
])
def test_differences_are_found_and_explained(expected, actual, ignore, says):
    assert regression.differences(expected, actual, ignore) == says


@pytest.fixture
def home(tmp_path, monkeypatch):
    """A pretend project with a real copy of the tools, so that a part's own tests can be run in it."""
    shutil.copytree(TOOLS, tmp_path / 'kit' / 'tools', ignore=shutil.ignore_patterns('__pycache__'))
    for module, name, where in ((new_part, 'SRC', 'src'), (regression, 'SRC', 'src'), (untested, 'SRC', 'src'), (regression, 'LOGS', 'local/logs')):
        monkeypatch.setattr(module, name, str(tmp_path / where))
    return tmp_path


def log(home, part, file, *entries):
    folder = home / 'local' / 'logs' / part
    folder.mkdir(parents=True, exist_ok=True)
    (folder / file).write_text(''.join(json.dumps(e) + '\n' for e in entries))


def run_tests(home, part):
    # -B: a file edited twice within a second would otherwise be run from Python's cached copy of the first one
    r = subprocess.run([sys.executable, '-B', '-m', 'pytest', '-q', '-p', 'no:cacheprovider', f'src/{part}/tests'], cwd=home, capture_output=True, text=True)
    return r.returncode, r.stdout


LOGIN = '''from aiohttp import web
routes = web.RouteTableDef()


@routes.post('/login')
async def login(request):
    body = await request.json()
    return web.json_response({'name': body['name'], 'coins': 5, 'time': __import__('time').time()})
'''
REQUEST = {'kind': 'http', 'method': 'POST', 'path': '/login', 'query': '', 'headers': {'Content-Type': 'application/json', 'Cookie': 'abcdef123456'},
           'body': '{"name": "sam", "password": "abcdef123456"}', 'handled': True, 'status': 200, 'answer': '{"name": "sam", "coins": 5, "time": 1.5}'}


def test_a_web_answer_is_kept_and_a_change_is_caught(home):
    new_part.add('login', 'web')
    feature = home / 'src' / 'login' / 'features' / 'login.py'
    feature.write_text(LOGIN)
    log(home, 'login', 'requests.ndjson', REQUEST)
    regression.keep('login', 'a-player-can-log-in', 'nobody could play', 'POST /login', ['time'])
    saved = (home / 'src' / 'login' / 'tests' / 'regression' / 'a-player-can-log-in.json').read_text()
    assert 'abcdef' not in saved
    code, out = run_tests(home, 'login')
    assert code == 0 and '1 passed' in out
    feature.write_text(LOGIN.replace("'coins': 5", "'coins': 6"))
    code, out = run_tests(home, 'login')
    assert code == 1 and 'nobody could play: answer.coins is 6, not 5' in out


RAW = [{'direction': 'open', 'port': 1, 'peer': 'old', 'hex': ''}, {'direction': 'received', 'port': 1, 'peer': 'p', 'hex': '00'},
       {'direction': 'open', 'port': 1, 'peer': 'p', 'hex': ''}, {'direction': 'received', 'port': 1, 'peer': 'p', 'hex': b'hi'.hex()},
       {'direction': 'sent', 'port': 1, 'peer': 'p', 'hex': b'HI'.hex()}, {'direction': 'closed', 'port': 1, 'peer': 'p', 'hex': ''}]


def test_a_raw_conversation_is_kept_and_a_change_is_caught(home):
    new_part.add('world', 'raw')
    log(home, 'world', 'messages.ndjson', *RAW)
    regression.keep('world', 'it-says-hello', 'nobody could join')
    for code, result in (('data.upper()', 0), ('data', 1)):
        (home / 'src' / 'world' / 'messages.py').write_text(f'def receive(data, reply, client):\n    reply({code})\n')
        assert run_tests(home, 'world')[0] == result


def test_only_what_worked_is_kept(home):
    new_part.add('login', 'web')
    for bad in ({'handled': False, 'status': 404}, {'status': 500}):
        log(home, 'login', 'requests.ndjson', {**REQUEST, **bad})
        with pytest.raises(SystemExit, match='not answered properly'):
            regression.keep('login', 'x', 'why', 'POST /login')


def test_a_kept_answer_is_only_replaced_on_purpose(home):
    new_part.add('login', 'web')
    log(home, 'login', 'requests.ndjson', REQUEST)
    with pytest.raises(SystemExit):
        regression.keep('login', 'x', 'why', 'POST /login', replace=True)
    regression.keep('login', 'x', 'why', 'POST /login')
    with pytest.raises(SystemExit):
        regression.keep('login', 'x', 'why', 'POST /login')
    regression.keep('login', 'x', 'why', 'POST /login', replace=True)


def test_what_has_no_test_is_listed(home):
    new_part.add('login', 'web')
    for name in ('login', 'shop'):
        (home / 'src' / 'login' / 'features' / f'{name}.py').write_text('')
    (home / 'src' / 'login' / 'content' / 'ice_mage.py').write_text('')
    assert untested.report() == (3, ['src/login/features/login', 'src/login/features/shop', 'src/login/content/ice_mage'])
    project.write_json(str(home / 'src' / 'login' / 'tests' / 'regression' / 'ice-mage-slows.json'), {'request': {'path': '/shop/buy'}})
    assert untested.report() == (3, ['src/login/features/login'])
