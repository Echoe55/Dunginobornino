import json
import os
import subprocess
import sys
import tempfile

import game_files
import guard
import preferences
import project
import pytest


@pytest.fixture
def game(tmp_path, monkeypatch):
    """A pretend game and a pretend project."""
    folder = tmp_path / 'My Game'
    (folder / 'data').mkdir(parents=True)
    (folder / 'data' / 'rules.txt').write_text('original')
    home = tmp_path / 'project'
    home.mkdir()
    monkeypatch.setattr(project, 'ROOT', str(home))
    monkeypatch.setattr(project, 'LOCAL', str(home / 'local/settings.json'))
    monkeypatch.setattr(game_files, 'STORE', str(home / 'backups'))
    monkeypatch.setattr(game_files, 'MANIFEST', str(home / 'backups' / 'manifest.json'))
    monkeypatch.setattr(tempfile, 'gettempdir', lambda: str(tmp_path / 'temporary'))     # the real one contains all of the above
    monkeypatch.delenv('GAME_ROOT', raising=False)
    project.save_local({'game_root': str(folder)})
    return folder


def put(tmp_path, text, name='data/rules.txt'):
    new = tmp_path / 'new.txt'
    new.write_text(text)
    game_files.put(str(new), name, 'the owner asked', 'the owner asked for exactly this change')


def undo():
    manifest = game_files.load()
    for path in list(manifest):
        game_files.revert(path, manifest)


# --- changing a game file --------------------------------------------------------------------------------------------

def test_a_change_can_be_undone_however_many_times_it_was_changed(game, tmp_path):
    rules = game / 'data' / 'rules.txt'
    put(tmp_path, 'first')
    put(tmp_path, 'second')
    assert rules.read_text() == 'second'
    undo()
    assert rules.read_text() == 'original' and game_files.changed() == []


def test_a_file_that_was_added_is_removed_again(game, tmp_path):
    put(tmp_path, 'x', 'data/extra.txt')
    assert (game / 'data' / 'extra.txt').exists()
    undo()
    assert not (game / 'data' / 'extra.txt').exists()


def test_a_game_update_is_never_overwritten(game, tmp_path):
    rules = game / 'data' / 'rules.txt'
    put(tmp_path, 'ours')
    rules.write_text('updated by the game')
    with pytest.raises(SystemExit):
        undo()
    with pytest.raises(SystemExit):
        put(tmp_path, 'ours again')
    assert rules.read_text() == 'updated by the game'


def test_a_bad_backup_stops_everything(game, tmp_path, monkeypatch):
    monkeypatch.setattr(game_files.shutil, 'copyfile', lambda a, b: open(b, 'w').close())
    with pytest.raises(SystemExit):
        put(tmp_path, 'ours')
    assert (game / 'data' / 'rules.txt').read_text() == 'original'


def test_only_the_games_own_files(game, tmp_path):
    with pytest.raises(SystemExit):
        put(tmp_path, 'x', '../elsewhere.txt')


# --- the guard -------------------------------------------------------------------------------------------------------

def edit(path):
    answer = guard.decide({'tool_name': 'Edit', 'tool_input': {'file_path': str(path)}})
    return answer and answer[0]


def shell(command, cwd=None):
    answer = guard.decide({'tool_name': 'Bash', 'tool_input': {'command': command}, 'cwd': cwd})
    return answer and answer[0]


def test_edits(game, tmp_path):
    assert edit(game / 'data' / 'rules.txt') == 'deny'
    assert edit(game / 'data' / 'brand_new.txt') == 'deny'
    assert edit(tmp_path / 'project' / 'backups' / 'x') == 'deny'
    assert edit(tmp_path / 'project' / 'server' / 'x.py') is None
    assert edit(tmp_path / 'project' / 'kit/config/quality_gates.json') == 'ask'
    assert edit(tmp_path / 'temporary' / 'x') is None
    assert edit(tmp_path / 'somewhere else') == 'ask'
    assert edit(tmp_path / 'My Game 2' / 'x') == 'ask'          # a name that starts the same is a different folder


def test_a_path_that_climbs_into_the_game_is_seen(game, tmp_path):
    assert edit(tmp_path / 'project' / '..' / 'My Game' / 'x') == 'deny'


def test_shell(game):
    assert shell(f'rm -rf "{game}/data"') == 'deny'
    assert shell(f'Remove-Item -Recurse "{game}"') == 'deny'
    assert shell('rm rules.txt', cwd=str(game)) == 'deny'
    assert shell(f'echo x > "{game}/data/rules.txt"') == 'ask'
    assert shell(f'cp new.txt "{game}/data/rules.txt"') == 'ask'
    assert shell(f'sed -i s/a/b/ "{game}/data/rules.txt"') == 'ask'
    assert shell('cp x "$(python kit/tools/project.py root)/data"') == 'ask'
    for folder in ('backups', 'local/backups', './local', 'local/', 'local/*'):
        assert shell(f'rm -rf {folder}') == 'deny', folder
    assert shell('git commit -m x --no-verify') == 'ask'
    assert shell('git commit -nm x') == 'ask'
    assert shell('python kit/tools/regression.py keep a b --why c --replace') == 'ask'
    assert shell('python kit/tools/new_part.py world raw --anyway "x"') == 'ask'
    assert shell('python kit/tools/new_part.py world match') is None
    assert shell('python kit/tools/game_files.py put a b --reason c') == 'ask'
    assert shell('sudo .venv/bin/python kit/tools/redirect.py apply') == 'ask'


@pytest.fixture
def unattended(game, tmp_path, monkeypatch):
    """The project's own preferences, with unattended mode on and the anti-cheat check written for a game that has none."""
    monkeypatch.setattr(preferences, 'FILE', str(tmp_path / 'preferences.json'))
    detection([])


def detection(anti_cheat):
    project.write_json(os.path.join(project.ROOT, 'notes', 'research', 'engine_detection.json'), {'anti_cheat': anti_cheat})


UNTRIED = 'python kit/tools/game_files.py put new.txt data/rules.txt --reason "needed"'
PUT = UNTRIED + ' --tried "every source in docs/evidence.md; the recordings do not cover it"'
REVERT = 'python kit/tools/game_files.py revert --all'


def test_unattended_mode_changes_game_files_only_through_the_tool_that_keeps_the_original(unattended):
    assert shell(PUT) is None and shell(REVERT) is None
    assert edit(os.path.join(project.game_root(), 'data', 'rules.txt')) == 'deny'            # editing in place is still refused
    assert shell(f'echo x > "{project.game_root()}/data/rules.txt"') == 'ask'
    assert shell(f'{PUT}; rm -rf "{project.game_root()}/data"') == 'deny'                     # it does not cover what is chained to it


def test_the_owner_is_asked_about_game_files_when_unattended_mode_is_off(unattended):
    preferences.change('unattended', 'off')
    assert shell(PUT) == 'ask' and shell(REVERT) == 'ask'


@pytest.mark.parametrize('anti_cheat', [['EasyAntiCheat'], ['BattlEye', 'Vanguard']])
def test_a_game_with_anti_cheat_is_never_changed_without_asking(unattended, anti_cheat):
    detection(anti_cheat)
    assert shell(PUT) == 'ask' and shell(REVERT) == 'ask'


def test_nothing_is_changed_unasked_when_nobody_checked_for_anti_cheat(unattended):
    os.remove(os.path.join(project.ROOT, 'notes', 'research', 'engine_detection.json'))
    assert shell(PUT) == 'ask'
    project.write_json(os.path.join(project.ROOT, 'notes', 'research', 'engine_detection.json'), {'engine': 'unity'})      # no anti_cheat entry
    assert shell(PUT) == 'ask'


def test_a_game_file_is_a_last_resort_so_unattended_mode_has_to_say_what_else_was_tried(unattended):
    assert shell(PUT) is None
    assert shell(UNTRIED) == 'ask'
    assert shell(UNTRIED + ' --tried ""') == 'ask'
    assert shell(UNTRIED + ' --tried --reason x') == 'ask'
    assert shell(REVERT) is None                                  # putting the original back needs no excuse


def test_put_has_to_be_told_what_else_was_tried_and_remembers_it(game, tmp_path, capsys):
    new = tmp_path / 'new.txt'
    new.write_text('ours')
    with pytest.raises(SystemExit):
        game_files.put(str(new), 'data/rules.txt', 'needed', '   ')
    assert (game / 'data' / 'rules.txt').read_text() == 'original' and game_files.changed() == []
    game_files.put(str(new), 'data/rules.txt', 'needed', 'every source in docs/evidence.md; no recording covers it')
    game_files.status()
    assert 'no recording covers it' in capsys.readouterr().out


# Reading the game, searching it and copying out of it must never stop a long job. Each of these names the game's folder, and each has a word or a
# sign that a text search takes for a write: a redirect to an output file, cp, unzip, tar, 7z, or a search word that looks like a delete.
READS = [
    'python kit/tools/binstrings.py "{g}/game.exe" --find hello > local/out.txt',
    'python kit/tools/binstrings.py "{g}/game.exe" --find install --grep "rd|del|rm"',
    'cat "{g}/data/rules.txt" >> local/notes.txt',
    'cat "{g}/data/rules.txt" | tee local/copy.txt',
    'grep -c x "{g}/data/rules.txt" > local/count.txt 2>&1',
    'cp "{g}/data/rules.txt" local/extracted/',
    'cp -r "{g}/data" local/extracted',
    'robocopy "{g}/data" local/extracted /e',
    'unzip "{g}/data.zip" -d local/extracted/x',
    'unzip -o "{g}/data.zip" -d local/extracted/x',
    'tar -xf "{g}/data.tar" -C local/extracted',
    '7z x "{g}/data.pak" -olocal/extracted',
    'Copy-Item -Destination local/extracted -Path "{g}/data/rules.txt"',
    'zip local/data.zip "{g}/data/rules.txt"',
    'cp local/backups/abc local/extracted/rules.txt',
]


@pytest.mark.parametrize('command', READS)
def test_reading_the_game_is_never_interrupted(game, command):
    assert shell(command.format(g=game)) is None


# Where a command PUTS things is what counts, wherever the game's folder is named.
CHANGES = [
    ('ask', 'cp x "{g}/data/"'),
    ('ask', 'echo x > "{g}/data/rules.txt"'),
    ('ask', 'cat "{g}/data/rules.txt" > "{g}/data/copy.txt"'),
    ('ask', 'unzip a.zip -d "{g}/data"'),
    ('ask', 'tar -xf a.tar -C "{g}"'),
    ('ask', '7z x a.7z -o"{g}/data"'),
    ('ask', '7z a "{g}/data/x.7z" local/x'),
    ('ask', 'zip "{g}/x.zip" local/x'),
    ('ask', 'mv "{g}/data/rules.txt" local/'),
    ('ask', 'touch "{g}/x"'),
    ('ask', 'mkdir "{g}/new"'),
    ('ask', 'dd if=x of="{g}/data/rules.txt"'),
    ('ask', 'Copy-Item -Path local/x -Destination "{g}/data"'),
    ('ask', 'cd "{g}" && echo x > out.txt'),
    ('ask', 'cp x local/backups/y'),
    ('deny', 'cd "{g}"; rm -rf *'),
    ('deny', 'bash -c "rm -rf \'{g}/data\'"'),
    ('deny', 'ls | xargs rm -rf "{g}/data"'),
    ('deny', 'find "{g}" -name x -delete'),
    ('deny', 'x="{g}"; rm -rf "$x/data"'),
    ('deny', 'rm -rf .'),
]


@pytest.mark.parametrize('answer, command', CHANGES)
def test_changing_the_game_still_asks_or_is_refused(game, answer, command):
    assert shell(command.format(g=game)) == answer


def test_a_script_that_only_reads_the_game_is_not_interrupted(game, tmp_path):
    scratch = tmp_path / 'temporary' / 'scratch.py'
    command = f"""cd "{project.ROOT}"; cat > {scratch} <<'EOF'
import sys
data = open(sys.argv[1], 'rb').read()
n = 0
while n < 3 and data:
    sys.stdout.write(str(data[:4]))
    del data
    n += 1
EOF
.venv/Scripts/python.exe -I {scratch} "{game}/data/rules.txt" hello 2"""
    assert shell(command) is None


@pytest.mark.parametrize('text', ['keep local files private', 'the backups are kept in local/backups/ and never deleted', 'delete the local copy'])
def test_editing_a_document_that_talks_about_local_or_backups_is_not_interrupted(game, text):
    assert shell(f"python - <<'EOF'\nopen('docs/x.md', 'w').write('{text}')\nEOF") is None


def test_code_that_writes_to_a_path_in_the_backups_is_still_seen(game):
    assert shell("python -c \"open('local/backups/abc', 'wb').write(b'x')\"") == 'ask'
    assert shell("python -c \"import shutil; shutil.rmtree('local/backups')\"") == 'deny'


def test_a_script_that_writes_the_game_is_seen_even_when_the_path_is_an_argument(game, tmp_path):
    scratch = tmp_path / 'temporary' / 'scratch.py'
    command = f"""cat > {scratch} <<'EOF'
import sys
open(sys.argv[1], 'wb').write(b'x')
EOF
python {scratch} "{game}/data/rules.txt" """
    assert shell(command) == 'ask'
    assert shell(f"python -c \"open(r'{game}/data/rules.txt', 'w').write('x')\"") == 'ask'
    assert shell(f"python -c \"import shutil; shutil.rmtree(r'{game}/data')\"") == 'deny'


def test_ordinary_work_is_not_interrupted(game):
    assert shell(f'ls "{game}/data" 2>/dev/null') is None
    assert shell(f'python kit/tools/binstrings.py "{game}/game.exe" --find hello 2>&1') is None
    assert shell('rm -rf build && cp a b > log.txt') is None
    assert shell('rm -rf local/dumps /usr/local/lib/x') is None
    assert shell('python kit/tools/game_files.py status') is None
    assert shell('git commit -m "explain backups"') is None


@pytest.mark.parametrize('written', ['C:\\\\Games\\\\Thing', 'c:/games/thing', '/c/Games/Thing', '/mnt/c/Games/Thing'])
def test_every_way_of_writing_a_windows_path_is_the_same(written):
    assert guard.plain(f'rm -r "{written}/x"') == 'rm -r "c:/games/thing/x"'


def test_the_guard_runs_as_a_hook_and_asks_when_it_breaks():
    script = os.path.join(os.path.dirname(guard.__file__), 'guard.py')

    def run(text):
        return subprocess.run([sys.executable, script], input=text, capture_output=True, text=True).stdout
    assert run(json.dumps({'tool_input': {'command': 'ls'}})) == ''
    assert json.loads(run('not json'))['hookSpecificOutput']['permissionDecision'] == 'ask'


def test_the_hook_is_switched_on():
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(guard.__file__))), '.claude', 'settings.json'), encoding='utf-8') as f:
        hooks = json.load(f)['hooks']['PreToolUse']
    assert any('guard.py' in h['command'] and {'Write', 'Edit', 'Bash', 'PowerShell'} <= set(e['matcher'].split('|')) for e in hooks for h in e['hooks'])


# --- other agents ----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize('command', ['git add -A', 'git add .', 'git add --all src', 'git add src . ', 'git commit -am "x"', 'git commit -a -m x', 'git commit --all -m x',
                                     'git stash', 'git stash pop', 'git reset --hard HEAD', 'git checkout -- .', 'git checkout .', 'git restore src/a.py', 'git clean -fd'])
def test_what_could_take_in_or_lose_other_peoples_work_asks(game, command):
    assert shell(command) == 'ask'


@pytest.mark.parametrize('command', ['git add src/a.py .gitignore', 'git add ./src/a.py', 'git commit -m "add all the things" -- src/a.py', 'git status', 'git stash list',
                                     'git restore --staged src/a.py', 'git checkout -b new', 'git diff -- src/a.py'])
def test_careful_use_of_git_is_not_interrupted(game, command):
    assert shell(command) is None


def as_subagent(**given):
    answer = guard.decide({'agent_id': 'a1', 'tool_input': given})
    return answer and answer[0]


def test_a_subagent_only_reads(game, tmp_path):
    home = tmp_path / 'project'
    assert as_subagent(file_path=str(home / 'notes' / 'research' / 'report.md')) is None
    assert as_subagent(file_path=str(tmp_path / 'temporary' / 'x')) is None
    assert as_subagent(file_path=str(home / 'src' / 'a.py')) == 'deny'
    assert as_subagent(file_path=str(home / 'notes' / 'RESUME.md')) == 'deny'
    assert as_subagent(command='git commit -m x -- a') == 'deny'
    assert as_subagent(command='git push') == 'deny'
    assert as_subagent(command='python kit/tools/boot.py up') == 'deny'
    assert as_subagent(command='git log --oneline') is None
    assert as_subagent(command='python kit/tools/boot.py status') is None
    assert shell('git commit -m x -- a') is None         # the main agent may
