---
name: handmade
description: Write new code handmade — usage code first, make the next step work directly, then compress what repeats; platform layer per OS over a plain-data core. Use before writing a ticket's fix or feature, fresh or resumed from a handoff, unless you can already name its pieces and how they talk; when refactoring code across platforms; or when about to design a layer, interface or abstraction before the code that needs it exists.
---

# Handmade

Architecture is **discovered**, not drawn. You cannot see the destination from here, so
drive toward it the way you drive at night: aim at the goal, and travel only as far as
the headlights show. The goal shapes the current task in one way only: the task's
result has to stay compatible with the *next* task that also points toward the goal.

The method is **compression**: treat the code like a dictionary compressor would, and
make it *semantically* smaller (no meaning written twice), not physically smaller.
Usable before reusable. Where the ideas come from, with links:
[PHILOSOPHY.md](PHILOSOPHY.md).

The repository's own `CLAUDE.md` / `AGENTS.md` and its existing conventions (naming,
error types, logging, build) outrank the style below wherever they disagree. Never name
this skill's sources in a work repository's files, commits or PRs: the rules stand on
their own reasons.

## Refactoring runs the same loop

A refactor is new code by another name: name the destination, take the next move (one
meaning, out of the platform layers into the core), observe it (build and tests on every
platform it touches; a VM run where it changes what runs against the OS), compress, and
take the next. Each loop ends in a small commit. The commits are the plan: no plan
document up front, and no approval gate before the first move.

## When the shape is already known

If you have solved this exact problem before (a platform layer you have written, a
protocol you know end to end), start from the structure you know and skip to step 3
as a final tidy-up. The two-step is for **unknown** territory: if you cannot name, from
experience, the pieces and how they talk to each other, you are in unknown territory.

## Steps

### 1. Headlights: name the destination and the next step

Write two lines, in the conversation or the plan:

- **Destination**: one sentence about the eventual goal. It is a heading to steer by.
  It is not a spec.
- **Next step**: the smallest piece of work that does something **observable** (prints,
  draws, returns, passes a test) and moves toward the destination.
- **Cost**, if the step loops over data or moves it: the expected cost, written before the
  code. Count the items, the work per item and the bytes moved. Name the limit the hardware
  sets (memory bandwidth, one add per cycle). Step 2 tests this number.

Done when: the next step can be checked by running something, you can say how it
leads on to some following step, and a step with a cost has its estimate.

### 2. Explore: usage code first, make it work directly

Write the **usage code** first: the call site as you wish it read, before the thing it
calls exists. Then write the code for the next step in the most direct way: inline, at
the call site, in the file where it is used, with concrete types and literal values.
Each line is a probe that teaches you what the problem actually needs. Keep new
structure to what the step itself needs to run.

Done when: the step is **observed working**, by a real run, test or output, and not
by reading the code. A step with a cost estimate also has a **timing** next to it:

- Time the real code, in the real program, with real data: a cycle counter around the block.
- To find the best case of one piece, run it again and again and keep the minimum time
  (a repetition test). Report it as the best case, not as the typical case.
- If the timing is far from the estimate, the gap is the next step.
- Stop when the timing fits the estimate or the user's need. A reasonable multiplier is
  enough; the maximum is not the goal.

### 3. Compress: pull out what repeats

Now read what you wrote alongside the code that was already there, and **compress**:
when a meaning appears a **second** time, pull it into one function or struct that both
places call. Name it after what the two uses share. A shape you have seen only once
stays inline: a second use is the evidence that tells you what the right abstraction is.
Keep the smaller pieces when you build a bigger one from them, so a caller can always
drop one level down (**continuous granularity**: every higher-level call can be
replaced by a few lower-level ones).

Remove **waste** before you tune anything. Waste is work the result does not need: an
allocation, a copy, a pointer hop or an indirect call per item. It is the largest
multiplier on speed. Then tune one thing at a time (dependency chains, SIMD, cache,
threads), and time each change.

Done when: every meaning in the touched code that appears twice is pulled out, every
newly extracted piece has two or more real callers, and the behaviour and timing you
observed in step 2 still hold (run it again).

### 4. Loop

Check one thing: does the result leave the next step open? If the next step needs a
reshape, reshape now, while the code is small. Then return to step 1 with the new
next step. The architecture is whatever has built up after these loops.

## Platform layer and core

Code that runs on more than one OS splits in two, and the split is the one interface
designed on purpose, because three working platforms are its callers:

- The **core** is platform-independent: the decisions, the data, the rules. It never
  includes an OS header. It is a service the platform layer calls with its inputs (an
  event, a request, a config) and the memory to work in, and it answers with plain data
  (a verdict, a list of actions).
- The **platform layer**, one per OS, owns the process: the entry point, threads, OS
  APIs, IPC, UI. It turns OS events into the core's input structs and carries out the
  core's answer.
- The **narrow interface** between them: a few functions the core exports, and the few
  OS services the core needs, passed in as one struct of function pointers (or one
  small header each platform implements). Count them; a wide interface is a missing
  compression.
- Each OS keeps its **whole** platform layer. Share only **OS-free** meaning (parsing,
  formatting, decisions, names), and share it through the core: push it there when a
  second platform writes the same meaning; leave it in the platform layer while only one
  OS does. Code that calls the OS stays per OS even when two OSes look alike: sharing a
  standard (POSIX sockets, files) is not a second caller, since their APIs differ where it
  matters (epoll / kqueue, fanotify / Endpoint Security) and drift apart later.

## Style

- **Plain data and functions, grouped by operation.** Structs whose fields you can see,
  and free functions that take them. Keep items of one kind in one flat array of one
  struct. Give each operation one function for all kinds (a switch or a table lookup).
  A class hierarchy, virtual interface or manager earns its place only by two real
  implementations today (the platform interface is the usual one).
- **Explicit memory.** Know who owns every allocation and how long it lives; allocate
  up front or per request (an arena, a buffer reused per event), not scattered through
  the logic. No allocation hidden in a hot path.
- **Errors as values.** Return a result the caller must look at; check at the platform
  boundary, where the OS reports failure; assert what the code itself guarantees.
- **Claim only what you traced.** A cause needs evidence: a log line, a disassembly, a
  reproduction. A symptom (a zeroed file, a null pointer) can be an effect of the failure
  and not its cause.
- **Few dependencies.** Use the standard library and the OS; write the small thing
  yourself before taking a library for it. A new dependency needs a reason in the PR.
- **Debuggable by construction.** One log line per decision with its inputs, input
  that can be recorded and replayed into the core (a captured event list into a unit
  test), and a build that compiles the core alone.
- **One build per platform, few translation units.** Each OS builds its platform layer
  plus the shared core from one build file; adding a file to one OS's build only is a
  smell unless the file is that OS's platform code.

## Pressure test

If you are about to write a layer, interface, manager, plugin point or config option,
ask: *which two pieces of working code need this today?* Two named callers → compress
(step 3). Fewer → it is a prediction, so make the next step work first and let the code
show you whether the prediction was right.
