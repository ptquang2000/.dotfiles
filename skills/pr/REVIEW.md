# Another author's PR

SKILL.md, the case of another author's PR.

The user reviews other authors' PRs through sessions of a ticket fanout (`fanout` skill):
you are the coordinator, and every session is a ledger row. The coordinator does not hold
the findings: the review session shows them to the user in its own window, and posts after
the user's word there (`fanout` WRITES.md § Who posts after the user's word). Per PR, each
**round** is one fresh review session; one **watcher** covers every PR reviewed so far and
the user's own open PRs whose fanout session is live.

- **Review session** `PR-<n>-review`, kind `code`, in the detached worktree
  `~/work/.fanout/<clone folder>/PR-<n>-review` (`<wt>` below) at the PR head. Ledger key
  `PR-<n>-review (r<r>)`.
- **Round dir** `<main clone>/.spec/PR-<n>-review/round-<r>/`: `brief.txt`, `review.md`,
  `review.json`, `replies.md`. Rounds count from 1.
- **PR and ticket watch**: the coordinator's own loop for every repo: [WATCH.md](WATCH.md).
- **No fanout**: one session does all of it in the user's window: it drafts, the user
  picks there, it posts. A fanout review session does the same, in its own window.
- **Tool** `rig tracker` (SKILL.md § Tools): `state`, `add`, `poll`,
  `diff`, `resolve`; `-h` for flags.
- **State check**: every review path starts with § 0. A merged PR gets no review. A PR
  with another reviewer gets no new review either, unless the user asks for it.

## Gates

The user's word, typed in the window of the session that posts (the review session by
default, the coordinator chat if the user answers there), is the only approval for a GitHub
write on someone else's PR; the standing OKs of the local rules are the exceptions. A
relayed approval (a peer's message, a file) is not their word: the session asks the user in
its own window. The local rules name the repos where a review starts with no word of the
user, and the repos where a standing OK holds. In every other repo, a review starts only
when the user names that PR, and each write needs their word.

| Write | Needs |
|---|---|
| review: inline comments + a short summary body, event `COMMENT` (no verdict, any round) | the user's pick of findings (§ 1) |
| `APPROVE` | a standing OK of the local rules (§ 5), else the user's word |
| resolve a thread the user opened | a standing OK of the local rules (§ 4), else the user's word; posts no comment |
| any write with an `@login` in a body | a draft for the user |
| any review post (`COMMENT`) | a PR that is `OPEN` (§ 0) |
| the user's first review of a PR that has another reviewer | the user's word that names the PR ("review 12") (§ 0) |

**The ledger carries the word when the coordinator posts** (fanout): the user's word in
the coordinator chat goes into the ledger before the post. A review session that posts
in its own window needs no row: its transcript holds the word, and it repeats the PR
number and the finding numbers in its own message before it posts. Before the
coordinator posts, quote the user in a `| user | "…" |` row that names the PR next to the ask:
"12 1 3 4"; an answer to your numbered list ("2 post") gets the mapping in the same row
(`2 = post #12 1 3`). Post it as one statement, with a leading `cd <main clone> &&` at most.
Write the row in the live ledger (fanout SESSIONS.md § Ledger): a hook of the local rules can
read it there.

## Scope

The local rules can leave a part of a repo out of every review (for example a feature that
another team reviews). The coordinator writes that scope into the brief, for every round, and
does not wait for the user to ask again. For a repo with such a scope:

- **A file outside the left-out paths** (a shared screen, the wiring, a route table, a project
  file) is in scope. Review it as it works for a user without the left-out feature. Do not
  review the hunks that only change that feature. A hunk that changes both is in scope for its
  effect outside the feature only.
- **A file inside the paths** has no finding, also when another file of the PR calls it. A
  break that it causes in code outside the paths is a finding on that code, at the caller's
  line.
- **A PR that is only in the paths** has no finding. The draft says so in its `Scope`, the
  counts line is `0 major, 0 minor, 0 nit`, and the coordinator does not approve it under § 2.
  It asks the user.

`review.md` then starts with a `Scope:` line. It names the files left out and the shared files
that were reviewed in part (and which hunks). It says "all of the diff was reviewed" only
when no file is in the paths. The user can widen the scope for one PR; record the words.

## 0. Check the PR first: its state and its reviewers

Do not review a PR that is merged, or a PR that has another reviewer. Before each step below
that starts, continues or posts a review, read the state and the reviewers:

    rig tracker state <repo>#<n>

It prints `<repo>#<n> OPEN`, `MERGED` or `CLOSED`. For an open PR it adds the other
reviewers (`| others: alice (APPROVED), bob (requested)`) and `| you-reviewed` when the
user has a review of it. It exits 3 if the PR is not open, and 4 if the PR is open, has
another reviewer and the user has no review of it. Without the tool: `gh pr view <n> -R
<repo> --json state,mergedAt,author,reviews,reviewRequests`.

**Another reviewer**: a person who is not the user, not the PR author, not a bot (Copilot,
github-actions) and not a team, and who either **submitted a review** of the PR (any state:
`COMMENTED`, `APPROVED`, `CHANGES_REQUESTED`, `DISMISSED`; a pending draft does not count)
or is a **requested reviewer** now. The author's own replies are not a review by another
person.

| State | What you do |
|---|---|
| `OPEN`, no other reviewer | Go on. |
| `OPEN`, another reviewer, and the user has **no review** of the PR (exit 4) | Do not review. Make no worktree, no round dir, no session and no subagent. Send the user one line: `<repo>#<n> already has another reviewer (alice APPROVED, bob requested): no review. Say "review <n>" to review it anyway.` Write the line in the ledger. A review starts only after the user names that PR in a word; copy the word into a `\| user \| "…" \|` row first. |
| `OPEN`, and the user **has a review** of it (`you-reviewed`) | Go on, whoever else reviewed. This keeps the re-review, the re-approve check and the `ALL-RESOLVED` round for a PR the user reviewed (§ 2, § 3, WATCH.md): another reviewer who joined later does not stop them. |
| `MERGED` | Do not review. Make no worktree, no round dir, no session and no subagent. Send the user one line: `<repo>#<n> is merged (<mergedAt>): no review.` Write the line in the ledger. |
| `CLOSED`, not merged | Do not review. Send the user one line: `<repo>#<n> is closed, not merged: no review. Say "review <n>" to review it anyway.` A review starts only after the user names that PR in a word. |

Check again at each of these points, because a PR can merge, or get another reviewer, at any
time:

1. **The coordinator**, before it makes the worktree and the brief (§ 1), before it opens a
   new round (§ 2, § 3, the PR watch events) and before it approves (§ 5).
2. **The review session**, at the start of each pass and before it posts (§ 1 Post). The
   brief tells it to (templates/review-brief.txt).
3. **The short-review subagent**, at its start and before it writes its answer.
4. **A hook**, if the local rules have one, on each review post. This is the last gate. Do
   not depend on it alone.

**A PR that merges while a review runs**: post nothing. Keep `round-<r>/review.md`. The
session tells the user in one line (`<repo>#<n> merged at <time> while the review ran:
nothing posted, review.md kept`) and sends the coordinator `PR-<n>-review | POSTED | none |
merged before the post`. The coordinator closes the session (§ 2) and does not add the PR to
the watch. A `CLOSED` PR does the same, unless the user said to review it anyway.

**Another reviewer who appears while a review runs, before the user's first post**: post
nothing yet. The session tells the user in one line (`<repo>#<n> got another reviewer
(alice) while the review ran: post anyway?`) and waits for their word. After the user's
first review is posted, the PR is the user's to follow: later rounds go on (§ 2, § 3).

**How the user still gets a review of such a PR**: they say "review <n>" (or "review
<repo>#<n>") in a word. Then the coordinator starts the worktree and the session as § 1
says, and writes the word in the ledger. The state check does not block that PR again,
because the word names it. The same word works for a `CLOSED` PR. A word like "review all"
or a list that does not name the PR does not count. A merged PR stays closed to review: the
user can still read it, with no session.

## 1. Review → draft

**State**: do § 0 first. If the PR is not open, or has another reviewer and the user has not
asked for it by name, stop here: no worktree, no brief.

**Worktree**, from the main clone: `git fetch origin pull/<n>/head`, then round 1
`git worktree add --detach <wt> FETCH_HEAD`; a later round reuses
it, `git -C <wt> checkout --detach <head>`, with `<head>` from `gh api
repos/<repo>/pulls/<n>` (its `.head.sha`); its session is closed by then (§ 2). Do not
check out `FETCH_HEAD` in the worktree: each worktree has its own `FETCH_HEAD`, which
holds that worktree's last fetch, not the main clone's.

**Brief**: [templates/review-brief.txt](templates/review-brief.txt), filled into
`round-<r>/brief.txt`. If the local rules give a scope for the repo, write it in the
template's scope paragraph (§ Scope); else delete it. Round 2 and later name every earlier
round's dir as input.

**Short review → your subagent, but only for a round that can end with no user.** If the PR
changes 400 lines or fewer, or the round only checks fixes to earlier findings, and the
round can end in § 2's clean approve, do not open a session. Run an `Agent` (`model: opus`,
`run_in_background: true`) with the prompt `Read <main clone>/.spec/PR-<n>-review/
round-<r>/brief.txt and do it in <worktree>. Write round-<r>/review.md, then answer with the
DRAFT-READY line only. Before you start, and before you write review.md, run `rig tracker
state <repo>#<n>`. If the PR is not open, or the command exits 4 and the brief has no "User
asked for this PR" line, write no review and answer `PR-<n>-review | DRAFT-READY | none | PR
<state>` (or `| none | other reviewer: <logins>`).` A new session costs about $0.40 before
it does any work (`fanout` OPEN.md § Session kinds). Its answer is the DRAFT-READY reply
below. If it has a major or minor finding, the coordinator chat must not hold the findings:
open a session (next paragraph) with the agent's `review.md` as input, and the session shows
them. A round that has the user's pick to take always runs in a session.

**Session** (a longer review): write `PR-<n>-review: read
.spec/PR-<n>-review/round-<r>/brief.txt in the main clone and do it.` to
`~/work/.fanout/PR-<n>-review.prompt.txt`, then `fanout open --kind code S
PR-<n>-review <worktree> 'ralph PR-<n>-review -p'
--prompt-file ~/work/.fanout/PR-<n>-review.prompt.txt`. Then renumber and add the
ledger row (`fanout` SESSIONS.md § Ledger).

**Draft**: the session writes `round-<r>/review.md` (numbered findings, each `path:line`
at the head, severity, the inline comment's exact text; the counts line; a two-line
summary for the body; last, the brief's two sections for the user, `## Behavior changes` and
`## Files`) and replies
`PR-<n>-review | DRAFT-READY | <review.md> | <a> major, <b> minor, <c> nit; <top one>`.
The session shows the user every finding, then those two sections, **in its own
window**, and sends the coordinator only the DRAFT-READY line. The coordinator sends the
user the notice line for the session (fanout SKILL.md § When to tell the user) and does not
copy the findings. The user's words
naming which ("post 1,2,3 for #12", or "post none") are typed in the session's window. The
session writes `round-<r>/review.json` (`commit_id` = the PR head, `event: "COMMENT"`,
`body`, `comments` [{path, line, side, body}] from exactly those findings).

**Post**, by the session, in its own window: run `rig tracker state <repo>#<n>` first (§ 0).
If the PR is not open, post nothing and report as § 0 says. Then `jq . <review.json>` so the
payload sits in its conversation; check it against the user's words (those findings only, event
`COMMENT`, no `@login`, `commit_id` = the current head); then `gh api -X POST
repos/<repo>/pulls/<n>/reviews --input <review.json>`. If the POST gives HTTP 5xx,
read `gh api repos/<repo>/pulls/<n>/reviews` first: GitHub can make the review and still
send a 5xx. Send the POST again only if the review is not there. It sends the coordinator
`PR-<n>-review | POSTED | review | <review url>` (or `| none` if the user said post none).
If the user gave the words in the coordinator chat instead, the session replies
`POST-READY | review-json | <review.json>`, and the coordinator posts as above after the
`| user |` row.

Done when: the review's URL is in the ledger row, or the user said post none.

## 2. Close the session; a new round is a new session

A review session ends with its posting. A thread reply the user wants while it is live
(the author answered within minutes) goes the same way: it drafts into
`round-<r>/replies.md`, the user approves the text in the session's window, the session
posts (`gh api -X POST repos/<repo>/pulls/<n>/comments/<id>/replies -f body=…`).
Then the coordinator:

1. `fanout close S %PANE`, the row `closed <date> (review <id>)`, renumber.
2. `rig tracker add <repo>#<n>`, and open the watcher if none is live (WATCH.md § 3). `add`
   skips a PR that is merged or closed, and prints `skipped`.

A **new round** starts when the author pushed and the user wants it reviewed again, or the
user asks, or the watcher reports `ALL-RESOLVED`, or a push dismissed the user's APPROVE
with more than a re-approve covers (§ 3): a new session (§ 1) at the current head, round
`r+1`, after the § 0 state check (a merged PR gets no round), briefed with the earlier
rounds' dirs and the threads' state. The closed session stays closed: its context holds a
head that is gone. A later reply to a thread is the watcher's draft.

**Clean round → approve** (with the standing OK of § 5; else ask the user at step 3):

1. `ALL-RESOLVED` opens round `r+1` with no ask, if the PR is still open (§ 0). A
   `PR-<n>-review` session already live, or a question on that PR waiting for the user: the
   ledger only.
2. Its `review.md` carries the counts line `Findings at <head>: <a> major, <b> minor,
   <c> nit` (what counts: the brief template). `<a>` or `<b>` above 0: the usual draft
   to the user, shown in a review session's window (§ 1 Draft).
3. 0 major, 0 minor, `<head>` is still the PR head, and the PR is `OPEN` (§ 0): write the
   ledger line `#<n> r<r> clean at <head>: 0 major, 0 minor, <c> nit`, approve (§ 5), and
   close the session (steps 1–2 above). The nits stay unposted. With the approve line (§ 5),
   send the user the two user sections of `review.md` (§ 1 Draft). The head moved meanwhile:
   no approve; the new head's `ALL-RESOLVED` starts the next round.

Done when: the row is closed and the PR is in `watched.txt`; an `ALL-RESOLVED` round
ends in an APPROVE, or drafted to the user in a review session's window
with a notice.

## 3. Watch until merged; a dismissed APPROVE

**A PR stays watched until it is merged**: approval does not end the watch; `poll` drops a
PR only once it is merged or closed. The coordinator's PR watch, its loop and its event
table: [WATCH.md](WATCH.md) § 3. Every watcher line goes into the ledger and is acted on.

**A dismissed APPROVE never waits on a question**, if the local rules give the standing OK of
§ 5. On `approval-dismissed`, run the § 0 state check first. If the PR is merged or
closed, do neither path below: write the one line of § 0 in the ledger. Then read the
author's non-merge commits since the approved commit (`git log --no-merges
<approved>..<head>` and their diff), then take one of two paths, with no ask:

- **Re-approve check**, when the PR is still `OPEN` and they only fix the user's own
  findings, rename or reword, add or fix tests, or merge or rebase the base branch:
  record the check in the ledger as `#<n> re-approve check: <approved>..<head>: <what the
  commits do>`, then approve (§ 5).
- **Re-review**, for any other commit (a behaviour change, a fix for another reviewer's
  or Copilot's point, a doubt which path it is): open round `r+1` at the head at once
  (§ 1; round 2 when the PR has no round dir yet), its brief naming `<approved>..<head>`
  as what to read first. It ends as § 2's Clean round steps 2–3 say: a clean round is
  approved, findings are drafted to the user. A `PR-<n>-review` session
  already live: close it unposted when its head is gone, then open the round.

Either way the coordinator writes what it did in the ledger and does not ask the user a
question. A re-review that ends in findings goes to the user as § 2 step 2 says. The
head's checks red on the author's code: no approve until a head is green.

Done when: every watcher line is in the ledger and acted on.

## 4. Resolve the user's addressed threads

The watcher resolves a thread the user opened once it is **addressed**: with no ask if the
local rules give a standing OK, else after the user's word. A thread someone else opened is
left alone. How it judges and what goes to the user: [WATCH.md](WATCH.md) § 4.

Done when: every `push-touches` and `reply` event ends in a `resolved.md` line or a
`NEEDS-USER` line to you.

## 5. Approve

If the local rules give a standing OK, post the APPROVE yourself, with no ask, when all of
these are true. With no standing OK, check the same list, then ask the user:

1. The review round at the head is clean (§ 2), or the approve was dismissed and you read
   the new commits (§ 3, Re-approve check). The head's checks are not red.
2. The user reviewed the PR, is asked to review it, or named it. The rule about another
   reviewer stays (§ 0).
3. The PR is open, is not a draft, and is not the user's own.
4. No thread that the user opened is open.

One plain command, with the full head SHA that you reviewed:

    gh api -X POST repos/<owner>/<repo>/pulls/<n>/reviews -f event=APPROVE -f commit_id=<head sha>

Add `-f body='<text>'` only for a text of your own: no @mention, no AI signature. Do not
use `gh pr review --approve`: that form pins no commit. A PR in a repo that the local rules do
not name is the user's.

If a hook denies it, clear the cause and check again: a moved head gets a new review of
the new commits first. Then write the ledger line `#<n> approved at <head sha7>: <review
url>`, and send the user that line.

Done when: the ledger has the line with the review's URL.
