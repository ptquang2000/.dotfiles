<!-- Template. Fill each <…>, do or delete each [bracketed] part, then delete this line. -->
# Review of <repo>#<n>, round <r>

- Author <login>. Head <sha>, base <branch>. Coordinator: <name>.
- Ticket <KEY>: read its description and acceptance criteria.
- Your worktree: <wt>, detached at the head. Round folder: `.spec/PR-<n>-review/round-<r>/`.

[User asked for this PR: "<the user's words>", <date>. The PR has another reviewer, or is closed.]

[Scope: do not review <the left-out part>. Left out: <paths>. The rules are in `pr` REVIEW.md § Scope.
Start review.md with the `Scope:` line.]

[Earlier rounds, your input: <the folders of rounds 1 to r-1>. For each posted finding, say if the head
fixes it, the author's reply settles it, or it still stands, with the code. Raise a settled finding
again only when the code now contradicts what settled it. Read first what changed since <old sha>.
Decisions of the user, not to raise again: <id: one-line reason, or "none">.]

## 1. Check the state

Do `pr` REVIEW.md § State check now, before you write review.md, and before a post. It says what to do
if the PR merged, closed or got another reviewer. Exit 4 with the line "User asked for this PR" above
is not a stop.

## 2. Review

1. **Correctness** against the ticket. Then style and tests.
2. **Two-step check**: load the `handmade` skill, and compare the PR with the "Done when" of its steps
   2 and 3, its PLATFORM.md, its STYLE.md and its pressure test. Each such point is a nit. If it also
   gives a wrong result, rate it as that defect. "Observed" is a run that you can read: a test with its
   result, CI, the PR body, a test report on the ticket. A comment gives the reason from the code, and
   does not name the skill or the check.
3. **Existing threads**: do not repeat a point that another reviewer or a bot raised. List those
   threads at the top of review.md, one line each.

Build or run tests only as the local rules say, else ask the coordinator: `PR-<n>-review |
BUILD-REQUEST | <what> | <why>`. Put a probe in your scratchpad, not in the worktree.

## 3. Write review.md

**Findings**, with numbers. Each one has `path:line` at the head, a severity (major, minor, nit) and the
exact text of the inline comment: short, as a question or a suggestion. Only a major blocks. Start the
text of a minor and of a nit with "Non-blocking / follow-up:". Then a summary of two lines for the review
body. Write no verdict and no @login.

**The counts line**, in exactly this shape. It counts the new findings and the earlier ones that stand:

    Findings at <head sha>: <a> major, <b> minor, <c> nit

**Two sections for the user**, at the end. They never go into a post. They cover each part of the diff
that is in scope.

    ## Behavior changes
    1. <the change, one line>
       - Old: <behavior> (`path:line` @ <sha8>). New: <behavior> (`path:line`).
       - Ticket: <OTHER-KEY> (<assignee>, <status>) wanted <what>. This PR keeps it | changes it: <how>.
       - Impact: <who sees a difference>; <data, server load, upgrade, dependent PRs, risk: only what applies>.

    ## Files
    Two-step: passed | not passed (#<finding>, …) | no code
    - `<path>`: <what the change does>; improve: <a few words> (#<finding>)

- One block for each change that a user or a caller of the code can see. With none: `None: <why>`. The
  user reads the section in about one minute.
- **Old** is the released version, else the base branch. If the base already differs from the release,
  add `Base: <behavior>`.
- **Ticket**: each related ticket of another person, from the history of the changed lines and the links
  of the ticket. Read them through a subagent. With none: `Ticket: none found`. With no tracker, leave
  the line out.
- A claim with no proof says "not verified".
- One line for each changed file. Leave out `improve:` when the file has no finding.

## 4. Reply

Send the coordinator: `PR-<n>-review | DRAFT-READY | <review.md path> | <a> major, <b> minor, <c> nit;
<top one, 20 words at most>`. **A subagent stops here** and posts nothing.

A session then shows the user each finding and the two sections in its own window, and waits. After the
user's own words there, do `pr` REVIEW.md § 3.
