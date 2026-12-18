"""How the owner likes to work: a few things that are on or off. Setup asks, and they can be changed at any time.

    python kit/tools/preferences.py                                show them
    python kit/tools/preferences.py set commit_and_push off        change one

What they mean is told to the AI at the start of every session. Safety is not a preference: there is no switch for changing the game's
files, installing programs, or changing this computer's settings without being asked.
"""
import collections
import os
import sys

import project

FILE = os.path.join(project.ROOT, 'kit', 'config', 'preferences.json')

# default, what a person is asked, and what the AI is told when it is on and when it is off
Option = collections.namedtuple('Option', 'default label on off')
OPTIONS = {
    'commit_and_push': Option(
        True, 'Commit and push automatically',
        'Commit and push each finished piece of work without asking, as .claude/rules/agents.md describes.',
        'Commit or push only when the owner asks. They are two separate questions.'),
    'keep_going': Option(
        True, 'Carry on to the next step without waiting for you',
        'Go from one step to the next without waiting. Stop only for a decision that is really the owner\'s.',
        'After each step say what was done and what is next, then wait.'),
    'helper_agents': Option(
        True, 'Use several agents at once (faster, but uses more of your plan)',
        'Use subagents for research whenever the work splits.',
        'Do not start subagents unless the owner asks for them.'),
    'match_original': Option(
        True, 'Match the original game exactly',
        'The original game decides what is right: no balance or feel changes unless the owner asks for that one.',
        'The owner is happy to differ from the original. Suggest changes freely, and write down each one that is made.'),
    'block_failing_commits': Option(
        True, 'Block commits that fail the tests or quality checks',
        'A commit that fails the checks is blocked. Fix it.',
        'A commit that fails the checks goes through with a warning. Tell the owner what failed.'),
    'plain_language': Option(
        True, 'Explain things without jargon',
        'Explain without jargon: the owner may not be technical.',
        'Technical detail is welcome.'),
    'unattended': Option(
        True, 'Never stop to ask: decide, bank the question with the default taken, carry on, and put the questions together at the end of the report',
        'Never stop to ask. Take the safe default, bank the question with it (python kit/tools/questions.py add), and carry on. What only the owner '
        'may do is banked the same way and skipped, never waited for. End every report with the bank (.claude/rules/unattended.md).',
        'A skill may stop and ask where it says to. Ask once, in one message, and say what is done meanwhile.'),
}


def load():
    """{name: on?} for every preference, with the default for any not chosen yet."""
    chosen = project.read_json(FILE)
    return {name: chosen[name] if isinstance(chosen.get(name), bool) else o.default for name, o in OPTIONS.items()}


def save(values):
    project.write_json(FILE, {name: values[name] for name in OPTIONS})


def is_on(name):
    return load()[name]


def told_to_ai():
    """One line for each preference, saying what to do."""
    return [f"{name} {'on' if on else 'OFF'}: {OPTIONS[name].on if on else OPTIONS[name].off}" for name, on in load().items()]


def change(name, text):
    if name not in OPTIONS or text not in ('on', 'off'):
        sys.exit(f"use: set <name> on|off, where the name is one of: {', '.join(OPTIONS)}")
    save({**load(), name: text == 'on'})


def main():
    args = sys.argv[1:]
    if len(args) == 3 and args[0] == 'set':
        change(*args[1:])
    elif args:
        sys.exit(__doc__)
    for name, on in load().items():
        print(f"  {'on ' if on else 'off'}  {name:<24}{OPTIONS[name].label}")


if __name__ == '__main__':
    main()
