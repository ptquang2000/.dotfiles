# The one Copilot review on the user's own PR

SKILL.md, the case of the user's own PR. GitHub Copilot reviews each PR **one time**. You
fix or answer each finding of that review. You do not ask Copilot again.

The review loop runs locally, before this step. Copilot is the last
check that a second, outside reviewer sees nothing the local review missed.

## Who requests

The target branch decides:

| Target | Who requests | Order |
|---|---|---|
| **Protected**, with GitHub's `copilot_code_review` rule | GitHub, 1 to 2 seconds after `gh pr ready`. Never by hand on the draft | the gates of the local rules, the ready, then § 2 below |
| **Unprotected** (for example a parent ticket's branch), or protected with no rule | You, on the draft: § 1 | § 1 to § 4 below, then the ready |

GitHub does not review a draft or a push by itself. A PR that Copilot reviewed as a draft
gets no second review at the ready, also after a retarget to a protected branch. If a repo's
own text says that an agent never requests Copilot or never marks a PR ready, do it only with
the user's standing OK (local rules) or their word.

## Level

The level is the heading of Copilot's review on the PR (`### <emoji> <verdict>`). From
low to high:

| level | heading |
|---|---|
| yellow | `🟡 Changes recommended` |
| blue | `🔵 Needs a closer look` |
| green | `🟢 Approval recommended` |

A `🔴` heading, or a heading with no known emoji, ranks below yellow. The level does not
block the ready. Each finding does: answer or fix it (§ 3). A blue or green review can
still have open findings.

`rig tracker threads copilot <repo>#<n>` prints the level, the commit Copilot reviewed, the head,
and one verdict:

| verdict | meaning | go to |
|---|---|---|
| `PASS` or `BELOW` | Copilot reviewed the head | § 3 |
| `WAITING` | a Copilot review request is pending | § 2 |
| `NONE` | no Copilot review, no request | § Who requests |
| `STALE` | Copilot reviewed an older commit, no request | § 3 if you asked once already; else § 1 |

## Who and when

- **PRs**: the user's own open PR in a repo that the local rules name (OWN.md § Gate).
  Another author's PR is out: never request Copilot there, and never push to it (REVIEW.md).
- **Yours, with no ask**: the one review request, a push of fix commits to the PR's own head
  branch, and the replies and resolves of OWN.md § 3. Push as a fast-forward; a protected
  branch stays the user's. Under a fanout, the ticket's session does this step on its own PR
  before its `DONE` (local rules). If no session owns the PR any more, the session the user
  asks does it.
- **Start** when the draft PR is complete: the checks of the local rules pass, CI is green,
  and the local review is clean. Also start it when the
  user asks for a Copilot review.
- **One request only.** Ask one time for each PR, whatever the level and the number of
  findings. A push of a fix, a rebase or a docs change after the review is not a reason
  to ask again. If the head moved and you want another opinion, run a local review.
  Do not request Copilot again. Only the user's word allows a
  second request, and `rig tracker threads copilot --request` then needs the word in your
  message to it.
- **A human review on the PR already** (a review or a comment by a person): do not
  request Copilot. Fix a finding of an earlier Copilot review into the one commit until the
  first approval. After it, push no commit for it: answer it, or put it in a follow-up PR
  (OWN.md § After the first approval).

## 1. Request by hand

Skip this step for a target where the ready requests the review.

    rig tracker threads copilot --request <repo>#<n>

The tool refuses a draft whose ready makes the request. It also refuses a pending request
and a head that Copilot already reviewed. If Copilot already reviewed this PR at an older
commit, do not request: go to § 3 with that review.

Done when: the tool prints `requested <repo>#<n> at <sha7>`.

## 2. Wait

If the verdict is still `NONE` 2 minutes after a ready into a protected target, GitHub did
not ask: do § 1. The tool allows it on a ready PR.

A review takes 4 to 7 minutes. Wait with `waitfor`, as a background Bash task:

    waitfor -t 20m -e 30s --until 'rig tracker threads copilot --wait <repo>#<n>'

- Exit 0: read the verdict it printed → § 3.
- Exit 1 (the deadline): run `rig tracker threads copilot` once. If the verdict is still
  `WAITING`, stop with `TIMEOUT` (§ 4). Do not request again.

Done when: the verdict is `PASS` or `BELOW`, or you stopped with `TIMEOUT`.

## 3. Fix or answer

Run OWN.md §§ 1–3 on the PR. Each Copilot finding of the review is a `bot` thread.

- **The finding holds**: change the code, commit, and do the local review and the checks of
  the local rules, then push. Resolve the thread with `--fix <sha>` and the
  result of the review pass in `--reply` (OWN.md § 3).
- **The finding does not hold**: resolve it with `--answer`.
- **A product decision**: reply and leave it open (OWN.md § 2, Open). The step stops
  with `OPEN` (§ 4). A draft stays a draft, and a ready PR stays ready, until the user
  decides.

Do not request a new review after a fix. If a fix changes product code after the PR's
acceptance test, check that the test still covers the new head. Wait for CI to go
green again on the new head.

Done when: every unresolved Copilot thread has its verdict, every fix is pushed, and CI
is green on the head.

## 4. Report

One line per PR:

    <repo>#<n> | copilot <level> at <head sha7> | once | reviewed <sha7> | fixed <x> | answered <y> | stop: DONE|OPEN|TIMEOUT | open <m>: <path:line + reason>

- `<level>` is the level of the one review.
- `at <head sha7>` is the PR's head when you send the line, after your fix commits. A
  check of the local rules can accept only a line at the head. If the
  head moves after the line (a rebase), write the line again with the new head. Do not
  request a new review.
- `reviewed <sha7>` is the commit that Copilot reviewed.
- `DONE`: no Copilot thread is open. A draft may go ready, and a ready PR may go to its
  next step (local rules). Each other stop holds that step and goes to the user with the open
  findings: under a fanout in the end report to the coordinator, alone in your reply. After
  a `TIMEOUT` or an `OPEN`, the user decides if the PR goes on with no answer or with the
  open finding.

Done when: the line is sent, `rig tracker threads copilot <repo>#<n>` shows the level you
reported, and on `DONE` `rig tracker threads list <repo>#<n>` shows no open `bot` thread.
