"""Plays back everything kept in regression/ and compares the replies. To add one: python kit/tools/regression.py keep --help"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
PART = os.path.dirname(HERE)
sys.path[:0] = [PART, os.path.join(os.path.dirname(os.path.dirname(PART)), 'kit', 'tools')]
import messages                                                 # noqa: E402  (these need the path above)
import regression                                               # noqa: E402


def replay(recorded):
    """The same conversation, with our replies as they are now."""
    client, talk = {}, []
    for direction, data in recorded:
        if direction == 'received':
            talk.append(['received', data])
            messages.receive(bytes.fromhex(data), lambda answer: talk.append(['sent', answer.hex()]), client)
    return talk


@pytest.mark.parametrize('name, case', regression.cases(HERE))
def test_still_works(name, case):
    wrong = regression.differences(case['messages'], replay(case['messages']))
    assert not wrong, f"{case['why']}: " + '; '.join(wrong)
