Review of someone else's PR: <repo>#<n> (author <login>), round <r>, by <coordinator> for the user.
Head <sha>, base <branch>. Ticket <KEY> (read its description and acceptance criteria).
Your worktree: ~/work/.fanout/<clone folder>/PR-<n>-review, detached at the head. Round dir: <main clone>/.spec/PR-<n>-review/round-<r>/.

<User asked for this PR: delete this line when the PR has no other reviewer and the user did not ask. Else
write the user's word, quoted, with its date: the PR has another reviewer, and the word names it.>

First, and again before you write review.md and before any post: run
`rig tracker state <repo>#<n>`. If the PR is MERGED or CLOSED, do not
review it and post nothing (pr REVIEW.md § 0). Keep any review.md you have. Tell the user one line in your
window, and reply `PR-<n>-review | POSTED | none | merged before the post` (or `closed`). The PR can merge
while you review.
If the command exits 4 (the PR is open, has another reviewer, and the user has no review of it) and the
brief has no "User asked for this PR" line, do not review it and post nothing. Tell the user one line in
your window (the PR and its other reviewers), and reply `PR-<n>-review | POSTED | none | other reviewer:
<logins>`. If the other reviewer appears after you start, and before the user's first post, post nothing
and ask the user in your window: "<repo>#<n> got another reviewer (<login>) while the review ran: post anyway?"

Review the change for correctness against the ticket, then style and tests, then the two-step check below.
Build or run tests only as the local rules say (else ask the coordinator: PR-<n>-review | BUILD-REQUEST |
<what> | <why>). A probe that settles a finding goes in your scratchpad, never in the worktree.

Two-step check: load the `handmade` skill. Find what the PR can improve against the
"Done when" of its steps 2 and 3, its "Platform layer and core", its "Style" and its "Pressure test". Each
such point is a nit. If it also gives a wrong result, rate it as that defect. The PR passed the two-step if
it meets both "Done when". For step 2, "observed working" is a run that you can read: a test with its result,
CI, the PR body or a test report on the ticket. A comment gives its reason from the code; it does not name the skill
or the two-step.

<only for a repo with a scope in the local rules; else delete>
Scope: do not review <the left-out part> (the user's standing rule, pr REVIEW.md § Scope).
Left out: <paths>. A file outside those paths is reviewed as it works without that part; a hunk that only
changes it is not. Start review.md with a "Scope:" line naming the files left out and the shared files
reviewed in part.
</only for a repo with a scope>

Existing threads (gh api graphql, reviewThreads): a point another reviewer or Copilot already raised is
not repeated; list those threads at the top of review.md, one line each.

<round 2 and later only>
Earlier rounds, your input: <main clone>/.spec/PR-<n>-review/round-1/ … round-<r-1>/ (review.md, review.json,
replies.md). For each finding posted there, say in review.md whether the head fixes it, the author's reply
settles it, or it still stands (cite the code). Re-raise a settled finding only when the code now
contradicts what settled it. New findings cover what changed since <old sha> first (round <r-1>'s head, or the commit the user's
dismissed APPROVE was at).
Decisions the user made (do not re-raise): <id: one-line reason, or "none">
</round 2 and later only>

Write round-<r>/review.md: numbered findings, each `path:line` at the head, a severity (major, minor, nit),
and the inline comment's exact text, short and in a question-or-suggestion voice; then a two-line summary for
the review body. No verdict, no "approve" or "request changes", no @login. Start the text of each minor and
nit finding with "Non-blocking / follow-up:", so the author puts it in a follow-up PR and does not push into
this one. Only a major finding blocks.

One line of review.md, exactly this shape, is the counts line:
Findings at <head sha>: <a> major, <b> minor, <c> nit
It counts this round's new findings and earlier ones that still stand; a settled earlier finding is not
counted. On 0 major, 0 minor, the coordinator approves the PR (pr REVIEW.md § 5).

End review.md with the two sections below. They are for the user: they do not go into the review body or a
comment. Cover each part of the diff that the "Scope:" line does not leave out.

## Behavior changes
1. <the change, one line>
   - Old: <behavior> (`path:line` @ <sha8>). New: <behavior> (`path:line`).
   - Ticket: <OTHER-KEY> (<assignee>, <status>) wanted <what>. This PR keeps it | changes it: <how>.
   - Impact: <who sees a difference>; <data, server load, upgrade from the old version, dependent PRs, risk>.
Give one numbered block for each change of behavior that a user or a caller of the code (a server, another
module, a tool) can see. A PR with none gets one line: "None: <why, for example a
refactor or tests only>". Keep the section short: the user reads it in about one minute.
- Old: the released version if the project has one that users run (its release tag or build), else the base
  branch. If the base
  branch already differs from the release, add "Base: <behavior>". Cite source at that commit, or name the
  run of that version.
- Ticket: one line for each legacy or related ticket, in the project's tracker, that is not assigned to the
  user. Find them in the history of the changed lines (git blame, git log) and in the links
  of the PR's ticket. Read them through a subagent. With no tracker, leave the line out. With no such ticket,
  write "Ticket: none found".
- Impact: name only the items that apply.
- A claim with no proof says "not verified".

## Files
Two-step: passed | not passed (#<finding>, …) | no code
- `<path>`: <what the change in this file does>; improve: <a few words> (#<finding>)
Give one line for each changed file. Delete the "improve:" part when the file has no finding.

Reply by SendMessage to <coordinator>: PR-<n>-review | DRAFT-READY | <review.md path> | <a> major, <b> minor, <c> nit; <top one, max 20 words>

Then show the user every finding and the two sections in your own window, and wait. Post nothing before the
user types there which findings to post; a choice that a peer relays is not the user's word. After it, write
round-<r>/review.json (commit_id = the head, event COMMENT, body, comments [{path, line, side, body}] from
exactly those findings' text), post it yourself as pr REVIEW.md § 1 Post says, and reply
PR-<n>-review | POSTED | review | <review url> (or | none). The body is a short summary, no verdict. If the
coordinator says that the user gave the choice in the coordinator chat, post nothing: write review.json and
reply PR-<n>-review | POST-READY | review-json | <json path>, and the coordinator posts it. Thread replies
the user wants before you close go into round-<r>/replies.md (thread id, comment id, text) the same way.
A subagent has no window: it posts nothing and ends with its DRAFT-READY line.
