# Usage: what the sessions spend against the plan limit

The plan has a 5-hour window and a 7-day window. All sessions of the account draw from both.

## Read it

`usage.py` is beside this file.

- `python3 usage.py now`: the used % of each window, its reset, and a projection to the reset. The figures come
  from the status lines (`~/.claude/state/rate-limits.log`).
- `python3 usage.py sum SINCE UNTIL --by model|kind|session|day|tool`: the token sums of the transcripts (UTC),
  with the API list price as `$`.
- **An extra reset** of the plan, which Claude Code does not report: write it in `USAGE_RESETS` in `rig.conf`
  (local time, comma list). Delete it when the week after it has started.

## What one limit is

Measure your own plan: the list price (`usage.py sum`) of a week in which the limit ran out is about 100% of a
week. It is an estimate for the usual mix, because the limit does not weight cache reads and writes as the price
does. In one probe, Fable drew the limit about 3.5 times faster than Opus for the same tokens.

## Budget rule

- **Before each start** (also a review session): run `usage.py now`. If the 5-hour figure is over 60%, hold the
  start, write `held: 5-hour <n>%` in the ledger, and start after the reset. A 5-hour limit stops every session at
  the same time. Do not hold a restart at a threshold.
- **Before the `deep` kind**, as a session or a subagent: also compare the weekly used % with the part of the
  window that is gone. If it is higher, do not start it. Tell the user the figures, and use `code`.
- If the projection is over 100% before the reset, tell the user the day on which it gets there.

## Fewer calls

The number of calls is the cost, because each one sends the whole context again.

- Put all the files and ranges that you need now into one command: `sed -n 1,80p a.cpp; sed -n 200,260p b.cpp`.
- Send independent tool calls in one message.
- Read a skill file one time in a session. It stays in the context until a compaction.
