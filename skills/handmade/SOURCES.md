# Sources of the rules

Casey Muratori: Handmade Hero (2014, now retired), caseymuratori.com, and the course
Performance-Aware Programming on computerenhance.com. Also the Handmade Network. Read 2026-11-17
and 2026-12-03.

- *(title)*: only the title of a section in the episode guide backs the claim.
- *(preview)*: only the free part of a paid post was read.
- *(unconfirmed)*: no page confirmed it.
- The numbers are Casey's, on his machine. They show the size of an effect, not your result.

## Compression (SKILL.md)

- **Compress on the second use** — [Semantic Compression](https://caseymuratori.com/blog_0015):
  "Like a good compressor, I don't reuse anything until I have at least two instances of it
  occurring." The code gets "semantically smaller, as in less duplicated or similar code, not
  physically smaller".
- **Usable before reusable** — same post: "Make your code usable before you try to make it
  reusable". He spends "exactly zero time thinking about 'objects' or what goes where". The
  structure comes from "starting with the details and repeatedly compressing".
- **Keep the small pieces** — [Complexity and Granularity](https://caseymuratori.com/blog_0016):
  "never supply a higher-level function that can't be trivially replaced by a few lower-level
  functions". Judge by "the total cost and only the total cost".
- **Usage code first** — [The Worst API Ever Made](https://caseymuratori.com/blog_0025): "always,
  always, ALWAYS start by writing some code as if you were a user".

## Platform layer and core (PLATFORM.md)

- **The core is a service** — [Day 011](https://guide.handmadehero.org/code/day011/): "Game as a
  service to the OS (architecture style 2)", and not "Virtualising the OS to the game" *(title)*.
  The platform layer calls the game each frame with input, memory and an output buffer. That the
  core then holds no OS detail is the usual reading of it *(unconfirmed)*.
- **Plain data crosses the boundary** — [Day 012](https://guide.handmadehero.org/code/day012/),
  [Day 013](https://guide.handmadehero.org/code/day013/): "Moving sound generation across the
  boundary" *(title)*. The few OS services go through the platform layer —
  [Day 015](https://guide.handmadehero.org/code/day015/).
- **One translation unit** — Day 011: "Unity builds, building your project as one translation
  unit" *(title)*.

## Cost (COST.md)

- **Awareness, not the maximum** — [Welcome](https://www.computerenhance.com/p/welcome-to-the-performance-aware)
  *(preview)*: software "just needs to not be horribly inefficient".
  [Python Revisited](https://www.computerenhance.com/p/python-revisited) *(preview)*: one loop went
  from 0.006 to 52 adds for each cycle.
- **Waste first** — [Waste](https://www.computerenhance.com/p/waste) *(preview)*: "the biggest
  multiplier". The others are instructions per clock, SIMD, caching and multithreading
  ([contents](https://www.computerenhance.com/p/table-of-contents)).
- **Estimate before you measure** — [Measuring Data Throughput](https://www.computerenhance.com/p/measuring-data-throughput),
  [Estimating Cycles](https://www.computerenhance.com/p/estimating-cycles) *(preview)*: "how fast
  should our code be running?" gives the upper limit.
- **Repetition test** — [Repetition Testing](https://www.computerenhance.com/p/repetition-testing)
  *(preview)*: it finds the "(probably unachievable) best performance". A profile of the real run
  shows where the time goes.
- **Performance matters** — [Performance Excuses Debunked](https://www.computerenhance.com/p/performance-excuses-debunked):
  it is "more about learning to read things like assembly language", not about writing it.

## Tests (TESTS.md)

Read 2026-12-22. The quotes of videos come from automatic captions.

- **Tests after the shape** — Casey Muratori, [The Standup #6, clip](https://www.youtube.com/watch?v=NyiMOmCqu00)
  (0:43 to 3:31): "I think testing is very good", but thinking in tests first gives a bad design.
  He tests the parts "whose bugs will be either very hard to find or really catastrophic".
- **A test for a hard bug** — [the full episode](https://www.youtube.com/watch?v=kJWsFWY25GA)
  (30:41): after a bug that takes a day, he adds the test that would have caught it. That the test
  comes before the fix is our rule, not his.
- **Drive the real code** — [Walk Monster](https://caseymuratori.com/blog_0005): "the most
  important thing to do is actually test the system".
- **Tests have a cost** — Jonathan Blow, [on unit testing and TDD](https://www.youtube.com/watch?v=21JlBOxgGwY)
  (2:03 to 4:34): bugs occur "where things come together", and tests are code that makes change
  harder.
- **Pure core, real input** — Mitchell Hashimoto, [Can we test it? Yes, we can!](https://www.youtube.com/watch?v=MqC3tudPH6w)
  (13:47 to 18:54): isolate side effects; made-up input is "garbage in, garbage out".
- **Fail each call** — Mitchell Hashimoto, [Tripwire](https://mitchellh.com/writing/tripwire).

## Style (STYLE.md)

- **Group by operation** — ["Clean" Code, Horrible Performance](https://www.computerenhance.com/p/clean-code-horrible-performance):
  35 cycles for each shape with a class hierarchy, 24 with a `switch`, 3.0 to 3.5 with a table.
  "When your code is organized by operation, rather than by type, it's straightforward to observe
  and pull out common patterns."
- **Explicit memory** — [Day 014](https://guide.handmadehero.org/code/day014/): "dynamic allocation
  spreads management across code, makes it opaque" *(title)*. The platform allocates one time at
  the start and gives the game a block.
- **Claim only what you traced** — [A Brief Note on the CrowdStrike Outage](https://www.computerenhance.com/p/a-brief-note-on-the-crowdstrike-outage):
  a zeroed file was "likely caused by, not the cause of, the crash".
- **Record and replay** — [Day 023](https://guide.handmadehero.org/code/day023/): the input and a
  snapshot of the memory play again in a loop while the code changes *(title)*.
- **Few dependencies** — [Handmade values](https://handmade.network/values): "We like to write the
  code ourselves." [Manifesto](https://handmade.network/manifesto): "We're building Rube Goldberg
  machines, and everyone else is paying the cost".
