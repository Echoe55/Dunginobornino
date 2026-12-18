import os
import subprocess
import sys
import time

import boot
import processes
import project
import psutil
import pytest
import redirect

WORKS = 'import time\nprint("READY", flush=True)\ntime.sleep(60)\n'
FAILS = 'raise SystemExit("the port is taken")\n'
SILENT = 'import time\ntime.sleep(60)\n'


@pytest.fixture
def home(tmp_path, monkeypatch):
    """A pretend project. Whatever it starts is stopped afterwards."""
    monkeypatch.setattr(project, 'ROOT', str(tmp_path))
    for name, where in (('SRC', 'src'), ('CONFIG', 'boot.json'), ('LOGS', 'logs'), ('RUNNING', 'running.json')):
        monkeypatch.setattr(boot, name, str(tmp_path / where))
    yield tmp_path
    boot.stop_parts()


def add(home, name, code):
    (home / 'src' / name).mkdir(parents=True)
    (home / 'src' / name / '__main__.py').write_text(code)


def names():
    return sorted({name for name, _ in boot.started_by_us()})


def test_parts_start_restart_and_stop(home):
    add(home, 'b_world', WORKS)
    add(home, 'a_login', WORKS)
    assert [s['name'] for s in boot.steps('start')] == ['a_login', 'b_world']
    boot.start_parts()
    assert names() == ['a_login', 'b_world']
    first = [p for _, p in boot.started_by_us()]
    boot.stop_parts()
    assert names() == [] and not any(p.is_running() for p in first)


def test_a_part_left_over_from_an_unrecorded_boot_is_stopped(home):
    add(home, 'login', WORKS)
    boot.start_parts()
    os.remove(boot.RUNNING)
    assert names() == ['login']
    boot.stop_parts()
    assert names() == []


def test_a_reused_process_id_is_not_ours(home):
    stranger = subprocess.Popen([sys.executable, '-c', SILENT])
    project.write_json(boot.RUNNING, {'login': [stranger.pid, psutil.Process(stranger.pid).create_time() - 100]})
    boot.stop_parts()
    assert stranger.poll() is None
    stranger.kill()
    stranger.wait()


@pytest.mark.parametrize('code, says', [(FAILS, 'stopped by itself'), (SILENT, 'never said it was ready')])
def test_a_part_that_does_not_come_up_stops_the_boot(home, monkeypatch, capsys, code, says):
    monkeypatch.setattr(boot, 'READY_SECONDS', 2)
    add(home, 'a_good', WORKS)
    add(home, 'b_bad', code)
    with pytest.raises(SystemExit, match=says):
        boot.start_parts()
    assert names() == []            # the good one does not stay behind
    if code == FAILS:
        assert 'the port is taken' in capsys.readouterr().out


def test_a_wait_ends(monkeypatch):
    start = time.monotonic()
    assert not boot.wait_until(lambda: False, 0.5)
    assert time.monotonic() - start < 5


def ready_to_boot(monkeypatch, running=()):
    calls = []
    monkeypatch.setattr(boot, 'configuration', lambda c: ([], []))
    monkeypatch.setattr(boot, 'client_processes', lambda: list(running))
    for step in ('close_client', 'stop_parts', 'start_parts', 'start_client'):
        monkeypatch.setattr(boot, step, lambda *a, step=step: calls.append(step))
    return calls


def test_the_server_side_comes_up_before_the_game(monkeypatch):
    calls = ready_to_boot(monkeypatch)
    boot.up(True, False)
    assert calls == ['close_client', 'stop_parts', 'start_parts', 'start_client']


def test_the_owners_game_is_only_closed_when_asked(monkeypatch):
    class Game:
        pid, info = 1, {'name': 'game'}
    calls = ready_to_boot(monkeypatch, [Game()])
    with pytest.raises(SystemExit):
        boot.up(True, False)
    assert calls == []
    boot.up(False, False)
    assert calls == ['stop_parts', 'start_parts']
    calls.clear()
    boot.up(True, True)
    assert calls == ['close_client', 'stop_parts', 'start_parts', 'start_client']


def test_a_wrong_configuration_stops_before_anything_is_touched(monkeypatch):
    calls = ready_to_boot(monkeypatch)
    monkeypatch.setattr(boot, 'configuration', lambda c: (['bad'], []))
    with pytest.raises(SystemExit, match='bad'):
        boot.up(True, True)
    assert calls == []


def test_a_missing_redirect_is_noticed(home, monkeypatch):
    monkeypatch.setattr(project, 'load', lambda: {'engine': {}, 'redirect_hosts': ['a.example.com']} | {'engine': {'id': 'x'}})
    monkeypatch.setattr(redirect, 'reaches', lambda n: '203.0.113.9')
    assert 'leads to 203.0.113.9' in boot.configuration(False)[0][0]
    monkeypatch.setattr(redirect, 'reaches', lambda n: redirect.HERE)
    assert boot.configuration(False)[0] == []


def test_the_first_contact_is_noticed(home):
    log = home / 'logs' / 'login' / 'requests.ndjson'
    log.parent.mkdir(parents=True)
    log.write_text('old\n')
    before = boot.message_logs()
    assert boot.contacted(before) == []
    log.write_text('old\nnew\n')
    assert boot.contacted(before) == ['login']


def test_names_of_a_program_under_wine():
    class Wine:
        info = {'name': 'wine64-preloader', 'cmdline': ['Z:\\games\\Thing.exe', '-x']}
    assert 'thing' in processes.names(Wine())


# --- the list of steps, as a project grows -----------------------------------------------------------------------------

def step_list(*steps):
    project.write_json(boot.CONFIG, {'steps': list(steps)})


def python(code):
    return ['{python}', '-c', code]


def test_steps_happen_in_order(home):
    add(home, 'login', f"open('order', 'a').write('login ')\n{WORKS}")
    step_list({'name': 'prepare', 'run': python("open('order', 'a').write('prepare ')")},
              {'name': 'login', 'start': ['{python}', 'src/login']},
              {'name': 'fill', 'run': python("open('order', 'a').write('fill')")})
    boot.start_parts()
    assert (home / 'order').read_text() == 'prepare login fill'
    assert names() == ['login']


def test_a_failed_check_is_reported_before_anything_is_touched(home, monkeypatch):
    monkeypatch.setattr(project, 'load', lambda: {'engine': {'id': 'x'}})
    step_list({'name': 'has data', 'check': python("raise SystemExit('no data')")}, {'name': 'fine', 'check': python('')})
    wrong, _ = boot.configuration(False)
    assert len(wrong) == 1 and 'has data: no data' in wrong[0]


def test_a_failed_run_undoes_the_boot(home):
    add(home, 'login', WORKS)
    step_list({'name': 'login', 'start': ['{python}', 'src/login']}, {'name': 'build', 'run': python("raise SystemExit('does not build')")})
    with pytest.raises(SystemExit, match='does not build'):
        boot.start_parts()
    assert names() == []


def test_shutdown_is_in_reverse_and_asks_first(home, capsys):
    for name in ('a', 'b'):
        add(home, name, WORKS)
    step_list({'name': 'a', 'start': ['{python}', 'src/a'], 'stop': python("open('saved', 'w')")}, {'name': 'b', 'start': ['{python}', 'src/b']})
    boot.STOP_SECONDS, before = 1, boot.STOP_SECONDS
    try:
        boot.start_parts()
        capsys.readouterr()
        boot.stop_parts()
    finally:
        boot.STOP_SECONDS = before
    printed = capsys.readouterr().out
    assert printed.index('stopped b') < printed.index('asked a to stop') < printed.index('stopped a')
    assert (home / 'saved').exists() and names() == []


def test_a_part_nobody_listed_is_mentioned(home):
    add(home, 'login', WORKS)
    add(home, 'chat', WORKS)
    assert boot.unlisted_parts() == []          # with no list, all of them are started
    step_list({'name': 'login', 'start': ['{python}', 'src/login']})
    assert boot.unlisted_parts() == ['chat']
    project.write_json(boot.CONFIG, {**project.read_json(boot.CONFIG), 'not_started': ['chat']})
    assert boot.unlisted_parts() == []


@pytest.mark.parametrize('bad', [{'name': 'x'}, {'start': ['a']}, {'name': 'x', 'run': ['a'], 'start': ['a']}, {'name': 'x', 'run': 'a b'}])
def test_a_step_that_makes_no_sense_is_refused(home, bad):
    step_list(bad)
    with pytest.raises(SystemExit):
        boot.steps('start')
