# Testing

A custom server grows one fix at a time, for years, and each fix can quietly break something that worked. The quality gates keep the code tidy, but they cannot tell whether it still works. That takes a regression suite: a growing collection of small proofs that what worked yesterday works today.

## The rules

- **Every fixed bug leaves a test behind.** It fails before the fix and passes after. If it did not fail first, it has not been shown to test anything.
- **The same bug twice means the test was wrong.** Fix the test before fixing the bug again.
- **The original game decides what is right.** Expected results come from a recording, a memory dump, the game's own data or, last, its decompiled code, labelled MEASURED, DECOMPILED or INFERRED (`docs/evidence.md`). A test copied from what our server does now only proves that it has not changed, so say which kind it is.
- **No person needed.** If it takes someone playing the game, it will not be run. Build whatever it takes to run one thing without the game, as early as possible: nothing else speeds the project up as much.
- **A test that could not run has not passed.** No data, nothing found and "skipped" have to be loud.
- **A failing test is fixed or explained, never switched off.** Expected results are changed only when the change was intended, on their own, with the reason in the commit.

## What to test, cheapest first

1. **Pure rules:** damage sums, shop prices, level tables. Ordinary unit tests, thousands a second. Keep rules apart from networking, so that this stays possible.
2. **Messages:** a request or packet goes in, and the right answer comes out. This is what the kept recordings below are.
3. **One thing on a real server:** one ability, item or enemy, in an empty world with no game client. Start the server, place it, use it, check what happened.
4. **A whole match, with bots:** does it start, run and end? Few of these, as they are slow.
5. **A person:** only what cannot be measured, such as feel, looks and sound. Tell them exactly what to try.

When something breaks, add the test at the cheapest level that could have caught it.

## The regression suite

**For `web` and `raw` parts,** keep anything that works, straight from the log:

    python kit/tools/regression.py keep login a-player-can-log-in --why "nobody could play" --match "POST /login"

From then on it is played back before every commit. A changed answer says what changed and where. If the change was meant, `--replace`. Fields that differ every time, such as dates, go in `--ignore`.

**For a match server,** build the same thing in its own engine:

- **Record:** a few seconds of real play, with the starting state (who, where, level, items), what was pressed and when, and what came of it.
- **Replay:** set up the same state with no client, press the same things, and compare.
- **Compare what matters:** what was hit, for how much, what appeared and what ended. Allow a little for timing. Leave out what is bound to differ.
- **Check the setup first.** If the starting state is not as it was recorded, say "could not be set up" and not "failed": everything after that means nothing.
- **Name the first difference,** in time order. The rest usually follow from it.

The best recordings come from testers: a way to record the last few seconds, from inside the game, turns "it feels wrong" into a test.

## How much is enough?

Not a percentage. Aim for this, in order:

1. **The way in:** starting up, logging in, reaching a game. When this breaks nobody can play.
2. **Everything that has ever broken.**
3. **One test for every feature, and every hero, map and item:** it loads, it does its main thing, and it ends. `python kit/tools/untested.py` lists those with none.
4. **Shared rules,** since everything relies on them.

Then go deeper wherever bugs keep turning up.

A sweep is worth building early: one test that runs over every hero, item or map automatically, including those added later. It finds in minutes what players would report one at a time.

## Keeping it useful

- **Fast.** What runs before a commit should take under a minute. Put slow tests in a separate command, run before each release and after a change to anything shared.
- **Steady.** A test that fails now and then teaches everyone to ignore failures. Find out why it does, or remove it. Never just run it again.
- **Alone.** No test relies on another, on the order, or on what is left over from last time.
- **Clear.** The name says what works: `a-player-can-log-in`. A failure should make sense to somebody who has never seen the test.
- **Private.** Real recordings hold logins. Only cleaned ones are committed.

## Before a release

The whole suite passes on the build that will be sent out. What has no test and was changed is listed in the notes as "needs testing".
