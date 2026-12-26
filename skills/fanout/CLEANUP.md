# Weekly cleanup

The Stop hook of the coordinator starts it, when the weekly limit was reset after `<hub>/.fanout/last-cleanup`.
Also use it for `fanout cleanup KEY`, at any time.

1. Run `fanout cleanup` (`-n` previews). For each settled worktree it copies the notes (the `*.md` files of
   `.spec/KEY/`) to `<hub>/.fanout/archives/KEY/`, removes the worktree and keeps the branch. Files of another
   type go with the worktree, so evidence that must stay needs a line in a note that says where it was posted.
2. Read each `keep KEY PATH: why` line. If the row is `closed` and the reason is work that is not committed or
   not pushed, tell the user in one line. Do not push or discard that work.
3. Move the session folders with no repo: for each `<hub>/.fanout/KEY/` whose row is `closed`, move the folder
   to `<hub>/.fanout/archives/KEY/`. If that name is taken, add the date to it.
4. **Other hosts.** The same run cleans each other host of `nodes.txt` and moves its archives to this machine. On
   `node HOST: …` or `pull HOST: …` (exit 3), that host keeps its files: write it in the report, and run
   `fanout pull HOST` later.
5. In the ledger, set `Coordinator number:` to `0 (reset <date>)`. The next coordinator is `fanout-1`, and you keep
   your name until your handoff.

Done when: the user has one message with what was removed, what was kept and why.
