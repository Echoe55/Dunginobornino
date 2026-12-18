---
name: feedback-batch
description: Work through a batch of tester feedback or bug reports. Use when the owner pastes or points at reports from players.
---
1. Make `local/feedback/<batch>/` (next number). Save the raw reports as `feedback.txt`, with logs and videos beside it. Copy `docs/feedback-checklist.md` in. Server logs get overwritten: copy them first.
2. Check each log's version against the build it is supposed to be from. Set the others aside.
3. Fill in one checklist line per report. Compare with earlier batches: is it a repeat?
4. Sort each item: does the report match what the original game did? If it asks for something the original did not do, do what the original did, and list it among the questions at the end, so the owner can overrule it.
5. Read the logs before theorising. For a video, cut it into frames with ffmpeg and look at them. Then set each report beside what the original did in every source there is (`docs/evidence.md`): its recordings and videos first. A report is a symptom; the recording says what correct looks like, and it is cheaper than a fix that is tried and tried again.
6. Fix: reproduce headlessly, see it fail, fix, see it pass, and keep that as a regression test (the `regression-test` skill). Then look for the same fault elsewhere.
7. Content-specific fixes go in that content's own file. Run `python kit/tools/check.py`.
8. Finish with counts (fixed and tested, fixed and untested, not found, questions), what the owner should test, and the question bank (`python kit/tools/questions.py list`).
