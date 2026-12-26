---
name: pr
description: GitHub PR review threads, and the watch of PRs and tickets. Use to review another author's PR or start a new review round; to approve it, or approve again after a dismissed APPROVE; to resolve the user's addressed threads there; to answer and resolve the review threads on the user's own PR (a bot's and a person's), also after a push that fixes a review; to watch PRs (reviewed or own) until they merge, and tickets for an answer, a status change or a new assignment. If the skill list has pr-local, load it too, because it has the rules of the workplace.
---

# pr

**Local rules first.** This skill is general. The rules of a workplace (its repos, the posts
with a standing OK, its gates before a ready, its ticket system, its hooks) are in a second
skill, `pr-local`, which is not in this repo. If the skill list has `pr-local`, load it before
you do anything here. Where the two differ, `pr-local` wins. A line here that says "local
rules" means that skill. **With no such skill, there is no standing OK:** each post, resolve,
approve, push and ready needs the user's word.

Read the file for your case:

- **Another author's PR** (review, approve): [REVIEW.md](REVIEW.md). Start with its § 0: it
  stops the review of a merged PR, and of a PR that has another reviewer. Every post waits
  for the user's word, except the standing OKs of its § Gates.
- **The watch** of the PRs the user reviewed, of the user's own PRs and of tickets, and the
  resolve of the user's addressed threads on another author's PR: [WATCH.md](WATCH.md).
  The fanout coordinator runs it.
- **The user's own PR** (list, judge, answer, resolve its threads): [OWN.md](OWN.md).
  You write on your own there, under its § Gate.

## Tools

`rig tracker` is one rig tool for both kinds of PR. `-h` prints the flags.

- `rig tracker`: `state`, `add`, `poll`, `drop`, `diff`, `resolve` (the watch, another
  author's PR). It runs from any directory.
- `rig tracker threads`: `list`, `reply`, `resolve` (the user's own PR). Run it from the
  repo's worktree, because its record goes to `.spec/pr` there.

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
