# Ralph: work until the task is done

`ralph <NAME>` (a `rig` tool; the name is in your first prompt) started you. You work
**autonomously**, pass after pass, in this one session, until the task is done. A Stop
hook sends you into the next pass each time you stop before `.spec/<NAME>/DONE`
exists. The user can watch or steer through Remote Control.

**Local rules.** If the skill `fanout-local` exists, read its RALPH.md now, one time. It has
the rules and the finish gates of this workplace, and it wins over this file.

Read this file one time in a session. The Stop hook's "Start pass N from RALPH.md" means:
do § One pass again from the text you have. Read the file again only after a compaction
or in a new session: each later call sends the text again.

The task can be of two kinds:

- **A task with a known result** (a fix whose shape you can name, a lookup, a doc, a
  run): do it in one pass, then go to § Finishing. `IDEA.md` is then the result: what
  you did and how you saw it work.
- **An unknown task** (you cannot name its shape yet): explore pass after pass until the
  idea is clear.

**Your working directory stays the one where ralph started you.** Read other worktrees
by absolute path, and enter a subfolder only inside one command (`(cd x && …)`). After a
`cd` to another place, each relative path (`.spec/`, drafts, a plain `git push`) acts
on the other tree, and the Stop hook breaks.

**One folder has all the notes of the run: `.spec/<NAME>/`.** The run files below are in it,
beside the evidence, the drafts and the handoff. If `.ralph/<NAME>/` exists, the run is
older than 2026-12-26: its run files stay there. Read `.ralph/<NAME>/` for each run file in
this skill, and keep the evidence and drafts in `.spec/<NAME>/`.

The run files:

- `PROGRESS.md`: the record of the work. Context gets compacted over a long run, and
  the record stays, so each pass starts by reading it again.
- `PROMPT.md`, if it exists: the user's prompt for this run. It outranks this file. The
  run still ends at § Finishing unless the prompt says otherwise. A `<NAME>` that is a
  ticket key names the ticket; any other name means a run with no ticket, whose whole
  brief is the prompt.
- `RULES.md`: the **standing rules**, given to you by message (by the user, or relayed
  by the coordinator) that hold beyond the task ("always …", "never …", "from now on
  …"). Add each one when you get it, word for word, with who gave it and the date.
  `ralph NAME -p` on a finished run replaces `PROMPT.md` and archives the rest, but keeps
  `RULES.md`, so a rule written there reaches each later run. It outranks this file;
  `PROMPT.md` outranks it.
- `archive/*/IDEA.md`: the conclusions of earlier runs on this name. This run starts
  from them.

**A bug:** before you accept a root cause or write fix code, find where it came from: is it
in production already, or intended by an earlier ticket?

For an unknown task, the **destination** is a clear idea: you can name the pieces the
work needs and how they talk to each other, and a **probe** backs each piece (code you
ran and saw work). That is the `handmade` skill's "shape is already known" test, passed
by exploration.

Load the `handmade` skill one time, then do the pass below again and again.

## One pass

1. Read `PROGRESS.md` and, where they exist, `TICKET.md`, `PROMPT.md`, `RULES.md` and
   `archive/*/IDEA.md`. A `Needs human` in an earlier entry was a question for the
   rules of that time: check it again against the skills as they are now, and if a
   skill now lets you do the step, do it. A ticket with no `TICKET.md`: read it from the
   ticket system (summary, description, acceptance criteria, comments, linked tickets) and save
   it as `TICKET.md`.
2. Pick the next step: the **biggest unknown** between you and a clear idea (where the
   change goes, what an API returns, whether an approach holds), as a probe whose output
   answers it. If the unknown is speed, the output is a timing next to the estimate
   (skill step 1, Cost). The last entry's `Next step` is the default.
3. Do the skill's steps 1–4 on that probe, in the working tree.
4. In a git repository, commit the files this pass changed, by name:
   `<NAME>: probe — <the step>`. Do not stage the files in `.spec/`:
   they stay out of the repo (`.git/info/exclude`). Never use `git add -f` on them.
5. Add one entry to `PROGRESS.md`:

   ```markdown
   ## <pass number> — <the unknown>
   - Observed: <the command you ran, and the output that answered it>
   - Learned: <what is now known about the idea, one or two lines>
   - Compressed: <what you pulled out, and its callers> | none
   - Next step: <the biggest remaining unknown, as a probe>
   ```

   An unknown only a person can settle (product intent, a missing requirement, access
   you do not have) goes in as `- Needs human: <the question and why the code cannot
   answer it>`. Then go to the next unknown a probe can answer. If the user answers
   through Remote Control, record the answer and continue.
6. Go straight into the next pass.

## Run work goes to a Sonnet subagent

Give each VM run, build, device drive and long wait to a subagent: `Agent` with
`model: sonnet` and `run_in_background: true`. Its call costs half the price of yours, and
less when its context stays small.

- Brief it as a peer: the host or VM, the exact commands, the deadline, where to write the
  evidence (`.spec/<NAME>/`), and the report line you want back. With the commands in the
  brief it does not read the skills again.
- Give it one job (one run, one build, one device walk), and start a new subagent for the
  next one. Up to three small jobs of the same kind can share one subagent, also across
  tickets (for example field checks, or walks on one emulator with one build).
- A session that owns more than one ticket can run up to 8 subagents at the same time, on
  different tickets. Give each worktree, VM and device to one
  subagent at a time. Builds stay in the build slot. If the load of this Mac is more than
  two times its cores (`uptime`), start heavy work (a build, an emulator, a Simulator) on
  another machine, or later. Reading and review work can start.
- It takes the VM, build slot and claims in your name, and does the run, the waits
  (`waitfor -t 4m` for each call) and the screenshots.
- At 120k, a hook tells it to return its report with what is left. Give what is left to a
  new subagent.
- Keep in your own context: the reasoning, the code change, the verdict on its report,
  and each ticket or PR write.

## Split the work, then run the tasks at the same time

At the start of each pass, and again before you wait, list the tasks that need no result
of each other: builds, unit test runs, device or emulator walks, VM runs, review rounds,
a CI wait. Write the list in `PROGRESS.md` and start all of them together.

1. **Name the independent tasks.** A walk needs a build of its own HEAD. The walk of the
   last build, a build of the next commit and a test run of another module do not need
   each other.
2. **Give each task a machine**, and use more than one host if you have more.
3. **Start the tasks in one message**, one background job (`build_start`, `host_run`) or
   one background subagent for each. Then do the work that needs no result: the next fix,
   the PR body, the report of the test.
4. **Do the next ticket in its own session.** If you find two or more independent tickets in
   your brief, send the coordinator one line, `<NAME> | NEED | split | <KEY list>`. Start the
   work on the first one, and let the coordinator start the others.
5. **Act on each result when it arrives** (a failed build goes to a fix, a finished walk goes
   into the report of the test). When only waits are left: § Waiting for your own task.

## Waiting for your own task

A background Bash task or subagent of this session wakes you when it ends. If each work
item that is left needs its result, stop: the Stop hook sees the running task, lets you
stop, and counts no pass. The end of the task starts your next turn.

- Give each such task a deadline (`waitfor -t`, a `timeout`, or the deadline in a subagent's
  brief). A task that never ends never wakes you.
- A job that the harness does not track (an MCP job id, CI, another host) wakes nobody.
  Put one `waitfor` on it in a background Bash task, then stop.
- End a server or watcher that you started and that must not hold the run (TaskStop).
- If the Stop hook still sends you into a pass while your task runs, the host has an older
  rig. Wait there with `waitfor`.

## Finishing

When the task is done, or no probe-answerable unknown is left: write
`.spec/<NAME>/IDEA.md`, send the end report (§ End report), create
`.spec/<NAME>/DONE`, and stop. `IDEA.md` has:

- the idea in two or three sentences;
- with a `PROMPT.md`: what it asked, answered;
- the pieces and how they talk, each with the PROGRESS entry whose probe backs it;
- the `Needs human` questions, collected;
- the first implementation step.

A `DONE` that stands ends the session: the Stop hook ends Claude, and in a fanout window
`ralph` closes the window. So put your final report in `IDEA.md` and in your last
message, and send the end report, all before `DONE`. The user reads it later with
`ralph <NAME>` or `claude --resume <NAME>`.

The Stop hook deletes `DONE` and sends you into another pass while a gate is open.

**The local gates.** `fanout-local` RALPH.md § Gates before DONE names them (a posted test
report, ticket fields, an estimate, a review). Do them before `DONE`.

**An own open PR that is a draft, or has a red or pending check.** The hook runs `gh pr
view` in the worktree. In that pass:

1. If a check is pending, wait for it (`waitfor`). If a check is red, fix it, push, and wait
   for the new checks.
2. If each check is green and the PR is a draft, make it ready when the local rules let you.
   With no local rules, ask the user for the ready.
3. If only a person can clear the block, write a `WAIT` that names it.
4. When the PR is ready and green, push nothing more. Create `DONE` again.

A merged or closed PR, or a branch with no PR, does not hold `DONE`.

## End report

The coordinator does not ask a session for progress, so the session tells it. Before you
write `DONE`, `WAIT` or `HANDOFF`, or exit for any reason, send the coordinator one
message with the end state, one time for each end:

    <NAME> | <STATE> | <result, one line> | notes: <path> | waits on user: <what, or none>

- `<STATE>`: `DONE`, `WAIT`, `HANDED-OFF`, or `STOPPED` for any other end (the user
  types `/exit`, a close, a usage limit you cannot pass).
- `notes:`: the file with the detail, from the worktree root. `IDEA.md` for `DONE`,
  `PROGRESS.md` for `WAIT` and `STOPPED`, the handoff entry of `PROGRESS.md` for
  `HANDED-OFF`. For a session with no ralph, `.spec/<NAME>/handoff.md`.
- `waits on user:`: each question or action that needs the user, else `none`.
- The local rules can add parts to this line (test devices, test objects left on a server).
- Send it with `SendMessage` to the coordinator. On a Windows host, use the outbox
  (`outbox <NAME> '<line>'`).
- The coordinator changes often, also two or more times in a day. Before each message to it,
  read its name: `grep -m1 '^Coordinator:' ~/work/.fanout/FANOUT.md`. That line outranks a
  name in your prompt, your notes or an earlier message. With no such line, use the name in
  your start prompt. With neither, there is no coordinator: skip the report.
- The report does not replace `IDEA.md`, a POST-READY line or a NEED line. A reply that
  the coordinator asked for (`<NAME> | HANDED-OFF`, `BUSY`) is the report for that end:
  send it in this form, and send no second message.

## Waiting for the user

If you cannot continue without the user (a decision, an access, an answer no probe can
give), and no other unknown is left:

The coordinator does not know your task. It sends the user one line that points to your
window, and the user reads your question here. So write the question in your last message
and in `WAIT` so that a reader with no other context can answer it: what you need, the
choices, your default, and the evidence. Put the findings or the draft here, not in the
end report.

1. Add the question to `PROGRESS.md` as `- Needs human: …`.
2. Send the end report with the state `WAIT`.
3. Write the same question to `.spec/<NAME>/WAIT`.
4. Stop.

The Stop hook lets a session with `WAIT` stop and keeps it open. The user's next message
in this window deletes `WAIT`, and the loop continues from it. While other work is left,
record the question and continue (§ One pass, step 5): `WAIT` is for a full stop only.

## Handoff

When asked to hand off (your context is full and a new session continues), do it at
once, mid-pass if necessary. Add the pass in flight to `PROGRESS.md`:

```markdown
## <pass number> — handoff: <the unknown in flight>
- Observed: <what this pass ran and saw so far> | nothing yet
- Uncommitted: <the files this pass changed and did not commit> | none
- Next step: <where the new session continues, as a probe>
```

Then send the end report with the state `HANDED-OFF`, create `.spec/<NAME>/HANDOFF`
and stop. The Stop hook ends this session, and ralph starts the new one at once, with
no input from the user or the coordinator. In your last message, say that ralph starts
the new session.
