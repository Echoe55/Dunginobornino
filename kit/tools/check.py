"""Run every check: tests, code quality gates, project state. Git runs this before each commit (.githooks/), and GitHub on each push.

    python kit/tools/check.py

Fails if a test fails or a quality score is below its gate. With --commit, a failure only warns if that is what the owner prefers.
"""
import glob
import os
import subprocess
import sys

import preferences

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

NO_TESTS = 5        # pytest's exit code for a folder with no tests in it yet


def step(title, *cmd):
    print(f'\n== {title}', flush=True)
    return subprocess.run([sys.executable, *cmd], cwd=ROOT).returncode


def test_folders():
    """The kit's own tests, and those of each part that has any."""
    return ['kit/tests'] + [os.path.relpath(p, ROOT) for p in sorted(glob.glob(os.path.join(ROOT, 'src', '*', 'tests')))]


def main(args=()):
    tests = [f for f in test_folders() if step(f'Tests in {f}', '-m', 'pytest', '-q', '-p', 'no:cacheprovider', f) not in (0, NO_TESTS)]
    quality = step('Code quality', 'kit/tools/code_quality.py', '--check')
    step('Project', 'kit/tools/doctor.py')
    failed = [name for name, code in (('tests', tests), ('code quality', quality)) if code]
    print('\n' + (f"CHECKS FAILED: {', '.join(failed)}" if failed else 'CHECKS PASSED'))
    if failed and '--commit' in args and not preferences.is_on('block_failing_commits'):
        print('THIS WAS COMMITTED ANYWAY: the block_failing_commits preference is off')
        return 0
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
