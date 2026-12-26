# The watch of PRs and tickets

One loop polls for all of it. The coordinator runs it. Without a fanout, the session that the user
talks to runs it.

- **Reviewed PRs**: open PRs of other authors that the user reviewed, in any repo (this file).
- **Own PRs**: the user's open PRs → [WATCH-OWN.md](WATCH-OWN.md).
- **Tickets** → [WATCH-TICKETS.md](WATCH-TICKETS.md).

## The loop

Run it as a background Bash command. The local rules can add a command to the probe.

    waitfor -t 12h -e 15m --probe-timeout 10m --until 'out=$(rig tracker poll --quiet 2>&1); printf "%s\n" "$out"; [ -n "$out" ]'

1. Before you start it, make sure that no other loop runs: `pgrep -fl 'tracker [p]oll'`.
2. It exits 0 with the lines of the first poll that has an event, a note or an error. Act on each
   line, and write it in the ledger.
3. Start the command again. Exit 1 means 12 h with no event: also start it again.

- Keep `--probe-timeout 10m`: one poll over other hosts takes up to 2 min, and the default limit
  (60 s) stops it each time.
- Do not use a Monitor. It ends within an hour, and each new start reads your whole context again.
- `closable: true` (no PR is left to watch) needs no action. The loop continues, and the next PR
  joins by itself.

Done when: each line is in the ledger and has its action, and one loop runs.

**Ledger line**, one for each event:

    pr-watch | <repo>#<n> | <EVENT> | <path:line> | <gist, 25 words at most> | <draft path or —>

**Files**, in `<hub>/.fanout/pr-watch/`: `watched.txt` and `dropped.txt` (PRs), `tickets.txt` and
`tickets-dropped.txt`, `state.json`, `resolved.md`, `drafts/`, and `events.log`. If you think that a
loop lost an event, read the end of `events.log`. A poll that was stopped reports its events again,
so one event can be there two times.

**Join and leave.** Each poll adds the PRs that the user reviewed. `rig tracker add REPO#N` adds one
that the search does not find. `rig tracker drop REPO#N` stops the watch of one until an `add`. A PR
leaves when it merges or closes.

## Reviewed PRs

In scope: only the threads that the user opened. The threads of others, and comments on the PR
itself, are out.

| Event | Do |
|---|---|
| `push-touches`, `reply` | § Resolve a thread |
| `approval-dismissed` | APPROVE.md § Dismissed APPROVE |
| `all-resolved` (each thread of the user is resolved, and the head has no APPROVE of theirs) | APPROVE.md § Clean round |
| `resolved` (by the author), `closed` | the ledger only |
| `conflicting` | the ledger only: the author merges the base |

## Resolve a thread

Only a thread that the user opened. Judge it as SKILL.md § Judge a thread says. A reply alone never
settles it.

- **Fixed**, by the author's commits.
- **Moot**: the author's reply says why the finding does not hold, and the code that you read
  confirms it.

For these two: `rig tracker resolve <repo>#<n> <thread> --reason '<sha>: <what changed, or why it is
moot>'`. It needs a standing OK of the local rules, else the user's word. Write `RESOLVED` in the
ledger.

**Each other thread is `NEEDS-USER`**: a partial fix, a fix that the code does not confirm, a reply
that disagrees, defers or asks, a product question, or another reviewer's open point in the same
thread. Draft an answer in `drafts/<n>-<thread>.md` when one is due. Open a review session on the PR
with the thread as its input (REVIEW.md § 1), and send the user its notice line.

Done when: each `push-touches` and `reply` ended in a `resolved.md` line, or in a `NEEDS-USER` line
with its notice.

## Conflicts

The watch reports `conflicting` for each PR that it covers, one time for each new conflict. A
conflict that is there at the first poll counts. GitHub computes the state late: `UNKNOWN` keeps the
last known state, and the next poll reads the result. On a stacked PR, `base` names the parent
branch.
