# Usage: what the sessions spend against the plan limit

The plan has two limits: a 5-hour window and a 7-day window. All sessions of the
account draw from them. 

## Read it

- `python3 ~/.claude/skills/fanout/usage.py now`: the used % of each window, its
  reset, and a projection to the reset. The status line writes each change of the
  reading to `~/.claude/state/rate-limits.log`. Each session writes the figures of its
  own last response, so a stale figure can follow a newer one. The tool takes the
  highest figure of the window, because the used % only rises inside a window.
- **Extra resets.** The plan can give a reset that Claude Code does not report. Write each one in
  `USAGE_RESETS` in `rig.conf` (local time, comma list). `usage.py now` then
  plans to the next one ("resets … (USAGE_RESETS)", the per-day figure to it and after
  it), and counts the used % from the last one that passed. Delete an entry when it has
  passed and the week after it has started.
- `python3 ~/.claude/skills/fanout/usage.py sum SINCE UNTIL --by model|kind|session|day|tool`:
  token sums from the transcripts (UTC times), with the API list price as `$`. `--by
  tool` puts each call under the tools it called, in the main thread or a subagent.

## What one limit is

Measure your own plan with `usage.py sum`: the API list price of the week in which the
limit ran out is about 100% of a week.

- The limit does not weight the token classes as the API price does. A probe of six
  calls that were almost all cache writes moved the 5-hour figure more than the
  price predicts. Treat the dollar figure as an estimate for the usual mix (about
  60% cache reads).
- **Fable 5.2 draws the limit about 3.5× faster than Opus 5.5** for the same tokens (one
  probe of six calls).

## Budget rule for the coordinator

- **Load check before each start** (SKILL.md step 3, a restart, a review session): run
  `usage.py now`. If the 5-hour figure is over 60%, start no new session. Hold the
  start, write it in the ledger as `held: 5-hour <n>%`, and start it after the 5-hour
  reset that the tool prints. A restart of a session at its threshold is not held.
  Reason: a 5-hour limit stops every session at the same time.
- Before you start a session of the `deep` kind (OPEN.md), also check the weekly figure.
  If the weekly used % is higher than the part of the window that is gone ("window
  <n>% gone", to the next reset), do not start it: tell the user the figures and use
  `code`.
- If the projection is over 100% before the reset, say so in the next report to the
  user, with the day it gets to 100%.

## Fewer calls

- Each call sends the whole context again. At 190k of context, a call costs about $0.04
  before it does work. The number of calls is the cost, more than the size of one result.
- Read-only Bash commands (`sed`, `cat`, `grep`, `ls`), one after the other, are the
  largest part that you can avoid. Most of them read one file or one range.
- So read in few calls. Put the files and the ranges that you need now into one
  command: `sed -n 1,80p a.cpp; sed -n 200,260p b.cpp; grep -n X c.md`. Send
  independent tool calls (two Reads, a Read and a `git log`) in one message: one
  message is one call. Read the next range only when the first one tells you where.
- Read a skill file one time in a session, and keep what you need from it in your
  notes. A file you read is still in the context until a compaction.
