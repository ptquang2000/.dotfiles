# Managing the fanned-out sessions

The coordinator starts, restarts and closes the ticket sessions, watches their token
use, keeps the credentials and does their token actions (SKILL.md § What the
coordinator does). Messages to a session: [MESSAGES.md](MESSAGES.md).

## Ledger

`~/work/.fanout/FANOUT.md` (Windows: `~\work\.fanout\FANOUT.md`) is the one source of
truth for the fanout. Your context is not: the next coordinator does not have it. There
is one ledger for each machine, for all repos of the fanout. Beside it are the prompt
files (`KEY.prompt.txt`), `FANOUT-archive.md` and the worktrees
(`~/work/.fanout/<clone folder>/KEY`). All notes of a session are in `.spec/KEY/` of its
worktree. If `.ralph/KEY/` exists there, the run is older than 2026-12-26: look in it for
the run files (`PROMPT.md`, `PROGRESS.md`, `IDEA.md`, `RULES.md`, `DONE`, `WAIT`,
`HANDOFF`, `archive/`).

Update the ledger **in the same turn** as each send and each batch of replies.
`fanout archive` moves old rows to `FANOUT-archive.md` (§ Coordinator handoff step 1).
Look there for an old request.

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
<empty; filled only by a coordinator that hands over (§ Coordinator handoff)>
```

- `Key`: `KEY [ref]` for a local session (MESSAGES.md § Addressing); `KEY` alone for a
  remote one.
- `Host`: `local`, or the ssh host of the session (local rules).
- `Kind`: `ralph`, `code`, `docs`, `run` or `lookup` (OPEN.md § Session kinds). It sets
  the restart flags. Flags other than the table's go with it: `code (opus/max)`.
- `State`: `live`, then the end report's state after it (`live, WAIT <date>`,
  MESSAGES.md § End report), or `closed <date>` after § Close. A closed row keeps its
  key, branch and replies.
- Copy reply text as it is. Number requests `R1, R2, …`. A later request never changes
  the rows of an earlier one.
- **Live ledger on a host** (it moved there with a coordinator): the first line of the
  frozen local copy is `Live ledger: <HOST> <C:\Users\…\work\.fanout\FANOUT.md>`. From
  then on, write each line to the live ledger through `winssh`, gate lines included.
  Hooks that read the ledger follow that line. A host that does not answer gives no
  standing OK and no token check.

## Resume

To take over from a coordinator that is gone or full:

1. Read the ledger, `## Handoff` first. Remote rows: reconcile them as the
   local rules say. If there is no ledger, make one
   from `git worktree list` (keys under `~/work/.fanout/<clone folder>/`), `ListAgents`
   and each worktree's `.spec/KEY/` (no `PROMPT.md` → `Kind` is `ralph`, else `code`).
   Say that the reply history is lost.
2. **Reconcile** with `ListAgents`: each `live` key must be a live session. Update
   window, pane (`tmux <session>:@<win>.%<pane>`) and ref from the listing. A `live` key
   with no session: if settled (§ Close), mark it `closed`; else reopen it as § Restart
   step 3 does. Report each in one line.
3. **Your name and Remote Control.** A coordinator is `fanout-<n>`. `<n>` comes from the
   ledger's `Coordinator number:` line (§ Weekly cleanup resets it to 0). If your name
   already is `fanout-<n>` and `<n>` is the number on that line, keep it (a handoff gave
   it, step 2 of § Coordinator handoff). Else `<n>` is that number plus one: write it on
   the line. If the line is missing, use the number in the `Coordinator:` line, and write
   the line. On each resume run
   `fanout rename S $TMUX_PANE fanout-<n>` (pwsh: `$env:TMUX_PANE`). It does only what is
   missing: it names the window, types `/rename fanout-<n>` and `/remote-control
   fanout-<n>` into your box, mid-turn. Exit 4: the user types in your box; tell them in
   one line and run it again after they send. Done when `ListAgents` and the window show
   `fanout-<n>` and the last line is `remote control: on` (`failed` → OPEN.md § Remote
   Control). Write your name and pane on the `Coordinator:` and `Pane:` line, clear
   `## Handoff`, close the window of the coordinator before you when `ListAgents` shows
   it idle (`fanout close S %PANE`; busy → wait for its idle notice; exit 4 → leave it
   and ask the user), and renumber.
4. For each key still **Pending** in an open request, send a short re-ask: "Re-send your
   reply to R<n> to `<your name>`; the coordinator changed." Replies to the old
   coordinator are lost when it ends. Do not change the request text in the ledger.
5. Start the PR and ticket watch loop (local rules).
6. If a usage limit stopped sessions, do § A usage limit. Then run the token check and
   show the user: the handoff's next step, the latest request's table, the pending set
   and the token warnings.

Done when: each ledger key is live with a current pane or marked closed, each pending
key has a re-ask, and one PR and ticket watch loop runs.

## Token check

`fanout tokens S %PANE...` reads the `<used>k/<total>k` figure of each session's status
line, one line per pane, and does not disturb the sessions. Run it for every session and
your own pane **before each notice to many sessions**, **on each action request**, and
**at the end of each turn that answers the user**. Write it in the `Tokens (at)` column
(yours on the `Coordinator:` line). Thresholds: **200k for a ticket session**, **280k
for the coordinator**, unless the ledger's `Token threshold:` line says other values.

Reason: the default auto-compact window is 400K, so compaction starts near 367k (the
status line prints `· compact 367k`). A handoff must come before that, else the summary
replaces it. The ticket threshold is lower, because each call sends the whole context
again. If the window
changes (`autoCompactWindow`, `CLAUDE_CODE_AUTO_COMPACT_WINDOW`), the hook's defaults
move with it (167k and 87k under the point), and it caps a ledger figure at 20k under the
point. The coordinator hands over earlier: its context holds the replies of all
sessions, and its handoff is cheap.

- A ticket session at or over its threshold: put **⚠ `<KEY>` at <n>k** above each table
  you show, give it no new work, and restart it (§ Restart). Say so in one line; no
  go-ahead is necessary.
- Less than 50k under a threshold: write the figure beside the key.
- No figure in the pane (no turn ended yet, scrolled, a prompt covers the status line):
  write `?` and read again at the next check.
- **Your own figure at or over the coordinator threshold → hand over now**
  (§ Coordinator handoff), before all other work in that turn.

A hook applies these figures, if the machine has one (local rules: which hook). It runs
after each tool call (PostToolUse). It gives a session at or over its
threshold the handoff note mid-turn, and again after each 20k more; it never blocks
there. It tells a subagent at 120k to return its report. At a stop it
applies both thresholds from the transcript's usage and the `Token threshold:` line. It holds each stop one time (`stop_hook_active` lets the
next one through):

- A coordinator (named `fanout-*`, or on the `Coordinator:` line) over its threshold
  cannot end a turn until `## Handoff` says `Delegated by <its name>` or the
  `Coordinator:` line names another session.
- A `live` row's session over its threshold cannot end a turn until it hands off
  (`.spec/KEY/handoff.md` written since it crossed, or `.spec/KEY/HANDOFF`). The hook
  tells it to send its end report with `HANDED-OFF`, or `KEY | BUSY | ...` while its
  background work runs. Take either reply as § Restart says.

## A usage limit

A session (or you) stopped by a usage limit is not a question for the user. When you run
again, send each session whose last ledger reply is a usage-limit stop the line
"continue: <its next step from the ledger>", and write it in the ledger. If it answers
that the limit is still on, send it again after the reset time that its message names.

## Restart

A full session hands off to a new one in the same pane and worktree. Its ledger row
keeps key, window and pane. Restart it at its next **safe point**: no background work in
flight that `/exit` would kill (a build that holds the slot, a test or VM run, a long
download).

1. Send it a message with `notify_when_idle: true`:
   - `ralph`: "Hand off now, as RALPH.md § Handoff says."
   - another kind: "Restart coming (<why: context at <n>k>). If background work of yours
     still runs (a build, a test or VM run), reply `KEY | BUSY | <what> | <minutes left>`
     now, and hand off after it reports. To hand off: write `.spec/KEY/handoff.md` with
     the task, what is done, what is in flight and the next step, send the end report
     with the state `HANDED-OFF` (MESSAGES.md § End report), then stop."

   A `BUSY` reply: record it and wait for `HANDED-OFF`. An idle notice before it means
   the session waits on that work. If `<minutes left>` is more than 30, or the session
   passes 600k while it waits, type `/compact` into its pane (MESSAGES.md § Typing into
   a pane). Compaction keeps background work alive; `/exit` kills it. Record the compact,
   read the figure at the next check, and restart at the next safe point if it is still
   over.
2. `HANDED-OFF` from a `ralph` session: do nothing. Its Stop hook ends the session and
   `ralph` starts the new one. If the pane still shows an idle prompt (a host with an
   old `rig`), type `/exit`. `HANDED-OFF` from another kind: make sure that the handoff
   is on disk, then type `/exit` into its pane. A dialog "Background work is running"
   then means that only monitors or scheduled tasks are left: send `1` (Exit and stop
   tasks) and Enter.
3. A session that ended with no `ralph` in the pane: fetch (SKILL.md step 3), then
   `fanout start --kind <its kind> S %PANE 'ralph KEY'`. It resumes from `PROGRESS.md`
   and the run's `PROMPT.md`, and stops on a shell error or a dialog as `fanout open`
   does.

Done when `capture-pane` shows the new session at work and the ledger has its new token
figure.

## Close a done session

A session is **settled** when: `.spec/KEY/DONE` exists, each question it asked has an
answer, no request of yours waits on it, nothing of its own waits unpushed on a
decision, and the finish gates of the local rules are done. A session whose own open PR is
a draft or has a red or pending check is not settled: its Stop hook deletes `DONE`
(RALPH.md § Finishing).

A done session sent its `DONE` end report before it wrote `DONE`. If the row has no
report, record one line from `IDEA.md` first.

A ralph session closes itself at a `DONE` that stands: its Stop hook ends Claude, and
`ralph` ends the window's shell. Then do steps 2–3 only. Do step 1 when the window is
still there.

1. `fanout close S %PANE`. If someone typed text in the input box, it exits 4: leave the
   session open and ask the user about that text. Otherwise it **force-kills the pane**
   (the shell and all under it: Claude, subagents, background shells, scheduled tasks)
   by the pid of the pane, after a check that the pid is a child of the tmux server.
   Nothing is typed, so the `/exit` dialog cannot hold the close. If you are not sure
   that the killed work is not wanted, look at the session's tasks first.
   `claude --resume` finds the session by its name. Close windows only this way: on
   psmux, `kill-pane` and `kill-window` have closed the window of another session.
2. `ListAgents`: the key is gone, and every other `live` session, yours too, is still
   there. If one is missing, the close took it down too: reopen it as § Restart step 3
   does, and tell the user.
3. Renumber (§ Window order). Set the row's
   `State` to `closed <date>`, and its window and pane to `—`.

## Weekly cleanup

[CLEANUP.md](CLEANUP.md): when the Stop hook says that the weekly limit reset, or for `fanout cleanup KEY`.

## Window order

In the tmux session, the coordinator's window comes first, and the windows of its `live`
sessions follow in ledger order, numbered from `base-index` with no gaps. Each
coordinator's block stays together at the place of its first window, and other windows
keep their order. Renumber after each window you open or close:

    fanout order S <your %ID> <live ticket %IDs, in ledger order>

It moves windows with `move-window -d`, so the user's view stays, prints the listing and
checks that each pane is where intended. Done when it exits 0: copy the indices into the
ledger. `not where intended` means that another coordinator renumbered at the same time:
run it again. On psmux a reorder of 10 windows takes about 25 s.

## Coordinator handoff

When your figure reaches the coordinator threshold (§ Token check), hand the fanout to a
successor in that same turn, with no wait for the user. Finish the step in hand only if
it is one tool call. Anything longer becomes the handoff's next step.

1. **Ledger.** Record every reply received, then fill `## Handoff`: what the user asked
   last, what is in flight, what waits on the user, the next step, and
   `Delegated by <your name> at <n>k`. Then run `fanout archive`: it moves closed rows
   and settled requests to `FANOUT-archive.md`. It keeps the three newest requests and
   each line a hook reads.
2. **Successor.** `<n+1>` is the number on the ledger's `Coordinator number:` line plus
   one (`fanout-1` after a weekly cleanup). Write `<n+1>` on that line. Fetch the main clone (SKILL.md step 3). Write its prompt to
   `~/work/.fanout/fanout-<n+1>.prompt.txt`: `Resume the ticket fanout from
   ~/work/.fanout/FANOUT.md.` and what else the handoff must say. Then:
   `fanout open --kind coordinator S fanout-<n+1> <main clone root> "claude -n 'fanout-<n+1>' --remote-control 'fanout-<n+1>'" --prompt-file ~/work/.fanout/fanout-<n+1>.prompt.txt`
   Done when its lines, or `capture-pane` about 20 s later, show it loading this skill,
   with Remote Control checked (OPEN.md § Remote Control). It writes its own window and
   pane into the ledger on resume.
3. **Name.** Write the successor's name on the ledger's `Coordinator:` line. Each session
   reads that line when it sends (RALPH.md § End report), so send no notice of the change.
   
4. **Retire.** Tell the user in one line the successor's name and window, and that the
   successor closes this window when it resumes. After this, take no work: answer each
   message with one line that names `fanout-<n+1>`.

Done when the successor works, the `Coordinator:` line names it, and the user has the
line. The user can also start the successor by hand with the same `claude` command,
in a terminal at the main clone root. A successor with another name or no Remote
Control sets both on resume (§ Resume step 3).

## Gate every write

[WRITES.md](WRITES.md): who does each write, and
which ones need the user's word. Read it before a write that a session asks for.
