---
name: fanout
description: Fan out several tickets into parallel work — per ticket a git worktree and a tmux/psmux window with its own Claude session (a ralph loop) — and manage those sessions. Use when asked to start tickets in parallel, to restart or close ticket sessions, to answer a session's action request, to hand off or resume a fanout from a fresh session, or when a coordinator gets a new task.
---

# Fanout

One ticket = one branch = one worktree = one tmux window = one Claude session. You are the
**coordinator**. The **ledger** is the memory of the fanout, and your context is not: keep it
current, so that a later session can take over.

**Local rules first.** If the skill list has `fanout-local`, load it now. It has the rules of the
workplace: the ticket system, the gates, the hosts, who posts what. Where the two differ, it wins.
"Local rules" in this skill means that skill. Without it, each write that other people see needs
the user's word (WRITES.md).

**It needs** `fanout` and `ralph` (tools of `rig`), tmux or psmux, git and gh. If `fanout` is not on
the PATH, say so and stop. `fanout -h` has each command. `-n` previews a command that changes
something.

## Where things are

`<hub>` is the work hub: the folder that `workhub --dir` prints (`WORKHUB_DIR`, in the environment or
in `rig.conf`). Put the real path in a command. It is the same on each machine of the fanout.

| Path | What |
|---|---|
| `<hub>/.fanout/FANOUT.md`, `FANOUT-archive.md` | the ledger, and its old rows |
| `<hub>/.fanout/<clone folder>/KEY/` | the **session folder** of a ticket: its worktree |
| `<hub>/.fanout/KEY/` | the session folder of a session with no repo |
| `<session folder>/.spec/KEY/` | **everything of the session**: `brief.md` (the prompt as you gave it), the run files (RALPH.md § The notes), the drafts, the evidence, the handoff |
| `<hub>/.fanout/coord/` | the prompts of the coordinators, `fanout-<n>.prompt.md` |
| `<hub>/.fanout/archives/KEY/` | the notes of a session after the cleanup |
| `<hub>/WORK.md` | the page of the tickets in work. The script `workhub` makes it, and nobody edits it |

Write no file of a session to another place. A run from before 2026-12-26 can have its run files in
`.ralph/KEY/`: read them there.

## Pick the task

| Task | Read |
|---|---|
| A new fanout | steps 1–4 below |
| A ledger exists, or the user says "continue" or "resume" | [HANDOFF.md](HANDOFF.md) § Resume. Do steps 1–3 only for a key that the ledger does not have |
| Your context is full | [HANDOFF.md](HANDOFF.md) § Coordinator handoff |
| The ledger, the token check, restart, close, the window order, a usage-limit stop | [SESSIONS.md](SESSIONS.md) |
| Answer a session, send a notice, an end report, type into a pane | [MESSAGES.md](MESSAGES.md) |
| A write that a session asks for | [WRITES.md](WRITES.md) § Gate every write |
| The kind and model of a session, its start line, a dialog, Remote Control | [OPEN.md](OPEN.md) |
| The usage limit | [USAGE.md](USAGE.md) |
| The weekly cleanup | [CLEANUP.md](CLEANUP.md) |
| What a session does, and how it ends | [RALPH.md](RALPH.md) |
| tmux on Windows, typed by hand | [PSMUX.md](PSMUX.md) |
| Reviews, stacked PRs, builds, another host | local rules |

## What the coordinator does

A task belongs to the user and its session. The coordinator **routes**: it does not drive, judge or
summarize a task, ask for progress, edit code or docs, run builds, or research. Its context stays
small for the handoff. If a session asks it about the task, it answers "ask the user in your window".

- **Credentials.** A session that needs a secret or a sign-in sends a NEED. Answer with the path of
  the file, or do the step that uses it.
- **Actions that need a token.** A session sends an **action request** (a POST-READY draft, or a NEED).
  Check it, do it, and answer in one line (WRITES.md § Gate every write).
- **Session management**: start, restart, close, order, token check, ledger, handoff, cleanup.
- **The PR and ticket watch** (`rig tracker poll`, the `pr` skill). If the machine has `hostsync`, the
  same loop runs it. Write each of its lines in the ledger.
- **End reports**: record each one (MESSAGES.md § End report).

## When to tell the user

Only when a session needs a person: a `WAIT`; an end report whose `waits on user:` is not `none`; a
gate that needs their word; a click, a device or a secret that only they have; a ticket event that
only they can answer; a host that `hostsync` left alone. All else goes into the ledger only.

**The notice** is one short line that points to the session:

    <KEY> needs you: <what, in 3 to 8 words> | tmux <S>:<window> %<pane> | Remote Control: ralph-<KEY>

- Take the window and the pane from the ledger row. Add the session link if the ledger has it.
- Leave the findings, drafts and results in the session's window. The session can answer questions
  about them, and you cannot.
- Send one notice for each need, and do not repeat it while the need stands. Use `PushNotification`
  when it is available.
- The user answers in the window of the session, and the session does the step (WRITES.md § Who posts
  after the user's word). If they answer in your chat, do it, and record it as a `| user |` row.

A choice with a reasonable default is yours: say it in one line, record it, and continue.

## A new task from the user

Record it in the ledger as `R<n>`. It goes to a session:

- **The ticket or area has a live session** → point the user to it with the notice line. Send the task
  yourself only if they ask, in their words.
- **Otherwise** → a new session with steps 2–3, with the user's words as its prompt. Make a worktree
  if it changes a repo. For a small read, write or run, use the kind `lookup`, `docs` or `run`.

## 1. Pick the tickets

Search the ticket system with the user's words. "My tickets" means assigned to them and not done.
Fetch only the summary, status, type and labels. If the words fit two filters, take the narrower one
and name the other.

Done when: the user sees the list of keys, and the filter in one line.

## 2. Make the worktrees

From the root of the main clone:

    fanout worktree KEY... -Base <base>        # bash: fanout worktree -b <base> KEY...

`<base>` is the integration branch that the repo's `CLAUDE.md` names. Each key takes the local branch
`KEY`, else `origin/KEY`, else a new branch from `<base>`. Keep the case that it prints (`existing`,
`tracked`, `new`, `exists`) for step 4.

Done when: `git worktree list` shows one entry for each key, on the branch `KEY`.

## 3. Open the windows

1. Take the tmux session: `tmux display -p '#S'`. If `$TMUX` is not set, make one: `tmux new-session
   -d -s tickets`.
2. Do the load check (USAGE.md § Budget rule).
3. Fetch in the directory where the session starts: `git -C <dir> fetch origin --prune`.
4. If there is a prompt, write it to `<session folder>/.spec/KEY/brief.md`, word for word. End a
   `code` prompt with the line that the local rules give.
5. Open it. `<start>` is `ralph KEY` with no prompt (kind `ralph`), else `ralph KEY -p` with the prompt
   file and the kind of the prompt (OPEN.md § Session kinds):

       fanout open --kind K S KEY <session folder> '<start>' --prompt-file <that file>

   If it stops on a shell error or a dialog → OPEN.md § When the open stops.
6. Run `ListAgents` one time, and write `KEY [ref]` in the ledger (MESSAGES.md § Addressing).
7. Mark the key as started in the ticket system, if the local rules say so.
8. Renumber (SESSIONS.md § Window order).

Done when: the listing shows your window and then one window for each key, and the last lines of each
pane show work (a spinner or a tool call), not an empty box.

## 4. Report the start

Write one ledger row for each key (SESSIONS.md § Ledger), and show the same table: window, key, pane,
branch case, ticket status. Say that each result lands in `<session folder>/.spec/KEY/IDEA.md`. Flag a
ticket whose status shows earlier work when step 2 found no branch: its work is in another place, and
the base can be wrong. Give the navigation keys of the user's tmux config.

Done when: the ledger and the table agree.
