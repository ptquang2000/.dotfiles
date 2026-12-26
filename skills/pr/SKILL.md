---
name: pr
description: GitHub PR review threads, and the watch of PRs and tickets. Use to review another author's PR or start a new review round; to approve it, or approve again after a dismissed APPROVE; to answer and resolve the review threads on the user's own PR (a bot's and a person's), also after a push that fixes a review; to resolve the user's addressed threads on another author's PR; or to watch PRs until they merge, and tickets for an answer, a status change or a new assignment. If the skill list has pr-local, load it too, because it has the rules of the workplace.
---

# PR

**Local rules first.** If the skill list has `pr-local`, load it now. It has the rules of the
workplace: the repos, the posts with a **standing OK**, the gates and the ticket system. Where the
two differ, it wins. "Local rules" in this skill means that skill. Without it there is no standing
OK: each post, resolve, approve, push and ready needs the user's word.

## Pick the case

| Case | Read |
|---|---|
| Review another author's PR, or do a new round | [REVIEW.md](REVIEW.md) |
| Approve it: a clean round, a dismissed APPROVE | [APPROVE.md](APPROVE.md) |
| Answer and resolve the threads on the user's own PR | [OWN.md](OWN.md) |
| Run the watch, act on its events, resolve the user's addressed threads on another author's PR | [WATCH.md](WATCH.md) |
| An event of the user's own PR (`"kind": "own"`) | [WATCH-OWN.md](WATCH-OWN.md) |
| An event of a ticket (`"kind": "ticket"`) | [WATCH-TICKETS.md](WATCH-TICKETS.md) |

`<hub>` in this skill is the work hub: the folder that `workhub --dir` prints. The words
coordinator, ledger, notice line and session folder come from the `fanout` skill. With no fanout,
one session does all of it in the user's window.

## Tools

Both are parts of `rig`, a private tool of the user (`-h` prints the flags). Without it, use `gh`
for the same reads and writes.

- `rig tracker` (`state`, `add`, `poll`, `drop`, `diff`, `resolve`): the watch, and another
  author's PR. It runs from any directory.
- `rig tracker threads` (`list`, `reply`, `resolve`): the user's own PR. Run it from the
  worktree of the PR, because its record goes to `.spec/pr/` there.

## Judge a thread

A hint or a reply points, and the **code decides**. Read the thread with `rig tracker diff
<repo>#<n> <thread>`: it prints the comments, the diff of the file since the first comment, and the
commits. If the hunk is too narrow, read the file at the head (`git fetch origin pull/<n>/head`,
then `git show FETCH_HEAD:<path>`).

- **Fixed**: in the code at the head, a commit of the PR removes the problem that the finding
  named, in the way it asked or in another way.
- The other verdicts are in the file of each case (WATCH.md § Resolve a thread, OWN.md § 2).
- A partial fix, a fix that the code does not confirm, and a product question stay open and go to
  the user.
