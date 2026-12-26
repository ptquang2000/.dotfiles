# Weekly cleanup

On each weekly reset of the usage limit, clean the coordinator's folder. The status line
saves the next reset time. The coordinator's Stop hook sees a reset newer than
`~/work/.fanout/last-cleanup` and tells you to run the cleanup.

1. Run `fanout cleanup` on this Mac (`fanout -h` says what it does: it copies the notes
   of each settled worktree to `~/work/docs/KEY/`, removes the worktree, keeps the
   branch, moves `FANOUT-archive.md` and writes `last-cleanup`). The notes are only the
   `*.md` files of `.spec/KEY`, and the `.ralph/KEY` folder of an old run. Build output
   stays behind and goes with the worktree.
2. Read each `keep KEY PATH: why` line. If the row is `closed` and the reason is
   uncommitted or unpushed work, tell the user in one line. Do not push or discard that
   work yourself.
3. The same run then cleans each other Windows node of `nodes.txt` (`rig fanout cleanup
   --live K1,K2` as a rig job, with the ledger's live keys), and moves that node's
   `~\work\docs\` into `~/work/docs/` on this Mac (`fanout pull`). The node's disk
   keeps no notes. A KEY folder that is on the Mac already gets the node's folders; a
   name that is there too comes in as `NAME-HOST`. If a node is offline or a step
   fails, the run says `node HOST: …` or `pull HOST: …`, the node keeps its files, and
   the exit code is 3. Write it in the report and continue. A pull of 3 GB takes
   about 30 minutes (1.7 MB/s). Run `fanout pull HOST` again later for that node only.
4. Reset the coordinator number: in the ledger, set the `Coordinator number:` line to
   `0 (reset <date>)`. The next coordinator after you is then `fanout-1`. You keep your
   own name until your handoff. Do not edit other ledger lines for this. The old
   numbers stay in the `Coordinator:` history and in `FANOUT-archive.md`, which the
   cleanup moved.
5. Report in one message what was removed, what was kept and why.

`fanout cleanup -n` previews (also on the nodes). `fanout cleanup KEY...` cleans only
those keys, at any time, and does not write `last-cleanup`. `fanout pull [-n] [HOST...]`
moves the nodes' notes at any time.
