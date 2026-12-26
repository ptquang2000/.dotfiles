# The user's own PR

You close the review threads yourself: judge each one at the head, answer it when an answer is
due, and resolve it. Only a product decision, or a thread that stays unclear after you read the
code, stays open. In a fanout, a line `pr-watch | <repo>#<n> own | … | pr` starts this.

## Gate

The local rules can give a standing OK here, with the repos and the login that it holds for. It
covers, on the user's own PR:

- a short reply with no `@mention`: a fix (`Fixed in <sha9>: …`), a decline, or why it stays open;
- the resolve of a thread that you judged (§ 2), through the tool and with its evidence.

Without local rules, show the user the verdicts and the replies, and post after their word.

## After the first approval

Before a person approves, fix the findings into the commits of the PR. If the local rules want no
new commit after the first approval, then from that point:

- **A blocker** (a finding in a review with the state CHANGES_REQUESTED) gets a fix. Tell the user
  what the new commit breaks in the local rules.
- **Each other finding** goes to a follow-up PR. Reply `Follow-up: <PR url or ticket key>`. Leave a
  person's thread for them to resolve, or resolve it with `--answer` when the reply settles it.
- **A new `bot` thread**: answer it, or move it to the follow-up PR. Push no fix for it here.

## 1. List

`rig tracker threads list <repo>#<n>...`, or `list --mine` for each open PR of the user (`--repo R`
for one repo). For each open thread it prints the id, `path:line`, the opener's kind (`bot`,
`human`, or `own` for the user's note), the last comment, and two hints:

- `line gone` or `line still at head`: the text of the commented line at the head;
- `commits since`: the commits after the comment that change the file (candidates for `--fix`).

It also counts the **review bodies**: findings in the summary of a review. They have no thread, so
they go into your report, unless the local rules name another place.

Done when: you have the id of each open thread of each PR.

## 2. Judge

Read each thread as SKILL.md § Judge a thread says, and give it one verdict:

| Verdict | When | Evidence |
|---|---|---|
| **Fixed** | SKILL.md § Judge a thread | `--fix <sha>` |
| **Declined** | the finding does not hold, or is out of scope. This is your decision, for a bot and for a person | `--answer '<why>'`, and `--reason` with the code that you read |
| **Settled** | the last comment closes it: the reviewer agrees on a `human` thread, or the user's reply on a `bot` thread that the code confirms | `--settled-by <comment id>` |
| **Open** | a partial fix; a product decision; a finding that is not clear after you read the code; an `own` note with no fix | a reply, if the reviewer must know why |

A bot never answers back, so do not wait for it. Its finding id (`[CMT-03]`) names its rule.

Done when: each open thread has a verdict, and each Fixed, Declined or Settled one has its evidence.

## 3. Answer and resolve

    rig tracker threads resolve <repo>#<n> <thread> --fix <sha> --reason '<what changed>' \
        [--reply 'Fixed in <sha9>: <what changed, one clause>.']
    rig tracker threads resolve <repo>#<n> <thread> --answer '<why it does not hold>.' \
        --reason '<the code that you read, path:line>'
    rig tracker threads resolve <repo>#<n> <thread> --settled-by <id> --reason '<why>'
    rig tracker threads reply   <repo>#<n> <thread> --text 'Needs a product decision: <question>. Left open.'

- `-n` checks the evidence and prints the post, and changes nothing.
- A Fixed `human` thread needs `--reply`. The local rules can ask for more in it.
- Put each text in single quotes.
- If the tool refuses, it names the evidence that failed. Correct it, or make the thread Open.
- **An amended fix** keeps its old author date, and the tool then refuses it (`was written before
  the thread's comment`). Amend with `git commit --amend --no-edit --date=now` before the push.

Done when: each Fixed, Declined and Settled thread printed `resolved`, and each answered Open one
printed `replied`. The tool writes each one to `.spec/pr/resolved.md`.

## 4. Report

One line for each PR. In a fanout, send it to the coordinator:

    <repo>#<n> | resolved <k>: <path:line (sha, declined or settled)> | open <m>: <path:line + reason, 15 words at most> | review bodies <j>

Done when: `list` shows only the threads that you reported as open.
