# Ralph: work until the task is done

`ralph <NAME>` started you. You work **autonomously**, pass after pass, in this one session. A Stop
hook starts the next pass each time you stop before `.spec/<NAME>/DONE` exists. The user can watch
and steer through Remote Control.

- **Local rules.** If the skill `fanout-local` exists, read its RALPH.md now. It wins over this file.
- **Read this file one time.** "Start pass N from RALPH.md" means: do § One pass again from the text
  that you have. Read it again only after a compaction.
- **Stay in the directory where ralph started you.** Read other trees by absolute path, and enter a
  subfolder only inside one command: `(cd x && …)`. After a `cd`, each relative path and the Stop
  hook use the wrong tree.

**A known task** (a fix with a shape that you can name, a lookup, a doc, a run): do it in one pass, then
§ Finishing. **An unknown task**: explore until the idea is clear. Clear means that you can name the
pieces and how they talk, and that a **probe** (code that you ran and saw work) backs each piece. Load
the `handmade` skill one time for this.

**A bug**: before you accept a root cause or write fix code, find where it came from. Is it in
production already? Did an earlier ticket want it?

## The notes

`.spec/<NAME>/` has everything of the run: the files below, the evidence, the drafts. A run from
before 2026-12-26 has these files in `.ralph/<NAME>/`: use them there.

| File | What |
|---|---|
| `PROGRESS.md` | the record of the passes. Your context gets compacted, and the record stays |
| `PROMPT.md` | the user's prompt for this run. It outranks this file and `RULES.md` |
| `RULES.md` | the rules that hold beyond the task ("always …", "never …"). Add each one when you get it, word for word, with who gave it and the date. It outranks this file |
| `TICKET.md` | the ticket: summary, description, acceptance criteria, comments, links |
| `IDEA.md` | the result |
| `archive/*/IDEA.md` | the results of the earlier runs. This run starts from them |

**Each claim has its reference, and each decision has its price.** A reader with no other context must
be able to check a note and to change a decision. This holds in `PROGRESS.md` and in `IDEA.md`:

- **Refs**: `path:line` @ `<sha>`, a URL, a ticket or comment id, a command with the file of its output,
  or the source of a user's words. A claim with no reference says "not verified".
- **Decision**: what you chose, and each option that you rejected.
- **Tradeoff**: what the choice costs, and why that is acceptable here.
- **Impact**: who and what it changes (users, callers, data, other tickets, a later step), and how to
  go back.

## One pass

1. Read `PROGRESS.md` and the other files of § The notes that exist. Check each old `Needs human`
   again: if a skill now lets you do the step, do it. If a ticket has no `TICKET.md`, make it.
2. Pick the **biggest unknown** between you and a clear idea, as a probe whose output answers it. The
   last `Next step` is the default. For an unknown about speed, the output is a timing beside the
   estimate.
3. Do the steps of `handmade` on it, in the working tree. If it does not move → § Stuck.
4. In a git repo, commit the files of this pass by name: `<NAME>: probe — <the step>`. Leave `.spec/`
   out of the repo.
5. Add one entry to `PROGRESS.md`:

   ```markdown
   ## <pass number> — <the unknown>
   - Observed: <the command, and the output that answered it>
   - Learned: <what is now known, one or two lines>
   - Refs: <the references of the two lines above>
   - Decision: <the choice> over <the rejected options> | none
     - Tradeoff: <the cost, and why it is acceptable>
     - Impact: <who and what it changes, and how to go back>
   - Compressed: <what you pulled out, and its callers> | none
   - Next step: <the biggest unknown that is left, as a probe>
   ```

   Add `- Needs human: <the question, and why the code cannot answer it>` for an unknown that only a
   person can settle, and take the next unknown.
6. Go into the next pass.

Done when: the entry is written, with its references, and with a tradeoff and an impact for each decision.

## Stuck

You are **stuck** when two passes on the same unknown gave no new fact, or the same fix failed two
times. More tries at the same level do not help. Go up one level at a time:

1. **Write the problem down** in `.spec/<NAME>/stuck-<n>.md`: the question, the facts with their
   references, each try with its output, and what is ruled out. Leave your theory out: a reader who
   gets it tends to confirm it.
2. **A fresh mind, one level up.** Start an `Agent` with only that file as its brief. On a `sonnet` or
   `haiku` session: `model: opus`. On an `opus` session: `model: opus` with `effort: high`.
3. **The `deep` kind.** Use the model and the effort of `deep` in `SESSION_KINDS` (`rig.conf`), after the
   check of USAGE.md § Budget rule. Add the result of level 2 to the file first. If the problem
   needs your whole session and not one answer, send `<NAME> | NEED | deep | <why>` and continue.
4. **The user**: § Waiting for the user, with that file as the evidence.

Take the answer as a claim: test it with a probe. Then go back to your own level. Write each level in
the entry: `- Escalated: <level> → <what it found>`.

Done when: a probe answered the unknown, or a `WAIT` names it.

## Run work goes to a Sonnet subagent

Give each VM run, build, device drive and long wait to an `Agent` with `model: sonnet` and
`run_in_background: true`. It costs less than your own calls.

- **Brief** it as a peer: the host or VM, the exact commands, the deadline, where to write the evidence
  (`.spec/<NAME>/`), and the report line that you want.
- **One job for each subagent.** Up to three small jobs of one kind can share one. It takes the VM, the
  build slot and the claims in your name. At 120k a hook tells it to report: give the rest to a new one.
- **At most 8** at the same time. Each worktree, VM and device has one subagent at a time. If the load of
  the machine is more than two times its cores (`uptime`), start heavy work on another machine or later.
- **You keep** the reasoning, the code change, the verdict on its report, and each ticket or PR write.

## Split the work, then run the tasks at the same time

At the start of each pass, and before you wait:

1. List in `PROGRESS.md` the tasks that need no result of each other: builds, test runs, device walks,
   VM runs, review rounds, a CI wait.
2. Give each one a machine. Use more than one host if you have more.
3. Start all of them in one message, as background jobs or subagents. Then do the work that needs no
   result.
4. Act on each result when it arrives.

If your brief has two or more independent tickets, send the coordinator `<NAME> | NEED | split |
<KEY list>` and start on the first one.

## Waiting for your own task

A background Bash task or subagent wakes you when it ends. If all the work that is left needs its
result, stop: the hook sees the task, lets you stop, and counts no pass.

- Give each task a deadline (`waitfor -t`, `timeout`, or a line in the brief).
- A job that the harness does not track (an MCP job, CI, another host) wakes nobody. Put one `waitfor`
  on it in a background Bash task.
- Stop each server or watcher that you started and that must not hold the run.

## Finishing

When the task is done, or no unknown is left that a probe can answer:

1. Close the gates. The Stop hook deletes `DONE` while one is open:
   - the local gates (`fanout-local` RALPH.md § Gates before DONE);
   - your own open PR, if it is a draft or has a red or pending check. Wait for the checks, fix a red
     one, and make the PR ready when the local rules let you (else ask the user). If only a person can
     clear the block, write a `WAIT`. After that, push nothing more.
2. Write `.spec/<NAME>/IDEA.md`:
   - the idea in two or three sentences, for a reader with no other context;
   - with a `PROMPT.md`: what it asked, answered;
   - the pieces and how they talk, each with the entry whose probe backs it;
   - each decision that stands, with its tradeoff, its impact and its references;
   - the `Needs human` questions, and the first step of the implementation.
3. Send the end report, and put it in your last message too.
4. Create `.spec/<NAME>/DONE`, and stop. The hook ends the session, and `ralph` closes the window.

## End report

One message to the coordinator for each end, before you write `DONE`, `WAIT` or `HANDOFF`, or exit:

    <NAME> | <STATE> | <result, one line> | notes: <path> | waits on user: <what, or none>

- `<STATE>`: `DONE`, `WAIT`, `HANDED-OFF`, or `STOPPED` for any other end.
- `notes:`: `IDEA.md` for `DONE`, else `PROGRESS.md`. For a session with no ralph, `handoff.md`.
- The local rules can add parts to the line.
- **The coordinator changes often.** Read its name before each message: `grep -m1 '^Coordinator:'
  "$(workhub --dir)/.fanout/FANOUT.md"`. That line wins over a name in your prompt. With no line and no
  name, there is no coordinator: skip the report.
- Send it with `SendMessage`. On a remote host, use the outbox (`outbox <NAME> '<line>'`).
- It does not replace a POST-READY or a NEED line. If the coordinator asked for a reply about the end,
  this line is that reply.

## Waiting for the user

Only when no other unknown is left. While other work is left, record the question and continue.

1. Add the question to `PROGRESS.md` as `- Needs human: …`.
2. Send the end report with the state `WAIT`.
3. Write the question to `.spec/<NAME>/WAIT` and in your last message: what you need, the choices with
   the tradeoff and the impact of each, your default, and the references. The coordinator only points
   the user to your window, so this text must be complete.
4. Stop. The next message of the user deletes `WAIT`, and the loop continues.

## Handoff

When you are asked to hand off, do it at once, also in the middle of a pass:

1. Add the handoff entry to `PROGRESS.md`, as HANDOFF.md § Write a handoff says (beside this file):

   ```markdown
   ## <pass number> — handoff: <the unknown in flight>
   - Observed: <what this pass ran and saw> | nothing yet
   - Uncommitted: <the files> | none
   - In flight: <the job, its machine and id, its deadline> | none
   - Refs: <the entries, files, commits and URLs that the next session needs>
   - Suggested skills: <the skills to load, and for what>
   - Next step: <where the new session continues, as a probe>
   ```
2. Send the end report with the state `HANDED-OFF`.
3. Create `.spec/<NAME>/HANDOFF`, and stop. The hook ends this session, and `ralph` starts the new one.
   Say so in your last message.
