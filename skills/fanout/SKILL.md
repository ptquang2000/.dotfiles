---
name: fanout
description: Fan out several tickets into parallel work — per ticket a git worktree and
  a tmux/psmux window running its own Claude session (a ralph loop, with or without a
  given prompt) — and manage those sessions; the user drives each session's task. Use
  when asked to start tickets in parallel, to restart or close ticket sessions, to
  answer a session's action request, to resume coordinating a fanout from a fresh
  session, or when a coordinator gets a new task.
---

# fanout

One ticket = one branch = one worktree = one tmux window = one Claude session.
The **ledger** `~/work/.fanout/FANOUT.md` is the memory of the fanout. The coordinator
keeps it current, so a later session can take over (SESSIONS.md § Ledger).

**Local rules first.** This skill is general. The rules of a workplace (its ticket system,
its review and release gates, its hosts, who can post what) are in a second skill,
`fanout-local`, which is not in this repo. If the skill list has `fanout-local`, load it
before you do anything here. Where the two differ, `fanout-local` wins. A line here that
says "local rules" means that skill. With no such skill, each write that other people see
needs the user's word (WRITES.md).

**What it needs:** `fanout` and `ralph` (tools of `rig`), tmux or psmux, git and gh. If
`fanout` is not on the PATH, say so and stop: this skill cannot open a session without it.
`rig tracker` and `hostsync` are only for a machine whose `rig.conf` has their settings.

| Task | Read |
|---|---|
| A new fanout | steps 1–4 below |
| A ledger exists, or the user says "continue", "resume" or names earlier sessions | [SESSIONS.md](SESSIONS.md) § Resume. Skip steps 1–3 for each key the ledger has |
| Answer a session, send a notice, an end report, type into a pane | [MESSAGES.md](MESSAGES.md) |
| Restart, close, token check, window order, your own handoff, weekly cleanup | [SESSIONS.md](SESSIONS.md) |
| Each write a session asks for (tickets, pull requests, shared objects, git, devices) | [WRITES.md](WRITES.md) § Gate every write |
| A session's kind, model and Remote Control | [OPEN.md](OPEN.md) |
| The usage limit: the used %, the projection to the reset, what spends it | [USAGE.md](USAGE.md) |
| What a session does, pass by pass, and how it ends | [RALPH.md](RALPH.md) |
| The page of the tickets in work, `~/work/WORK.md` | the script `workhub` makes it (`workhub -h`). Nobody edits it |
| psmux commands typed by hand | [PSMUX.md](PSMUX.md) |
| Reviews, stacked PRs, builds, work on another host | local rules |

The commands are `fanout` (a `rig` tool; help: `fanout -h`): `worktree`,
`open`, `start`, `close`, `order`, `tokens`, `send`, `watch`, `rename`, `archive`,
`cleanup`. `-n` previews a command that changes something.

## What the coordinator does

The coordinator has no context of the sessions, so it never drives their tasks. The
user talks to each session directly. The coordinator does five
things:

- **Credentials.** It keeps the secrets and the sign-ins. A session that needs one sends
  a NEED. The coordinator answers with the file's path, or does the step that uses it.
- **Actions that need a token** (the ticket system, the build server, a shared object). A
  session sends an **action request** (a POST-READY draft, or a NEED for one action). The
  coordinator checks it, does it and answers in one line (WRITES.md § Gate every write).
  The local rules say which writes a session does itself, with no request.
- **Session management**: start (steps 1–4), restart, close, window order, token check,
  ledger, handoff, weekly cleanup (SESSIONS.md). It also runs the **PR and ticket watch**
  loop (`rig tracker poll`), and the same loop runs `hostsync -q`. Write each
  `hostsync` line (pulled, left alone, setup failed) in the ledger. If a host is left
  alone, tell the user one time (§ When to tell the user).
- **End reports.** Each session sends one report before it ends (MESSAGES.md § End
  report). The coordinator records it and marks the row.

## When to tell the user

The coordinator has no context of the tasks, so it never summarizes one. It tells the user only when a session needs a person:

- a `WAIT` or an end report with `waits on user:` that is not `none`;
- a gate that needs the user's word (WRITES.md § Gate every write);
- a person's click, a device, or a secret that only the user has;
- a ticket event that only the user can answer;
- a host that `hostsync` left alone, or a coordinator problem that only the user can fix.

It does not tell the user about `BUSY`, `DONE`, `HANDED-OFF`, `STOPPED`, a `POST-READY`
that it posts itself, a standing-OK action, or a watch event that it routes. It writes
these in the ledger only.

**The notice is one short line** that points to the session:

    <KEY> needs you: <what, in 3 to 8 words> | tmux <S>:<window> %<pane> | Remote Control: ralph-<KEY>

- `<window>` and `%<pane>` come from the ledger row. The Remote Control name is the one
  that `ralph` gave (OPEN.md § Remote Control). Add the session link if the ledger holds
  it.
- Do not put the session's findings, drafts, diffs, numbers or results in the notice or
  anywhere else in the coordinator chat. The session's window has them, and the session
  can answer questions about them. The coordinator cannot.
- Send one notice for each need. If several sessions need the user, send one line for
  each session in the same turn. Use `PushNotification` when it is available.
- Do not repeat a notice while the same need stands. The session's `WAIT` file and its
  last message hold the question: the session writes it so that the user can answer with
  no other context (RALPH.md § Waiting for the user).

**The user answers in the session's window**, not in the coordinator chat. The session
then does the step itself (WRITES.md § Who posts after the user's word). If the user
answers in the coordinator chat, do what the answer says as before, and record it in the
ledger as a `| user |` row.

The task in a session belongs to the user and the session. The coordinator writes no
brief beyond the start prompt. It does not ask for progress, collect results or decide
a next step. If a session asks it a question about the task, it answers: "ask the user
in your window". It never edits code, skills or docs, runs builds or VMs, or
researches. Reason: its context must stay small for the handoff, and a task decision
without the session's context is a guess.

**A choice with a reasonable default is yours** (`~/.claude/CLAUDE.md` § Run to done).
Pick the default, say it in one line to the user and in the ledger, and continue. A Stop hook can hold a turn that ends on a question to the user.  Ask the
user only at a real gate: a write that needs their word (WRITES.md § Gate every write), a shared
server, a person's click or device, a secret they keep, money. If the gate
is a session's step, use the notice line: it points to the session, and the session
holds the question.

A new task that the user gives the coordinator goes to a session. Record it in the
ledger as `R<n>`:

- **It belongs to the ticket or area of a live session** → point the user to it with
  the notice line (§ When to tell the user). Send it yourself only if the user asks, with
  the user's words as they are.
- **Otherwise** → start a new session with steps 2–3 and the user's words as its prompt.
  Make a worktree if it changes a repo. Use the kind `lookup`, `docs` or `run` for a
  small read, write or run (OPEN.md § Session kinds).

## 1. Pick the tickets

Find the set from the user's words with a search in the ticket system (Jira: JQL). "My tickets" is `assignee = currentUser() AND
statusCategory != Done`. Narrow it by what they named (a type, a label, a component, an epic). Fetch only
`summary, status, issuetype, labels`.

Done when: you have a list of keys and can name the filter in one line. Show the list
before step 2. If the words fit two filters with different sets, take the narrower set
and name the other filter in the same line.

## 2. One worktree per ticket

From the main clone root:

    fanout worktree KEY... -Base <base>        # bash: fanout worktree -b <base> KEY...

`<base>` is the integration branch that the repo's `CLAUDE.md` names (for example
`origin/develop`). Each worktree goes to `~/work/.fanout/<clone folder>/KEY`
(Windows: `~\work\.fanout\<clone folder>\KEY`), never into the main clone. For each key
it takes the local branch `KEY`, else `origin/KEY` tracked, else a new branch from
`<base>`. It prints the case and the path. The case goes into step 4's branch column
(`existing`, `tracked`, `new`, or `exists` for a worktree that is already there).

Done when: `git worktree list` shows one entry per key, each on branch `KEY`.

## 3. One window per ticket, Claude started in it

If `$TMUX` is not set, make a detached session (`tmux new-session -d -s tickets`) and
use it. If it is set, use the current session (`tmux display -p '#S'`). On Windows,
`tmux` is **psmux**: read [PSMUX.md](PSMUX.md) before you type a structural command by
hand.

**Fetch before each session start**, in the directory where the session starts:
`git -C <dir> fetch origin --prune`. A restart, an existing worktree or a coordinator
in the main clone sees only the last fetch. Done when the fetch prints no error.

Write the prompt (if any) with the Write tool to `~/work/.fanout/KEY.prompt.txt`, beside
the ledger. Then:

    fanout open --kind K S KEY <absolute worktree path> '<start>' --prompt-file <that file>

It opens a detached window named `KEY`, types the `cd` and `<start>`, waits for Claude's
input box, and prints `<window index> <pane id> KEY`, the last lines of the pane and its
Remote Control state. `<start>` is the command line in the pane shell's syntax (pwsh
under psmux), **without the prompt**. `--prompt-file` (`-PromptFile` in pwsh, `-` for
stdin) makes the shell read the file as the last argument, so a `'` in the prompt
cannot break the line. Give the flag and its file as two arguments, or as one with `=`.
In a zsh helper, write `${4:+--prompt-file=$4}`: zsh does not split
`${4:+--prompt-file "$4"}`, and `fanout` refuses that word.

Each session is a **ralph loop** (`ralph`, a `rig` tool; `ralph -h`): it works pass after
pass until `.ralph/KEY/DONE`, with Remote Control on ([RALPH.md](RALPH.md)). `<start>`:

- **No prompt** → `ralph KEY`, with `--kind ralph`.
- **A prompt** → `ralph KEY -p`, with the prompt file and `--kind` of the prompt's kind
  (OPEN.md § Session kinds). Give the prompt as it is, with no prefix: ralph names the
  ticket itself.

`--kind K` puts the kind's `--model` and `--effort` from rig.conf into the line.
Before each start, do the load check of USAGE.md § Budget rule.

Both use your permission mode (`--mode auto` is the default). Add `-m N` if the user
sets a maximum of passes. On a finished run, `-p` starts a new run from the
`IDEA.md` of the finished one, and `ralph KEY` alone only prints that `IDEA.md`. The new
`-p` replaces `PROMPT.md`. Rules given to the earlier run by message continue only from
`.ralph/KEY/RULES.md`: make sure that they are there, or put them in the new prompt.

**Code ending.** End each `code` prompt with the line that the local rules give (a restart
reuses it from `.ralph/KEY/PROMPT.md`). A skill loads when its prompt names it, so that
line names the skills for the code and for the finish.

After the open, run `ListAgents` one time and write `KEY [ref]` into the Key column of
the ledger (MESSAGES.md § Addressing). One pane per window: the user's current window
stays whole.

`fanout open` stops at once on:

- **A shell error** (parse error, command not found, a continuation prompt such as
  `quote>` or `>>`): exit 1 with the shell's line, and the window closes. Correct
  `<start>` and open again.
- **A dialog** (exit 5; the window stays open with the dialog). Claude asks one time for
  each folder it does not know (a worktree of a trusted clone shares its trust):
  - *trust this folder*: trust runs the repo's hooks. First read the `hooks` of
    `<dir>/.claude/settings.json` and `settings.local.json`, and `.mcp.json`. If you
    would run all of it yourself, do `fanout close S %PANE` and open again with
    `--trust` (`-Trust`). Else ask the user.
  - *new MCP server*: `--trust` picks "Continue without using this MCP server". If the
    brief says to use the server, pick it by hand (`tmux send-keys -t %PANE Down`, check
    the `❯` line in a capture, `Enter`).

Then mark each key started in the ticket system, if the local rules say so. Its line goes
into step 4's status column. Then renumber
(SESSIONS.md § Window order).

Done when: the renumber listing shows your window, then one window per key; and each
session works: `fanout open`'s lines, or `tmux capture-pane -p -t %PANE | tail` about
20 s later, show a spinner or a tool call and the first prompt, not an empty box. Read
Remote Control from the same lines (OPEN.md § Remote Control).

## 4. Hand off

Write the ledger (SESSIONS.md § Ledger) with one row per key. Then show the same table:
window index → key → pane id → branch (new / existing / tracked) → ticket status. Say
where each result lands: `~/work/.fanout/<clone folder>/KEY/.ralph/KEY/IDEA.md`, with
the record `PROGRESS.md` beside it (the weekly cleanup copies both to
`~/work/docs/KEY/`). Flag each ticket whose status says that work happened before (a
review status) while step 2 found no branch: its work is in a
different place, and the new worktree can have the wrong base. Give the navigation keys
from the user's tmux or psmux config: the bindings are changed.
