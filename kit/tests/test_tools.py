import os
import types

import binstrings
import code_quality as q
import decision
import dump_module
import pytest
import verify_move

CFG = {'content_dirs': ['src/*/content'], 'aliases': {'ice_mage': ['Frosty']}}


def test_binstrings_finds_both_encodings():
    data = b'..hello..' + 'hello'.encode('utf-16-le')
    assert [e for _, e in binstrings.find(data, 'hello')] == ['ascii', 'utf16']
    assert {t for _, _, t in binstrings.strings(b'\0abcdef\0\0' + 'uvwxyz'.encode('utf-16-le'), 6)} == {'abcdef', 'uvwxyz'}


def test_decisions_are_one_file_each(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(decision, 'FOLDER', str(tmp_path))
    decision.new('First way!', None)
    first = capsys.readouterr().out.strip().removeprefix('notes/decisions/')
    decision.new('Second way', first)
    assert len(os.listdir(tmp_path)) == 2
    decision.show('')
    listed = capsys.readouterr().out
    assert 'First way! [superseded by ' in listed and 'Second way [active]' in listed
    with pytest.raises(SystemExit):
        decision.new('Third way', first)            # already superseded


def test_dump_pages_and_runs(tmp_path):
    f = tmp_path / 'd.bin'
    f.write_bytes(bytes(0x1000) + b'x' * 0x2000)
    assert dump_module.pages(f) == ({1, 2}, 3)
    assert dump_module.runs({1, 2, 5}) == [[1, 3], [5, 6]]


def test_content_names_come_from_files_and_aliases():
    units = q.content_units(['src/web/content/ice_mage.py', 'src/web/content/_example.py', 'src/web/core/app.py'], CFG)
    assert units == {('ice', 'mage'): 'ice_mage', ('frosty',): 'ice_mage'}


@pytest.mark.parametrize('token, named', [('IceMageFix', True), ('"ice_mage"', True), ('bFrostyDash', True), ('ICE_MAGE', True), ('iceman', False), ('mage', False)])
def test_whole_names_only(token, named):
    units = {('ice', 'mage'): 'ice_mage', ('frosty',): 'ice_mage'}
    assert bool(q.named_units(token, units)) is named


def test_sites_ignore_comments_and_sentences():
    units = {('ice', 'mage'): 'ice_mage'}
    text = '# ice_mage\nx = "a message about ice_mage"\nif hero == "ice_mage": pass\n'
    assert [s.line for s in q.sites(text, 'src/web/core/a.py', units, [])] == [3]
    assert [s.line for s in q.sites('// ice_mage\nif (h == "ice_mage") {}', 'a.cpp', units, [])] == [2]


def test_python_complexity():
    fs = q.python_functions('def f(a):\n    if a and a > 1:\n        return 1\n    for x in a:\n        pass\n', 'a.py')
    assert [(f.name, f.complexity) for f in fs] == [('f', 4)]


@pytest.mark.parametrize('code, names', [
    ('namespace A { class B { void f() { if (x) { } } int g() const { return 1; } }; }', ['f', 'g']),
    ('public class P { public int Go(int a) { return a > 0 ? 1 : 2; } }', ['Go']),
    ('const go = async (a) => { if (a) { } };\nfunction h() { }', ['go', 'h']),
    ('pub fn go(a: i32) -> i32 { match a { _ => 1 } }', ['go']),
    ('static const int T[] = { 1, 2 };\nvoid f() { }', ['f']),
])
def test_brace_functions(code, names):
    assert [f.name for f in q.brace_functions(code, 'a.x')] == names


def test_scoring_nothing_is_refused(monkeypatch):
    monkeypatch.setattr(q, 'load_config', lambda: {**CFG, 'roots': ['no_such_folder'], 'exclude': []})
    with pytest.raises(SystemExit):
        q.measure()


def test_a_low_score_raises_the_alert(capsys, monkeypatch):
    gates = {'separation': 8.0, 'complexity': 9.0}
    good = {'SCORE separation': 8.0, 'SCORE complexity': 9.0}
    monkeypatch.setattr(q, 'load_gates', lambda: gates)
    assert q.problems(good, gates) == []
    assert q.problems({**good, 'functions whose names say nothing': 1}, gates)
    assert q.problems({'SCORE separation': 8.0}, gates)         # a score that has gone missing is not a pass
    assert q.check({**good, 'SCORE separation': 7.9}) == 1
    assert 'CODE QUALITY ALERT: separation is 7.9' in capsys.readouterr().out


def test_gates_cannot_be_lowered(monkeypatch):
    committed = types.SimpleNamespace(returncode=0, stdout='{"separation": 8.0}')
    monkeypatch.setattr(q.subprocess, 'run', lambda *a, **k: committed)
    assert q.lowered_gates({'separation': 8.0}) == q.lowered_gates({'separation': 9.0}) == []
    assert q.lowered_gates({'separation': 7.0}) and q.lowered_gates({})


@pytest.mark.parametrize('name, says_nothing', [('handlePart2', True), ('load_part_two', True), ('FunctionA', True), ('step_3', True), ('doStuff', True), ('applyDamage', False),
                                                ('find_games', False), ('next_steps', False), ('stepThroughWall', False), ('depart', False)])
def test_names_have_to_say_something(name, says_nothing):
    assert q.says_nothing(name) is says_nothing


BEFORE = 'void f() {\n  a = 1; // why\n  if (b) return;\n  callC();\n}\n'


def test_moved_code_is_told_from_changed_code():
    moved = 'void g() {\n  callC();\n}\nvoid f() {\n    a = 1;\n  if (b) return;\n  g();\n}\n'
    assert verify_move.compare({'a.cpp': BEFORE}, {'b.cpp': moved}) == ([], [])
    assert verify_move.compare({'a.cpp': BEFORE}, {'a.cpp': moved.replace('a = 1', 'a = 2')}) == ([('a.cpp', 'a = 1;')], [])
    assert verify_move.compare({'a.cpp': BEFORE}, {'a.cpp': moved.replace('if (b) return;', 'if (h()) return;')}) == ([], [('a.cpp', 'if (b) return;')])


def test_no_markdown_link_is_broken():
    import re
    root = q.ROOT
    broken = []
    for folder, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ('local', '.venv', '.git', '.pytest_cache')]
        for n in (n for n in names if n.endswith('.md')):
            with open(os.path.join(folder, n), encoding='utf-8') as f:
                for target in re.findall(r'\]\((?!https?:|#)([^)#]+)', f.read()):
                    if not os.path.exists(os.path.join(folder, target)):
                        broken.append(f'{n}: {target}')
    assert not broken
