# Where the handmade rules come from

Casey Muratori's Handmade Hero (a game written from scratch on stream, 2014–) and his
posts on caseymuratori.com, plus the Handmade Network's manifesto. Read 2026-11-17. The
episode guide pages carry section titles with timestamps, not transcripts: a claim
backed only by a title is marked *(title)*; a claim no page confirmed is marked
*(unconfirmed)*. Name these sources here, in this skill folder; never in a work repository.

The cost rules (estimate, measure, remove waste, group by operation) come from Casey's
Performance-Aware Programming course and posts on computerenhance.com, read 2026-12-03.
The course is paid. A post marked *(preview)* was read only as far as its free part; a
claim is never taken from the paid rest. The numbers below are Casey's, measured on his
machine with his example code. They show the size of an effect, not what your machine
gives.

## Compression-oriented programming

[Semantic Compression](https://caseymuratori.com/blog_0015) (2014-05-28):

- Program "as if you were a dictionary compressor": code that is "semantically smaller,
  as in less duplicated or similar code, not physically smaller".
- Type out the specific case and get it working first. "Like a good compressor, I don't
  reuse anything until I have at least two instances of it occurring."
- "Make your code usable before you try to make it reusable"; never make code
  "prematurely reusable".
- No up-front objects: he spends "exactly zero time thinking about 'objects' or what
  goes where". "Code is procedurally oriented, and the 'objects' are simply constructs
  that arise that allow procedures to be reused." Architecture comes from "starting with
  the details and repeatedly compressing". His worked example: a `Panel_Layout` struct
  pulled out of working UI code once the repetition showed.

[Complexity and Granularity](https://caseymuratori.com/blog_0016) (2014-06-04):

- Granularity is how much one call does. Offer the levels **continuously**: "never
  supply a higher-level function that can't be trivially replaced by a few lower-level
  functions". Compression gives this for free if "you just don't delete the smaller
  pieces as you build bigger ones". Changing an existing call instead of adding a new
  level makes "a discontinuity".
- Judge by "the total cost and only the total cost"; "it's OK to accept a solution
  that's a little ugly if the alternatives are uglier".

[The Worst API Ever Made](https://caseymuratori.com/blog_0025) (2014-08-06): "always,
always, ALWAYS start by writing some code as if you were a user"; writing the usage code
first is "the first and second rule of API design".

## Platform layer and core

From the [episode guide](https://guide.handmadehero.org/):

- [Day 011](https://guide.handmadehero.org/code/day011/) "The Basics of Platform API
  Design" weighs two shapes *(titles)*: "Virtualising the OS to the game (architecture
  style 1)", its drawbacks ("Reasons why perhaps not to use style 1"), and the one built:
  "Game as a service to the OS (architecture style 2)". The platform file is the entry
  point ("Separate platform files (e.g. linux_handmade.cpp) as the entry point"), and the
  game logic moves behind `GameUpdateAndRender()`, which the platform layer calls each
  frame with input, memory and an output buffer. Same episode: "Unity builds, building
  your project as one translation unit". The episode's spoken reasons for style 2 are
  *(unconfirmed)*; the usual reading is that the core then owns no OS details and every
  platform layer stays a thin, testable shell.
- [Day 012](https://guide.handmadehero.org/code/day012/) /
  [Day 013](https://guide.handmadehero.org/code/day013/): sound and input cross the same
  boundary as plain data ("Moving sound generation across the boundary"); "Writing our
  usage code first" and "On iterating towards an API and avoiding premature design"
  *(titles)*.
- [Day 015](https://guide.handmadehero.org/code/day015/): the few OS services the game
  needs (debug file I/O) go through the platform layer; "Locking our janky code out of
  the release build" *(title)*.
- [Day 026](https://guide.handmadehero.org/code/day026/) "The Art of Defining Boundaries",
  "Input->Update->Render" *(titles)*.

## Explicit memory

[Day 014](https://guide.handmadehero.org/code/day014/) "Platform-independent Game
Memory" *(titles)*: "dynamic allocation spreads management across code, makes it
opaque"; "allocation is another trip through the platform layer"; so the platform
allocates once at startup and hands the game a `game_memory` block (permanent and
transient storage), and the game places data in it ("Put it where you want it").
[Day 012](https://guide.handmadehero.org/code/day012/) key idea: "allocate plenty of
space for a sound buffer at startup, and reuse it each frame". Day 014 also brings in
assertions ("Intro to assertions").

## Debugging aids

- Live code reloading: [Day 021](https://guide.handmadehero.org/code/day021/) splits game
  and platform into separate translation units, exports the game from a DLL, reloads it
  on the fly and moves `local_persist` state into `game_state` so a reload keeps it;
  [Day 022](https://guide.handmadehero.org/code/day022/) reloads when the DLL's write
  time changes *(titles)*.
- Looped input recording: [Day 023](https://guide.handmadehero.org/code/day023/) records
  the input and a snapshot of game memory and plays them back in a loop while code is
  edited ("Successful looped editing demonstration") *(titles)*. The general lesson:
  when the core takes all its input as data, a captured input stream replays a bug.

## Cost: estimate, measure, remove waste

Casey calls this "performance-aware programming", a term he "made up" to separate it
from old-school optimization.

- **Awareness, not maximum effort.** [Welcome post](https://www.computerenhance.com/p/welcome-to-the-performance-aware)
  *(preview)*: "Modern software is more like 1000 times slower than it should be." It
  "doesn't have to get all the performance out of the hardware it's running on. It just
  needs to not be horribly inefficient." "There is always a business case for
  performance-aware programming." [Python Revisited](https://www.computerenhance.com/p/python-revisited)
  *(preview)*: his example loop went from 0.006 to 52 adds per cycle, "over 8,000 times
  faster", and "you can choose to go for 1,000x, or 100x, and still be getting massive
  speedups". → SKILL.md step 2: stop when the timing fits the need.
- **Two levers only, waste first.** [Waste](https://www.computerenhance.com/p/waste)
  *(preview)*: "you can reduce the total number of instructions you're asking the CPU to
  do, or you can alter those instructions to move more efficiently through the CPU", and
  waste is "the biggest multiplier". [Instructions Per Clock](https://www.computerenhance.com/p/instructions-per-clock)
  *(preview)*: "Waste typically makes up the largest multiple for slow software." The
  five multipliers of the prologue are waste, instructions per clock, SIMD, caching and
  multithreading ([table of contents](https://www.computerenhance.com/p/table-of-contents)).
  → SKILL.md step 3: remove waste, then tune one multiplier at a time.
- **Know what to expect before you measure.** [Measuring Data Throughput](https://www.computerenhance.com/p/measuring-data-throughput)
  *(preview)* asks "how fast should our code be running?", because the answer sets an
  upper limit. [Estimating Cycles](https://www.computerenhance.com/p/estimating-cycles)
  *(preview)*: "What we really need most often is to be able to read assembly language and
  determine what the expected performance should be for a sequence of instructions."
  [Performance Excuses Debunked](https://www.computerenhance.com/p/performance-excuses-debunked):
  performance today is not about hand-writing assembly. "It's more about learning to read
  things like assembly language, so you can understand how much actual work you are
  generating for the hardware". → SKILL.md
  step 1: write the estimate first.
- **Measure in the real run, then find the best case.** [Instrumentation-Based Profiling](https://www.computerenhance.com/p/instrumentation-based-profiling)
  *(preview)*: adding code to a program to gather metrics is instrumentation-based
  profiling. [Repetition Testing](https://www.computerenhance.com/p/repetition-testing)
  *(preview)*: a block profiler shows "how our time is being spent in a real run of our
  application", but it hides the best case, because of state we cannot see (caches, the
  OS file cache). A repetition test runs "a small piece of code repeatedly, and take[s]
  the minimum amount of elapsed time". It gives the "(probably unachievable) best
  performance", not the typical one. → SKILL.md step 2.
- **Learn the detail when you need it.** Same post: "You don't have to know all these
  things cold." What counts is knowing "that the details exist, how to search for them,
  and how to quickly understand the material we find". So the skill asks for an estimate
  and a timing, not for memorized hardware facts.
- **Group by operation, not by type.** ["Clean" Code, Horrible Performance](https://www.computerenhance.com/p/clean-code-horrible-performance)
  (free): of the "clean code" rules that change code structure, he tests five (prefer
  polymorphism to `if`/`switch`, no knowledge of object internals, small functions,
  functions do one thing, DRY) on the shape-area example from the clean-code books. His
  numbers: 35 cycles per shape with a class hierarchy; 24 with a `switch` (1.5x); 3.0 to
  3.5 with one table lookup (over 10x); about 15x once a second property (corner count)
  was added; 20 to 25x with a lightly optimized AVX version. "When your code is organized
  by operation, rather than by type, it's straightforward to observe and pull out common
  patterns." A flat array needs no pointers, and the compiler can see the whole loop. His
  verdict: "one you might want to think about and four you definitely shouldn't"; DRY
  "just means don't write the exact same code twice", which is fine. "Our job is to write
  programs that run well on the hardware that we are given." → SKILL.md Style. This fits
  the semantic-compression rule above: a table or a switch makes the repeated pattern
  visible, so the second use shows what to pull out.
- **Do not wave performance away.** Performance Excuses Debunked (free) names five
  excuses: no need, too small, not worth it, niche, hotspot. He argues from Facebook's
  public record of rewrites done for speed (a 2010 "2x faster" effort, native mobile apps
  in 2012, a 75% smaller Messenger in 2020). His own fair reading: a first version can
  be throw-away, but then a performant second version follows, so the skill is still
  needed. Hand-written assembly is the one place where the excuses hold.
- **Claim only what you traced.** [A Brief Note on the CrowdStrike Outage](https://www.computerenhance.com/p/a-brief-note-on-the-crowdstrike-outage)
  (free): he gives two minimum conditions for an explanation of a crash: knowing the
  subsystem, and having the binaries, data and crash dumps, so that you can "reproduce
  the crash and inspect the disassembly". His examples: a zeroed file was "likely caused by, not the
  cause of, the crash"; a disassembly showed a null check just before the access, so
  "uninitialized" memory was as likely as a null pointer. → SKILL.md Style.

## Style and values

- Plain structs and free functions, no STL / RTTI / exceptions, `internal` /
  `local_persist` / `global_variable` macros, `uint32` / `real32` types: the well-known
  style of the series' code, *(unconfirmed)* from the pages read.
- [Handmade Manifesto](https://handmade.network/manifesto): "We're building Rube Goldberg
  machines, and everyone else is paying the cost"; software can be much better, and you
  do not have to depend on libraries to build it.
- [Handmade values](https://handmade.network/values): "We like to write the code
  ourselves." "We question 'best practices'." "We value the user above the programmer."
  "We like to be self-sufficient."
- [handmadehero.org](https://mollyrocket.com/handmade): the series is retired; the guide
  is the archive.
