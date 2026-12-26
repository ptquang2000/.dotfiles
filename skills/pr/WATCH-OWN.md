# The watch: the user's own PRs

The coordinator only **routes** these events (`"kind": "own"`, with a `route`). The fix, the reply
and the resolve belong to the session of the ticket.

## Which PRs

- **With a live session**: each open PR that is not a draft joins by itself. A session is live when a
  tmux window has the name of the head branch or of its ticket key, on this machine or on a host of
  the cluster. The first poll reports only open work: threads, red checks, a conflict. When the
  session closes, the PR leaves with no event.
- **With no live session**: in the ticket repos (`TRACKER_PROJECTS`), the watch still reports the
  merge, a conflict, and a review or comment of a person. To watch its checks, open its session.
- A host that does not answer gives one line. Its PRs keep their last state.

## Events

| Event | When | Route |
|---|---|---|
| `review` | a new review of another person (a bot's overview does not count) | CHANGES_REQUESTED: `finish`. COMMENTED with a body: `pr`. APPROVED: `user` |
| `comments` | new comments of others, Copilot too, on open threads; one event for each PR | `pr`; `user` in a repo that is not the user's |
| `review`, `comments` on a PR with no live session | a person wrote; bots do not count | `user` |
| `approval-dismissed` | a reviewer's APPROVE is dismissed | `user` |
| `checks` | the checks of the head ended: `state` is `failure` (with the names) or `success` | `ticket-session` |
| `conflicting` | the PR has a new conflict with its base (WATCH.md § Conflicts) | `ticket-session`; `user` with no live session |
| `merged` | it merged; `ticket` is its key, or null | `finish` |
| `closed` | it closed with no merge | `none` |

## Act on the route

| Route | Do |
|---|---|
| `pr` | the ticket's session runs OWN.md on the PR |
| `finish` | the ticket's session fixes the findings, then runs OWN.md. The local rules can start a fix round |
| `finish` on `merged` | the merge step of the local rules (the next ticket status, a test of the merged build). Without local rules, one line to the user. With no ticket key, the ledger only |
| `ticket-session` | send the event to the ticket's session. On `failure` it fixes the checks, on `success` it continues the step that waited, on `conflicting` it rebases. If the session is gone, the ledger only |
| `user` | the notice line for the session that holds the PR (`fanout` SKILL.md § When to tell the user). For a PR with no session, one line with the PR and its base. Do not copy the thread or the findings |
| `none` | the ledger only |

**Ledger line**: `pr-watch | <repo>#<n> own | <EVENT> | <path:line or —> | <gist, 25 words at most> | <route>`.

Done when: each event is in the ledger and its route has it.
