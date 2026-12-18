import types

import check
import guard
import main
import preferences
import project
import pytest


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(preferences, 'FILE', str(tmp_path / 'preferences.json'))
    monkeypatch.setattr(project, 'load', lambda: {'engine': {'engine': 'native'}})


def test_everything_is_on_until_chosen_otherwise(home):
    assert all(preferences.load().values()) and preferences.is_on('commit_and_push')


def test_a_choice_is_remembered_and_told_to_the_ai(home):
    preferences.change('commit_and_push', 'off')
    assert [n for n, on in preferences.load().items() if not on] == ['commit_and_push']
    assert any(line.startswith('commit_and_push OFF: Commit or push only when') for line in preferences.told_to_ai())
    preferences.change('commit_and_push', 'on')
    assert preferences.is_on('commit_and_push')


def test_not_stopping_to_ask_is_the_default_and_is_told_to_the_ai(home):
    assert preferences.is_on('unattended')
    assert any(line.startswith('unattended on: Never stop to ask.') for line in preferences.told_to_ai())
    preferences.change('unattended', 'off')
    assert any(line.startswith('unattended OFF: A skill may stop and ask') for line in preferences.told_to_ai())


@pytest.mark.parametrize('name, value', [('no_such_thing', 'on'), ('keep_going', 'maybe')])
def test_a_mistake_changes_nothing(home, name, value):
    with pytest.raises(SystemExit):
        preferences.change(name, value)
    assert all(preferences.load().values())


def test_a_broken_value_is_not_taken_as_a_choice(home):
    project.write_json(preferences.FILE, {'keep_going': 'no', 'made_up': False})
    assert all(preferences.load().values()) and set(preferences.load()) == set(preferences.OPTIONS)


def shell(command):
    answer = guard.decide({'tool_input': {'command': command}})
    return answer and answer[0]


def test_pushing_follows_the_choice(home):
    assert shell('git push') is None and shell('git push -u origin HEAD') is None
    preferences.change('commit_and_push', 'off')
    assert shell('git push') == 'ask'


@pytest.mark.parametrize('command', ['git push --force', 'git push -f origin main', 'git push --force-with-lease', 'git push origin +main', 'git push origin :old',
                                     'git push --delete origin x', 'git push --mirror', 'git push https://example.com/x.git main'])
def test_a_push_that_could_destroy_or_go_elsewhere_always_asks(home, command):
    assert shell(command) == 'ask'


def test_nothing_is_pushed_by_itself_before_the_project_is_set_up(home, monkeypatch):
    monkeypatch.setattr(project, 'load', lambda: {'engine': None})
    assert shell('git push') == 'ask'


def test_the_ai_cannot_choose_for_the_owner(home):
    assert shell('python kit/tools/preferences.py set commit_and_push on') == 'ask'
    assert shell('python kit/tools/preferences.py') is None
    assert guard.decide({'tool_input': {'file_path': preferences.FILE}})[0] == 'ask'


@pytest.mark.parametrize('blocking, committing, code', [('on', True, 1), ('on', False, 1), ('off', True, 0), ('off', False, 1)])
def test_whether_a_failure_blocks_a_commit(home, monkeypatch, blocking, committing, code):
    preferences.change('block_failing_commits', blocking)
    monkeypatch.setattr(check, 'step', lambda *a: 1)
    assert check.main(['--commit'] if committing else []) == code


def test_setup_asks_and_takes_several_changes_at_once(home, monkeypatch):
    monkeypatch.setattr(main, 'ask', lambda *a: '1 3')
    main.choose_preferences(types.SimpleNamespace(yes=False, off=None))
    assert [n for n, on in preferences.load().items() if not on] == ['commit_and_push', 'helper_agents']


def test_setup_without_questions(home):
    main.choose_preferences(types.SimpleNamespace(yes=True, off='commit_and_push+keep_going'))
    assert [n for n, on in preferences.load().items() if not on] == ['commit_and_push', 'keep_going']
    main.choose_preferences(types.SimpleNamespace(yes=True, off=None))
    assert not preferences.is_on('keep_going')          # running setup again keeps what was chosen
    with pytest.raises(SystemExit):
        main.choose_preferences(types.SimpleNamespace(yes=True, off='typo'))
