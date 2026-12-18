"""Questions are banked with the default that was taken, and listed at the end of a report (kit/tools/questions.py)."""
import doctor
import pytest
import project
import questions

RESUME = """# Where things stand

## Now

Nothing.

## Open questions for the owner

None.

## Built but not tested

- something
"""


@pytest.fixture
def resume(tmp_path, monkeypatch):
    monkeypatch.setattr(project, 'ROOT', str(tmp_path))
    (tmp_path / 'notes').mkdir()
    file = tmp_path / 'notes' / 'RESUME.md'
    file.write_text(RESUME, encoding='utf-8', newline='')
    return file


def test_a_question_is_banked_with_its_default_and_the_none_goes(resume):
    assert questions.add('Which game?', 'the newest installed one', affects='setup', undo='run setup with --game') == 1
    text = resume.read_text(encoding='utf-8')
    assert '- Which game? Default taken: the newest installed one. Affects: setup. To overturn: run setup with --game.\n' in text
    assert 'None.' not in text.split('## Built but not tested')[0].split('## Open questions for the owner')[1]
    assert text.endswith('## Built but not tested\n\n- something\n')               # the sections after it are untouched


def test_the_bank_is_listed_numbered_for_the_end_of_a_report(resume):
    assert questions.listing() == 'no open questions'
    questions.add('First?', 'yes')
    questions.add('Second?', 'no')
    assert questions.listing() == '1. First? Default taken: yes.\n2. Second? Default taken: no.'
    assert questions.count() == 2


def test_an_answered_question_is_taken_out_and_the_placeholder_comes_back(resume):
    questions.add('First?', 'yes')
    questions.add('Second?', 'no')
    assert questions.done(1) == 'First? Default taken: yes.'
    assert questions.items() == ['Second? Default taken: no.']
    questions.done(1)
    assert resume.read_text(encoding='utf-8') == RESUME


def test_a_question_without_a_default_is_refused_because_something_would_wait_for_it(resume):
    with pytest.raises(SystemExit):
        questions.add('Which game?', '  ')
    with pytest.raises(SystemExit):
        questions.done(3)
    assert resume.read_text(encoding='utf-8') == RESUME


def test_bullets_written_by_hand_count_and_other_text_in_the_section_is_kept(resume):
    resume.write_text(RESUME.replace('None.', 'Written by hand:\n- a hand-written one'), encoding='utf-8', newline='')
    assert questions.count() == 1
    questions.add('More?', 'no')
    text = resume.read_text(encoding='utf-8')
    assert 'Written by hand:\n- a hand-written one\n- More? Default taken: no.\n' in text


def test_the_last_section_can_be_the_bank(resume):
    resume.write_text('## Open questions for the owner\n\nNone.\n', encoding='utf-8', newline='')
    questions.add('Last?', 'yes')
    assert resume.read_text(encoding='utf-8') == '## Open questions for the owner\n\n- Last? Default taken: yes.\n'


def test_a_project_without_the_section_stops_with_a_message_and_counts_zero(resume):
    resume.write_text('# nothing here\n', encoding='utf-8', newline='')
    with pytest.raises(SystemExit):
        questions.add('Q?', 'yes')
    assert questions.count() == 0


def test_the_doctor_reminds_whoever_starts_that_questions_are_waiting(resume):
    assert doctor.waiting_questions() is None
    questions.add('Q?', 'yes')
    assert doctor.waiting_questions() == '1 question for the owner is banked in notes/RESUME.md: put it at the end of your report (python kit/tools/questions.py list)'
    questions.add('R?', 'no')
    assert doctor.waiting_questions().startswith('2 questions for the owner are banked')
