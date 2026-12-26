# Handoff

Compact the current session into a handoff for a fresh agent that continues the work.

## Write a handoff

- **Point, do not copy.** What is already in a file, a commit, a diff, a ticket or a PR gets a path or a
  URL. The handoff holds only what no other place has.
- **Suggested skills**: name the skills that the next agent must load, and for what.
- **Tailor it** to what the next session will do, when you know it.
- **Redact** secrets, passwords and personal data. Name the file that has the secret.
- **State**: what the user asked last, what is done, what is in flight, what waits on a person, and the
  next step.
- **Decisions** that stand, each with its tradeoff, its impact and its reference.

Where it goes:

| Session | Place |
|---|---|
| ralph | an entry in `PROGRESS.md` (RALPH.md § Handoff) |
| another ticket session | `.spec/KEY/handoff.md` |
| coordinator | `## Handoff` of the ledger |

Done when: a fresh agent can start the next step from the handoff and its pointers alone.

## Coordinator handoff

When your figure reaches the coordinator threshold (SESSIONS.md § Token check), hand over in that same
turn, with no wait for the user. Finish the step in hand only if it is one tool call.

1. **Ledger.** Record each reply that you got. Fill `## Handoff` (§ Write a handoff), and end it with
   `Delegated by <your name> at <n>k`. Run `fanout archive`: it moves the closed rows and the settled
   requests to `FANOUT-archive.md`.
2. **Successor.** `<n+1>` is the number on the `Coordinator number:` line plus one. Write it on that
   line. Write the prompt to `<hub>/.fanout/coord/fanout-<n+1>.prompt.md`: `Resume the ticket fanout
   from <hub>/.fanout/FANOUT.md: fanout skill, HANDOFF.md § Resume.` Fetch the main clone. Then:

       fanout open --kind coordinator S fanout-<n+1> <main clone root> "claude -n 'fanout-<n+1>' --remote-control 'fanout-<n+1>'" --prompt-file <that file>

   Make sure that its pane shows it at work, with Remote Control on (OPEN.md § Remote Control).
3. **Name.** Write the successor's name on the `Coordinator:` line. The sessions read that line, so send
   no notice.
4. **Retire.** Tell the user in one line the name and the window of the successor. After this, answer
   each message with one line that names it. The successor closes your window.

Done when: the successor works, the `Coordinator:` line names it, and the user has the line.

## Resume

To take over from a coordinator that is gone or full:

1. **Read the ledger**, `## Handoff` first. With no ledger, make one from `git worktree list` (the keys
   under `<hub>/.fanout/`), `ListAgents` and each `.spec/KEY/`, and say that the reply history is lost.
2. **Reconcile** with `ListAgents`. Each `live` key must be a live session: correct its window, pane
   (`tmux <session>:@<win>.%<pane>`) and ref. For a `live` key with no session: mark it `closed` if it is
   settled (SESSIONS.md § Close a done session), else reopen it (SESSIONS.md § Restart step 3). The
   local rules cover the rows on another host.
3. **Take your name.** You are `fanout-<n>`, with `<n>` from the `Coordinator number:` line. If your name
   is that already, keep it. Else add one to the number and write it on the line. (With no such line, use
   the number of the `Coordinator:` line.) Run `fanout rename S $TMUX_PANE fanout-<n>` (pwsh:
   `$env:TMUX_PANE`): it sets the window, the session name and Remote Control, and does only what is
   missing. If it ends with `failed` → OPEN.md § Remote Control.
4. **Write yourself in**: the `Coordinator:` and `Pane:` lines. Clear `## Handoff`.
5. **Close the coordinator before you** when `ListAgents` shows it idle: `fanout close S %PANE`. Then
   renumber.
6. **Ask again** each key that is pending in an open request: "Re-send your reply to R<n> to `<your
   name>`; the coordinator changed."
7. **Start the PR and ticket watch** (the `pr` skill, WATCH.md § The loop).
8. If a usage limit stopped sessions → SESSIONS.md § A usage limit. Then do the token check.

Done when: each key is live with a current pane or is closed, each pending key has its re-ask, one watch
loop runs, and the user sees the next step, the pending set and the token warnings.
