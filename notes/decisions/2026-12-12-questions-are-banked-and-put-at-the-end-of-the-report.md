# Questions are banked and put at the end of the report

Date: 2026-12-12
Status: active

Refines `2026-12-11-skills-never-stop-to-ask-permission`: that entry said to park what only the owner may do; this gives every question the same home and says when the owner sees it. The rest of that entry stands.

## Decision

In unattended mode no question is asked while work waits on it. A question goes into the **question bank** with the default that was taken (`python kit/tools/questions.py add "..." --default "..."`), work carries on with that default, and the whole bank is put to the owner at the end of the report, numbered, each with its default, so that a reply can be "1 yes, 2 no, 3 your call".

- The bank is the section "Open questions for the owner" in `notes/RESUME.md`, so it survives a restart and is the same place the skills already pointed at. What only the owner can do (a command needing an administrator, an install, a certificate) is banked the same way, with the default "not done" and the command in `--undo`.
- A banked question must have a default. `questions.py add` refuses one without, because a question with no default is a question something waits for.
- Status messages at milestones carry no question. A subagent puts its questions, each with a default, under a "Questions" heading in its report, and the main agent banks them.
- The one question still allowed is the one nothing can start without (no game named and none found, Python missing), asked once in the first message before any long job.
- `doctor.py` prints how many are banked at the start of each session, so that the next report ends with them. When the owner answers, `questions.py done N`, and a decision entry if it chose a direction.

## Why (and what was rejected)

- MEASURED (the owner's own words, 2026-12-12): "unattended mode should also bank questions to ask at the end with its report, so making sure no questions block anything". Earlier replies of this session ended on questions ("want me to...?") that the rule already forbade; the bank gives them somewhere to go.
- Rejected: asking in the first message and carrying on, as `start` used to say. It still puts a question in front of the owner mid-run and invites waiting for it. Rejected: leaving the questions free-form in `RESUME.md`. Nothing guaranteed a default, an ordering or a place at the end of the report.
- Rejected: a hook that blocks a turn from ending on a question mark. A question in prose is sometimes a statement, and a false block during an unattended run costs the hours this exists to save.

## Consequence

- Tests (MEASURED, passing on 2026-12-12): `kit/tests/test_questions.py` (bank, list, answer, default required, hand-written bullets kept, doctor reminder) and `kit/tests/test_evidence.py` (the rules, the researcher agent, `CLAUDE.md` and the preference text all send questions to the bank).
- INFERRED: that agents follow it. The check is whether the first long run ends its report with the bank and has no question in a milestone message.
- With `unattended` off, the old behaviour returns: a skill may ask where it says to.
