# Managing the sessions

For the coordinator. A message to a session: [MESSAGES.md](MESSAGES.md). Your own handoff and a resume:
[HANDOFF.md](HANDOFF.md).

## Ledger

`<hub>/.fanout/FANOUT.md` is the one source of truth of the fanout: one for each machine, for all repos.
Update it **in the same turn** as each send and each batch of replies.

```markdown
# Fanout — <repo>, started <date>
Coordinator: <your ListAgents name>   Pane: <your %ID>   tmux session: <S>   Tokens (at): <n>k (<time>)
Coordinator number: <n of the newest coordinator's name, 0 after a weekly cleanup>
Token threshold: sessions 200k, coordinator 280k
Hosts: <only with remote rows: HOST: clone <path>, psmux session <S>; outbox read: KEY <n>, …>

## Sessions
| Key | Host | Window | Pane | Branch | Kind | State | Ticket status | Tokens (at) |
|---|---|---|---|---|---|---|---|---|

## Requests
### R1 <date time> — <one-line purpose: an action request, a session start or close>
Asked: <who asked, and the exact text or a pointer to it>
Done: <what the coordinator did, and the answer it sent>

## Handoff
<empty; filled only by a coordinator that hands over (HANDOFF.md § Coordinator handoff)>
```

- `Key`: `KEY [ref]` for a local session (MESSAGES.md § Addressing), `KEY` alone for a remote one.
- `Host`: `local`, or the ssh host.
- `Kind`: OPEN.md § Session kinds. It sets the flags of a restart. Other flags go with it: `code (opus/max)`.
- `State`: `live`, then the state of the end report (`live, WAIT <date>`), or `closed <date>`. A hook
  reads `live`, so it comes first.
- Copy the text of a reply as it is. A later request never changes the rows of an earlier one.
- **A live ledger on another host**: the first line of the frozen local copy is `Live ledger: <HOST>
  <path of FANOUT.md there>`. Then write each line to the live one through `winssh`. The hooks follow
  that line. A host that does not answer gives no standing OK and no token check.

## Token check

`fanout tokens S %PANE...` reads the figure of each session's status line and does not disturb it. Run it
for each session and your own pane before a notice to many sessions, on each action request, and at the
end of each turn that answers the user. Write the figures in the ledger.

The thresholds are **200k for a ticket session** and **280k for the coordinator**, unless the ledger has
other values. A handoff must come before the auto-compaction (near 367k with the 400K window), else a
summary replaces it. The threshold of a session is lower, because each call sends the whole context again.

| Figure | Do |
|---|---|
| a session at or over its threshold | no new work for it. Put `⚠ <KEY> at <n>k` above each table that you show, and restart it (§ Restart), with no ask |
| less than 50k under | write the figure beside the key |
| your own at or over the threshold | hand over now, before all other work (HANDOFF.md § Coordinator handoff) |
| no figure | write `?` and read again at the next check |

A hook applies the same thresholds, if the machine has it. During a turn it only tells the session, and
again after each 20k. At a stop it holds the session one time until it hands off, and it holds a coordinator
until `## Handoff` says `Delegated by <its name>` or the `Coordinator:` line names another session. It tells
a subagent at 120k to return its report.

## A usage limit

This is not a question for the user. When you run again, send each session that the limit stopped:
"continue: <its next step from the ledger>". If the limit is still on, send it again after the reset time
that the session names.

## Restart

A full session hands off to a new one in the same pane and session folder. Do it at a **safe point**: no
background work that `/exit` would kill (a build, a test or VM run, a long download).

1. Send it a message with `notify_when_idle: true`:
   - `ralph`: "Hand off now, as RALPH.md § Handoff says."
   - another kind: "Restart coming (<why>). If background work of yours still runs, reply `KEY | BUSY |
     <what> | <minutes left>` now, and hand off after it reports. To hand off: write
     `.spec/KEY/handoff.md` as `fanout` HANDOFF.md § Write a handoff says, send the end report with the
     state `HANDED-OFF`, then stop."

   On `BUSY`, record it and wait. If more than 30 minutes are left, or the session passes 600k, type
   `/compact` into its pane with `fanout send`: it keeps the background work alive.
2. On `HANDED-OFF` from `ralph`, do nothing: its hook ends the session and `ralph` starts the new one.
   From another kind, make sure that the handoff is on disk, then run `fanout send S %PANE /exit`. If a dialog says that
   background work runs, only monitors or schedules are left: send `1` and Enter.
3. If the pane has a shell and no `ralph`: fetch, then `fanout start --kind <its kind> S %PANE 'ralph
   KEY'`. It continues from `PROGRESS.md` and `PROMPT.md`.

**A stuck session** (RALPH.md § Stuck) goes up a level by itself: do not restart it for that. If it sends
`KEY | NEED | deep | <why>`, do USAGE.md § Budget rule. Tell it to write its handoff entry with no `HANDOFF`
file, so that `ralph` ends too. Then send `/exit` and do step 3 with `--kind deep`. Go back to its own kind in
the same way when the step is done.

Done when: the pane shows the new session at work, and the ledger has its new figure.

## Close a done session

A session is **settled** when `.spec/KEY/DONE` exists, each question it asked has an answer, none of your
requests waits on it, nothing of it waits unpushed, and the finish gates of the local rules are done.

A ralph session closes its own window at `DONE`. Then do only steps 2–3.

1. `fanout close S %PANE`. It ends the shell of the pane and all under it: Claude, subagents,
   background tasks. If you do not know that work, look at it first. Exit 4 means that the input box
   has text: it would be lost, so leave the session open and ask the user about it. Close a window only
   this way: `kill-pane` on psmux has closed the window of another session.
2. Run `ListAgents`. The key is gone, and each other `live` session is there. If one is missing, reopen it
   (§ Restart step 3) and tell the user.
3. Renumber. Set the row to `closed <date>`, with `—` for the window and the pane. If the row has no end
   report, add one line from `IDEA.md`.

Done when: the row is closed and the listing is right.

## Window order

    fanout order S <your %ID> <live ticket %IDs, in ledger order>

Run it after each window that you open or close. The coordinator comes first, then its live sessions in
ledger order. Other windows keep their order, and the user's view stays. Done when it exits 0: copy the
indices into the ledger. `not where intended` means that another coordinator did the same: run it again.
