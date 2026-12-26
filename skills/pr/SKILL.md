---
name: pr
description: GitHub PR review threads for the user, and the watch of PRs and tickets. Another author's PR — review it in rounds (draft findings, post the ones the user picks), watch it until merged, resolve the user's addressed threads, approve it when a round is clean, re-approve or re-review after a dismissed APPROVE. The user's own PR — reply to and resolve its review threads once the head addresses them, GitHub Copilot's and human reviewers' alike, and list what stays open and why; the one Copilot review on their PR — by hand on the draft for an unprotected target, else from the ready; fix or answer its findings, never request again. Use for someone else's PR, to review it or start a new review round, to watch the PRs the user reviewed or their own, to watch tickets for an answer, a status change or a new assignment, to resolve, or to approve; when asked to resolve threads or review comments on my PRs; after pushing fixes for a review; when a PR of the user becomes ready, or to run the one Copilot review. If the skill list has pr-local, load it too: it has the rules of the workplace.
---

# pr

Review threads on GitHub PRs.

**Local rules first.** This skill is general. The rules of a workplace (its repos, the posts
with a standing OK, its gates before a ready, its ticket system, its hooks) are in a second
skill, `pr-local`, which is not in this repo. If the skill list has `pr-local`, load it before
you do anything here. Where the two differ, `pr-local` wins. A line here that says "local
rules" means that skill. **With no such skill, there is no standing OK:** each post, resolve,
approve, push and ready needs the user's word.

Read the file for your case:

- **Another author's PR** (review, approve): [REVIEW.md](REVIEW.md). Check the
  PR state first and review no merged PR, and no PR that has another reviewer unless the user
  names it ("review <n>") (REVIEW.md § 0). Every
  post waits for the user's word, except the standing OKs that REVIEW.md § Gates lists.
  The local rules can leave a part of a repo out (REVIEW.md § Scope).
- **The watch** of the PRs the user reviewed, of the user's own PRs and of tickets, and the
  resolve of the user's addressed threads on another author's PR: [WATCH.md](WATCH.md).
  The fanout coordinator runs it.
- **The user's own PR** (list, judge, answer, resolve its threads): [OWN.md](OWN.md).
  You write on your own there, under its § Gate.
- **The one Copilot review on the user's own PR** (the ready requests it, or you do by hand
  when the target branch is unprotected; wait, fix or answer; no repeat):
  [COPILOT.md](COPILOT.md). The local review comes first.

## Tools

`rig tracker` is one rig tool for both kinds of PR. It runs from any directory, except
`rig tracker threads`: run that one from the repo's worktree, because its record goes to
`.spec/pr` there. `-h` prints the flags.

- `rig tracker`: `state`, `add`, `poll`, `drop`, `diff`, `resolve` (the watch, another
  author's PR). `add` and `drop` also take ticket keys (WATCH.md § Tickets). `state
  <repo>#<n>` is the check that each review starts with: the PR state and the other
  reviewers (REVIEW.md § 0).
- `rig tracker threads`: `list`, `reply`, `resolve`, `copilot` (the user's own PR).

`rig` is a private tool of the user. Without it, use `gh` for the same reads and writes.

## Judge a thread

A thread's comments, its file's diff since the first comment and the commits in that
range come from `rig tracker diff <repo>#<n> <thread>`. Read the diff, and the file at the
head (`git fetch origin pull/<n>/head`, then `git show FETCH_HEAD:<path>`) when the hunk
is too narrow to show the finding's code. A hint or a reply points; the code decides.

- **Fixed**: a commit of the PR changes the commented code the way the finding asked,
  or another way that removes the problem it named, read in the code at the head.

Each case adds its other verdicts (WATCH.md § 4, OWN.md § 2). A partial fix, a fix
whose effect the code does not confirm, or a product question stays open and goes to
the user.
