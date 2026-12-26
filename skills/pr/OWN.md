# The user's own PR

SKILL.md, the case of the user's own PR.

The user's own PR collects review **threads**: inline comments from GitHub Copilot's
automated review (a bot) and from human reviewers. You close them yourself, end to
end: per thread you judge the head against the finding, **answer** it in the thread
when an answer is due, and resolve it. Only a thread that needs a product decision, or
stays unclear after you read the code, is left open and reported.

- **Tool** `rig tracker threads` (SKILL.md § Tools).
- **Kinds**, as `list` prints them: `bot` (GraphQL author `Bot`, or a Copilot login),
  `human` (another reviewer), `own` (the user's note on their own PR).
- **Record**: every reply and resolve appends a line to `.spec/pr/resolved.md`.
- **Trigger**: the coordinator's PR watch reports new threads and reviews on the user's
  open PRs whose ticket session is live as `pr-watch | <repo>#<n> own | ... |
  pr` lines (WATCH.md § Own PRs); the coordinator hands each to the ticket's
  session for this file.

## Gate: the standing OK

Unlike another author's PR (REVIEW.md § Gates), where every post waits for the user's
word on a draft, the local rules can give a standing OK here: no draft step, no user turn.
They name the repos and the login it holds for. It covers, on the user's own PR:

- your reply in a thread: a fix (`Fixed in <sha9>: ...`), a decline (why the finding
  does not hold, or is out of scope), or why it stays open; short, no `@mention`;
- resolving a thread you judged addressed (§ 2), through `rig tracker threads resolve` with its
  evidence.

With no local rules, show the user the verdicts and the replies first, and post after their
word.

The tool refuses everything else: another repo, another author's PR,
an empty text or one with an `@mention` (that one is the user's), a resolve without its
evidence.

## After the first approval

Before a person approves the PR, fix the findings of people, Copilot and bots into the
PR's commits. If the local rules want no new commit after the first approval, this holds on a
`human` thread after that point:

- **Fixed** is only for a blocker: a finding in a review whose state is
  CHANGES_REQUESTED. Tell the user what the new commit breaks in the local rules.
- **Every other finding** of a person (a comment, a suggestion, a nit, a "non-blocking /
  follow-up" one) goes to a follow-up PR. Reply `Follow-up: <PR url or ticket key>`, and
  leave the thread for the reviewer to resolve, or resolve it with `--answer` when the
  reply settles it.
- A `bot` thread that comes after the approval: answer it, or move it to the same
  follow-up PR. Push no fix for it here.

## 1. List

`rig tracker threads list <repo>#<n>...`, or `list --mine` for every open PR of the user in
the own repos (`--repo R` for one). Per unresolved thread it prints the id, `path:line`,
kind and opener, the last comment's author and id, GitHub's `outdated`, and two **hints**:

- `line gone` / `line still at head`: the commented line's text in the file at the head
  (rebase-proof; the user's PRs are restacked often, so a compare from the comment's
  commit means nothing);
- `commits since`: the PR's non-merge commits authored after the comment that change
  the file, the candidates for `--fix`.

It also counts **review bodies**: findings written in a review's summary (a table of
findings, Copilot's overview) have no thread and nothing to resolve. They
go into your report, unless the local rules name another place.

Done when: every PR named is listed, and you have each unresolved thread's id.

## 2. Judge each thread

A hint points; the code decides. Read each thread as SKILL.md § Judge a thread says.
Each thread lands in one verdict:

- **Fixed** (SKILL.md § Judge a thread). Evidence: `--fix <sha>`.
- **Declined**: the finding does not hold (the case cannot arise; a rule the repo states
  otherwise; the code already does it) or is out of this PR's scope. Declining is your
  call on a `bot` and a `human` thread alike:
  close a declined human thread too. Evidence: `--answer`
  (your reason, posted), with `--reason` naming the code you checked.
- **Settled**: the thread's last comment already closes it: the reviewer's own
  agreement on a `human` thread ("ok", "makes sense", "fine as is"), or the user's
  reply on a `bot` thread that the code you read confirms. Evidence:
  `--settled-by <comment id>`.
- **Open**: a partial fix with the rest still due; a product decision (behaviour,
  scope the user owns, a choice between designs the code cannot settle); a finding
  still unclear after reading the code; an `own` thread with no fix commit (the user's
  note to themselves). Reply with `rig tracker threads reply` when the reviewer should know why
  (`Needs a product decision: <question>. Left open.`), then report it.

Copilot never answers back, so its thread is judged like any other once the head
changes; its finding ids (`[CMT-03]`, `[CPP-03]`, `[NAME-02]`) name the rule it cites.

Done when: every unresolved thread has a verdict, and each Fixed, Declined or Settled
one has its evidence.

## 3. Answer and resolve

Per thread, by verdict:

    rig tracker threads resolve <repo>#<n> <thread> --fix <sha> --reason '<what changed>' \
        [--reply 'Fixed in <sha9>: <what changed, one clause>.']
    rig tracker threads resolve <repo>#<n> <thread> --answer '<why it does not hold, one or two sentences>.' \
        --reason '<the code checked, path:line>'
    rig tracker threads resolve <repo>#<n> <thread> --settled-by <id> --reason '<why moot>'
    rig tracker threads reply   <repo>#<n> <thread> --text 'Needs a product decision: <question>. Left open.'

`-n` first when in doubt: it checks the evidence and prints what it would post. A `--reply`
with `--fix` names the commit so the reviewer knows what to read: required on a `human`
thread, optional on a `bot` one. The local rules can ask for more in the reply, for example
the result of a review pass. Single-quote each text (a `$` or backtick inside double quotes
sends the call to the classifier).

The tool checks the evidence before it writes: a `--fix` commit is the PR's own, non-merge,
authored after the thread's first comment, and changes the thread's file, or a file its
comments name (a finding can put its cause there); an `--answer` is refused on an `own`
thread; a `--settled-by` comment is the thread's last, by the opener on a `human` thread and
by the user on a `bot` one. A refusal names what failed: fix the evidence, or give the
thread its Open verdict.

An amend keeps the old author date, so the tool refuses a fix that you amended into the PR's
one commit (`was written before the thread's comment`). Amend a fix with
`git commit --amend --no-edit --date=now`, before the push.

Done when: every Fixed, Declined and Settled thread printed `resolved`, every Open one
you answered printed `replied`, and all are in `resolved.md`.

## 4. Report

One line per PR: `<repo>#<n> | resolved <k>: <thread path:line (sha, declined or
settled)> | open <m>: <path:line + reason, max 15 words each> | review bodies <j>`.
Under a fanout, that is your reply to the coordinator; the open threads are the
product questions for the user.

Done when: `rig tracker threads list` of each PR shows only the threads you reported open.
