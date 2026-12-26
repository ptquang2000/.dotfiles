# Another author's PR

Each PR gets review **rounds**, and each round is one fresh session. The session holds the
findings, shows them in its own window, and posts what the user picks there.

- **Session**: `PR-<n>-review`, kind `code`, in the detached worktree
  `<hub>/.fanout/<clone folder>/PR-<n>-review` (`<wt>`). Ledger key: `PR-<n>-review (r<r>)`.
- **Round folder**: `<wt>/.spec/PR-<n>-review/round-<r>/`, with `brief.md`, `review.md`,
  `review.json` and `replies.md`. Rounds start at 1. An earlier round can be in one of two other
  places: `<hub>/.fanout/archives/PR-<n>-review/`, or `.spec/PR-<n>-review/` of the main clone (a
  round from before 2026-12-27).

## Gates

Only the **user's own typed words** approve a write on another author's PR, in the window of the
session that posts. A relayed word (a peer, a file) does not count: ask in your own window. The
standing OKs of the local rules are the only exceptions, and only in the repos that they name. In
each other repo, a review also starts only when the user names the PR.

| Write | Needs |
|---|---|
| A review: event `COMMENT`, inline comments, a short summary with no verdict | the state check, and the user's pick of findings |
| `APPROVE` | a standing OK (APPROVE.md § Approve), else the user's word |
| Resolve a thread that the user opened | a standing OK (WATCH.md § Resolve a thread), else the user's word |
| Any text with an `@login` | the user's word on the draft |

If the user gave the word in the coordinator chat, the coordinator posts. First it writes a
`| user | "…" |` row in the live ledger that names the PR next to the words. An answer to a
numbered list gets the mapping in that row (`2 = post #12 1 3`). The post is one statement.

## State check

    rig tracker state <repo>#<n>

It prints the state, the other reviewers and `you-reviewed`. Exit 3: not open. Exit 4: open, with
another reviewer and no review of the user. Without the tool: `gh pr view <n> -R <repo> --json
state,mergedAt,author,reviews,reviewRequests`.

**Another reviewer** is a person who submitted a review in any state, or who is a requested
reviewer now. The user, the PR author, a bot, a team and a pending draft do not count.

| State | Do |
|---|---|
| Open, and no other reviewer or `you-reviewed` | go on |
| Exit 4 | no review: `<repo>#<n> already has another reviewer (<login> <state>): no review. Say "review <n>" to review it anyway.` |
| Merged | no review: `<repo>#<n> is merged (<mergedAt>): no review.` |
| Closed, not merged | no review: `<repo>#<n> is closed, not merged: no review. Say "review <n>" to review it anyway.` |

"No review" means no worktree, no round folder, no session and no subagent: only that one line to
the user and to the ledger. The words "review <n>" open a closed PR and a PR with another reviewer
for good. Copy them into a `| user |` row first. "Review all", or a list without this PR, does not
count. A merged PR stays closed to review.

**Do the check again at each of these points**, because a PR can merge or get a reviewer at any time:

- the coordinator: before the worktree, before a new round, before an approve;
- the session or subagent: at the start of each pass, before it writes `review.md`, before it posts.

**The state changed during the review:**

- Merged or closed: post nothing and keep `review.md`. Tell the user in one line. Send
  `PR-<n>-review | POSTED | none | merged before the post`. The coordinator does § 4, with no
  `tracker add`. This does not hold for a closed PR that the user said to review anyway.
- Another reviewer, before the user's first post: post nothing. Ask the user in one line:
  `<repo>#<n> got another reviewer (<login>) while the review ran: post anyway?`

## 1. Set up the round

1. Do § State check.
2. Make the worktree at the head, from the main clone: `git fetch origin pull/<n>/head`, then
   `git worktree add --detach <wt> FETCH_HEAD`. For a later round, use the same worktree: `git -C
   <wt> checkout --detach <head>`, with `<head>` from `gh api repos/<repo>/pulls/<n>
   --jq .head.sha`. Do not check out `FETCH_HEAD` there: each worktree has its own.
3. Fill [review-brief.md](review-brief.md) into `round-<r>/brief.md`. Do its bracketed parts for
   the scope and for round 2 and later, or delete them.
4. Pick who does the round:
   - **Your own subagent** (`model: opus`, in the background), if the PR changes 400 lines or
     fewer, or the round only checks fixes, **and** the round can end in APPROVE.md § Clean round.
     Prompt: `Read <wt>/.spec/PR-<n>-review/round-<r>/brief.md and do it in <wt>. You are a
     subagent: write review.md, post nothing, and answer with the DRAFT-READY line only.` If it
     has a major or a minor finding, open a session with its `review.md` as the input.
   - **A session**, for each other round. Write `PR-<n>-review: read
     .spec/PR-<n>-review/round-<r>/brief.md and do it.` to `<wt>/.spec/PR-<n>-review/brief.md`.
     Then: `fanout open --kind code S PR-<n>-review <wt> 'ralph PR-<n>-review -p' --prompt-file
     <that file>`. Renumber, and add the ledger row (`fanout` SESSIONS.md § Ledger).

Done when: the subagent or the session works on the brief.

## 2. Draft

The session writes `round-<r>/review.md` in the shape of the brief and replies `PR-<n>-review |
DRAFT-READY | <review.md> | <a> major, <b> minor, <c> nit; <top one>`. It shows the user each
finding, then the sections `## Behavior changes` and `## Files`, in its own window. The coordinator
sends only the notice line (`fanout` SKILL.md § When to tell the user).

Done when: the user typed which findings to post ("post 1,2,3 for #12", or "post none").

## 3. Post

The session posts, in its own window:

1. Do § State check.
2. Write `round-<r>/review.json`: `commit_id` (the current head), `event: "COMMENT"`, `body`, and
   `comments` [{path, line, side, body}] with exactly the picked findings.
3. Repeat the PR number and the finding numbers in a message. Run `jq . <review.json>` and check it
   against the user's words: only those findings, event `COMMENT`, no `@login`, the current head.
4. `gh api -X POST repos/<repo>/pulls/<n>/reviews --input <review.json>`. After an HTTP 5xx, read
   the reviews of the PR first. Send the POST again only if the review is not there.
5. Send `PR-<n>-review | POSTED | review | <review url>` (or `| none`).

If the word came in the coordinator chat, do steps 1–3 and send `PR-<n>-review | POST-READY |
review-json | <review.json>`.

**A reply to the author** while the session is live goes the same way: a draft in `replies.md`, the
user's word on the text, then `gh api -X POST repos/<repo>/pulls/<n>/comments/<id>/replies -f body=…`.

Done when: the ledger row has the URL of the review, or the user said post none.

## 4. Close the round

The coordinator does this:

1. `fanout close S %PANE`, set the row to `closed <date> (review <id>)`, and renumber.
2. `rig tracker add <repo>#<n>`, and start the watch if no loop runs (WATCH.md § The loop). The PR
   stays in the watch until it merges or closes, also after an approve.

A closed session stays closed, because its context has an old head. **Start round `r+1`** at § 1,
at the current head, when:

- the author pushed and the user wants a new review, or the user asks;
- the watch reports `all-resolved` (APPROVE.md § Clean round);
- a push dismissed the APPROVE with more than a re-approve covers (APPROVE.md § Dismissed APPROVE).

Done when: the row is closed and the PR is in `watched.txt`.

## Scope

The local rules can leave a part of a repo out of each review. The coordinator writes that scope
into the brief of each round, with no new ask.

- **A file outside the left-out paths** is in scope, as it works for a user without that part. A
  hunk that changes only the left-out part is out.
- **A file inside the paths** gets no finding. If it breaks code outside the paths, the finding
  goes on the line of the caller.
- **A PR that is only in the paths** has no finding, and the counts are 0. Do not approve it under
  the clean round: ask the user.

`review.md` starts with a `Scope:` line: the files left out, and the shared files that were
reviewed in part. The user can widen the scope for one PR. Record the words.
