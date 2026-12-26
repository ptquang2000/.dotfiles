# Approve another author's PR

## Approve

With a standing OK of the local rules, post it with no ask. Without one, check the same list and
then ask the user. All of these must be true:

1. The round at the head is clean (§ Clean round), or you read the commits after a dismissed
   APPROVE (§ Dismissed APPROVE). The checks of the head are not red.
2. The user reviewed the PR, is asked to review it, or named it. REVIEW.md § State check passes.
3. The PR is open, is not a draft, and is not the user's own.
4. No thread that the user opened is open.

One plain command, with the full SHA of the head that you reviewed:

    gh api -X POST repos/<owner>/<repo>/pulls/<n>/reviews -f event=APPROVE -f commit_id=<head sha>

- Use this form only: `gh pr review --approve` pins no commit.
- Add `-f body='<text>'` only for a text of your own, with no @mention and no AI signature.
- If a hook denies it, clear the cause and check the list again. A moved head needs a review of the
  new commits first.

Done when: the ledger has `#<n> approved at <head sha7>: <review url>`, and the user has that line.

## Clean round

The event `all-resolved` starts it.

1. Open round `r+1` with no ask (REVIEW.md § 1). If a `PR-<n>-review` session is live, or a question
   on the PR waits for the user, write only the ledger line.
2. Read the counts line of its `review.md`. With a major or a minor finding, it is a normal draft
   (REVIEW.md § 2).
3. With 0 major and 0 minor, and the same head: write `#<n> r<r> clean at <head>: 0 major, 0 minor,
   <c> nit` in the ledger, approve, and close the round (REVIEW.md § 4). Do not post the nits. Send
   the user the approve line and the sections `## Behavior changes` and `## Files`.
4. If the head moved, do not approve. The next `all-resolved` starts a new round.

Done when: the round ended in an APPROVE, or its draft waits for the user with a notice.

## Dismissed APPROVE

The event `approval-dismissed` starts it. With a standing OK it never waits on a question.

1. Do REVIEW.md § State check. If the PR is merged or closed, write the one ledger line and stop.
2. Read the author's commits since the approved one: `git log --no-merges <approved>..<head>`, and
   their diff.
3. Pick one path:
   - **Re-approve**, if the commits only fix the user's findings, rename or reword, add or fix
     tests, or take in the base branch. Write `#<n> re-approve check: <approved>..<head>: <what the
     commits do>` in the ledger, then approve.
   - **Re-review**, for each other commit, and when you are not sure. Open round `r+1` now, with
     `<approved>..<head>` in its brief as the first part to read. It ends as § Clean round steps
     2–4 say. If a session of an old head is live, close it with no post first.

If the checks are red because of the author's code, wait for a green head.

Done when: the PR has a new APPROVE, or a round at the new head runs.
