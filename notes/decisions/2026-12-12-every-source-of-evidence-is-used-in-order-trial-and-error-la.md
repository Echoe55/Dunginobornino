# Every source of evidence is used in order, trial and error last

Date: 2026-12-12
Status: active

## Decision

Every investigation goes down one list of sources, cheapest first, with none skipped: recordings of the original, what the client sent us, the client's own log, what the game ships, what the project already knows, decompiled code and memory, public documentation and existing servers, a passive recording of the live service (Wireshark, mitmproxy), the owner's memory, and only then trial and error, which must say what the evidence predicts. The list is `docs/evidence.md`.

- Two tries of one kind that miss: take the next source, not a third variation.
- A ledger (one line per source: found, does not cover it, none exist, or parked) is kept from the first miss. "Cannot be determined" is allowed only when no row is blank.
- A source that needs the owner is parked with the exact request, and the next source is taken up the same turn.
- Recording the live service stays passive: our code sends the official servers nothing of its own, replays included. A proxy that records the owner's own play is allowed; one that edits or makes up requests is not. With anti-cheat only Wireshark is used.

## Why (and what was rejected)

An agent spent many hours on trial and error over something that one comparison with the recordings settled in minutes, once the owner said "compare with the pcaps". Nothing in the skills had told it to look there first, and the old list in `CLAUDE.md` was a single line that said "cheapest source first" without saying what to do when a source ran out.

Rejected: a longer "remember to check the recordings" line in `CLAUDE.md` alone. It fixes the one case that happened and leaves the shape of the fault (a source nobody opened) in place. Also rejected: a hook that blocks experiments until the ledger exists, because the guard cannot tell an experiment from any other command, and a false block during an unattended run costs the hours this is meant to save.

## Consequence

- `CLAUDE.md`, the `researcher` agent, `.claude/rules/agents.md`, `.claude/rules/unattended.md`, the playbook (39 to 42) and the skills `start`, `setup`, `diagnose`, `decode-traffic`, `connect`, `find-function`, `regression-test` and `feedback-batch` point at `docs/evidence.md`. `boot` and `shutdown` do not investigate and are unchanged. `kit/tests/test_evidence.py` fails when one of them stops pointing at it.
- `notes/RESUME.md` has an "Evidence we hold" section, and `python kit/tools/doctor.py` reports a recording in `local/captures/` that is not named there. It only prints, so it does not block a commit.
- INFERRED, not yet seen in a real run: that the wording changes behaviour. The first long investigation after this is the test; if a recording is skipped again, the fix is the wording or the briefing, not a lower bar.
- "Search only in this project, the game folder and the game's log folder" in `CLAUDE.md` is read as being about files on disk. Public sources (row 7) are web searches with nothing private in the query.
