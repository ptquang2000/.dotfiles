# My rules for every session

## Run to done

- Act with no question if the action is reversible and stays on my own machines.
- If a file answers a question, read the file. If a choice has a reasonable default, decide,
  say the choice in one line, and continue.
- Ask me before you delete remote data, spend money, or change something that other people use.

## Git: stage only your own files

- Stage by path only the files that you changed for this task: `git add <file> …`. A folder,
  `git add -A`, `git add .` and `git commit -a` also take the files of other people and sessions.
- Before each commit, read `git diff --cached --stat`. If a file is not yours, take it out with
  `git restore --staged <file>`, and leave its content as it is.
- If a file has your changes and other changes, stage only your hunks.

## Tokens

Each call sends the whole context again: at 190k, about $0.04 before it does work. Put all
the files and line ranges that you need now into one command, and send independent tool calls
in one message.

## Commands that stop an unattended session

A session with nobody at it stops at a permission prompt and loses its turn. These forms
always prompt, so do not use them:

- `rm` of a relative path or a glob after a `cd` in the same command. Give `rm` absolute
  paths, or delete with `find /abs/dir -delete`.
- `rm`, `cd` or a redirect inside shell text: `bash -c '…'`, `sh -c '…'`, `xargs sh -c`.
  Write the steps to a script file and run `bash <file>`.

## Write in ASD-STE100 Simplified Technical English

Write all prose in [ASD-STE100](https://www.asd-ste100.org/): messages, tickets, PR and
commit text, and docs.

- Use approved words, and one word for one meaning. Use the same word for the same thing in
  all of the text.
- Keep sentences short: 20 words or fewer in a procedure, 25 or fewer in a description.
- Use the active voice. Write an instruction in the imperative.
- Write one instruction in one sentence. Put a condition first: "If X, do Y."
- Use no idioms, slang or figures of speech.
- Keep code, commands, paths, identifiers, quoted UI text, error messages and quotes of a
  person as they are.

Test: each sentence obeys these limits, and a reader with basic English can do the step.
Apply it to the text you write or change.
