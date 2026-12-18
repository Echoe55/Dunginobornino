"""The rule that every source of evidence is used, in order (docs/evidence.md), and that the places which investigate say so."""
import os
import re

import doctor
import preferences
import project
import pytest

SKILLS = ('start', 'setup', 'diagnose', 'decode-traffic', 'connect', 'find-function', 'regression-test', 'feedback-batch')
POINT_AT_THE_LIST = [f'.claude/skills/{s}/SKILL.md' for s in SKILLS] + [
    'CLAUDE.md', '.claude/agents/researcher.md', '.claude/rules/agents.md', '.claude/rules/unattended.md', 'docs/playbook.md']


def read(relative):
    with open(os.path.join(project.ROOT, relative), encoding='utf-8') as f:
        return f.read()


@pytest.mark.parametrize('file', POINT_AT_THE_LIST)
def test_everything_that_investigates_points_at_the_list_of_sources(file):
    assert 'docs/evidence.md' in read(file), f'{file} never sends the reader to docs/evidence.md'


def test_the_list_names_the_recordings_the_proxies_and_trial_and_error_last():
    text = read('docs/evidence.md')
    for needle in ('local/captures', 'local/logs', 'Wireshark', 'mitmproxy', 'anti-cheat', 'ledger', 'Trial and error'):
        assert needle in text, f'docs/evidence.md does not mention {needle!r}'
    assert text.index('local/captures') < text.index('Trial and error on our own server'), 'recordings must come before trial and error'
    assert 'sends the official servers nothing of its own' in text, 'the live proxy must stay passive (CLAUDE.md, hard limits)'


def test_every_file_the_list_points_at_exists():
    paths = re.findall(r'`((?:docs|kit|notes|\.claude)/[\w./-]+\.\w+)`', read('docs/evidence.md'))
    assert len(paths) >= 5
    assert [p for p in paths if not os.path.exists(os.path.join(project.ROOT, p))] == []


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setattr(project, 'ROOT', str(tmp_path))
    (tmp_path / 'notes').mkdir()
    (tmp_path / 'notes' / 'RESUME.md').write_text('## Evidence we hold\n- login.pcapng: a cold start and the login\n', encoding='utf-8')
    return tmp_path


def make(root, *names):
    folder = root / 'local' / 'captures'
    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(b'x')


def test_a_recording_that_notes_never_mention_is_reported(root):
    make(root, 'login.pcapng', 'shop.mitm', 'menus/friends.har', 'readme.txt')
    assert doctor.unlisted_recordings() == [
        'a recording is not listed under "Evidence we hold" in notes/RESUME.md: local/captures/menus/friends.har',
        'a recording is not listed under "Evidence we hold" in notes/RESUME.md: local/captures/shop.mitm']


def test_nothing_is_reported_when_every_recording_is_listed_or_there_are_none(root):
    assert doctor.unlisted_recordings() == []
    make(root, 'login.pcapng')
    assert doctor.unlisted_recordings() == []


def test_the_order_puts_memory_dumps_before_decompiling_and_game_files_last():
    text = read('docs/evidence.md')
    order = [text.index(x) for x in ('A memory dump of the running game', 'Decompiled native code', 'Trial and error on our own server', 'A change to one of the game')]
    assert order == sorted(order), 'memory dumps, then decompiling, then trial and error, then a game-file change'


@pytest.mark.parametrize('file', ['CLAUDE.md', '.claude/rules/safety.md', '.claude/rules/unattended.md', '.claude/skills/connect/SKILL.md', 'AGENTS.md', 'docs/evidence.md'])
def test_changing_a_game_file_is_called_the_last_resort_wherever_it_is_allowed(file):
    assert 'last resort' in read(file).lower(), f'{file} does not say that changing a game file is the last resort'


@pytest.mark.parametrize('file', ['CLAUDE.md', '.claude/agents/researcher.md', '.claude/rules/code.md', 'docs/evidence.md', 'docs/playbook.md'])
def test_claims_are_labelled_measured_decompiled_or_inferred(file):
    text = read(file)
    assert all(label in text for label in ('MEASURED', 'DECOMPILED', 'INFERRED')), f'{file} does not name all three labels'


def test_decompiling_is_the_last_resort_of_investigation_and_a_dump_comes_first():
    skill = read('.claude/skills/find-function/SKILL.md')
    assert 'last resort' in skill.lower() and skill.index('Dump first') < skill.index('Find an anchor')


def notes(root, **files):
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')


def test_a_decision_or_research_note_with_no_label_is_reported(root):
    notes(root, **{'notes/decisions/a.md': '## Why\nbecause\n', 'notes/research/b.md': 'MEASURED: from the dump', 'notes/research/deep/c.md': 'INFERRED: a guess',
                   'notes/decisions/d.md': '<!-- Label each claim MEASURED, DECOMPILED or INFERRED -->\n## Why\n\n', 'notes/research/e.c': 'int main(){}'})
    assert doctor.unlabelled_notes() == [
        'notes/decisions/a.md has no MEASURED, DECOMPILED or INFERRED label (docs/evidence.md)',
        'notes/decisions/d.md has no MEASURED, DECOMPILED or INFERRED label (docs/evidence.md)']


@pytest.mark.parametrize('file', ['CLAUDE.md', '.claude/rules/architecture.md', '.claude/rules/safety.md', 'docs/parts/match-server.md', 'docs/parts/launcher.md'])
def test_assets_are_loaded_straight_from_the_games_own_files_and_not_copied(file):
    assert "straight from the game's own files" in read(file), f"{file} does not say that the server loads straight from the game's own files"


@pytest.mark.parametrize('file', ['CLAUDE.md', '.claude/rules/unattended.md', '.claude/rules/owner.md', '.claude/skills/start/SKILL.md', '.claude/agents/researcher.md'])
def test_questions_are_banked_with_a_default_and_never_asked_while_work_waits(file):
    text = read(file)
    assert 'questions.py' in text or 'Questions' in text, f'{file} does not send questions to the bank (kit/tools/questions.py)'


def test_the_unattended_rule_ends_every_report_with_the_bank_and_the_preference_says_so():
    assert 'End every report with the bank' in read('.claude/rules/unattended.md')
    assert 'questions.py add' in preferences.OPTIONS['unattended'].on and 'end of the report' in preferences.OPTIONS['unattended'].label
