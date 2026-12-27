# Tests: after the shape, at the boundary

A test has a cost: more code, and code that holds the shape in place. Choose each one by the bug
that it catches.

## When

- **New code**: write the tests when the interface is stable, after the last loop and before the
  PR opens. During the loops, the observed run is the check.
- **A known bug**: write the regression test first, and see it go **red** for the reason of the
  bug. Then fix it. The shape exists already, so the test can hold it.
- **A pure function with a known answer** (a parser, a formatter, math): its test can be the
  observed run of step 2.

## Which

Write a test for each of these that the change has:

1. A bug here is **catastrophic** (security, data loss, a crash) or very hard to find.
2. A **failure path**: each OS or network call that can fail, one at a time.
3. An **order of events** that a user or a thread can change (cancel, retry, restart, late answer).

The bug that the test catches is the reason for it. A coverage number is not a reason, but a
repository's coverage gate still holds.

## How

- **Outer boundary**: call the real code through the interface that its real callers use, so that
  a refactor behind it changes no test.
- **Real input**: a recorded answer, a real file, a local connection. Made-up input tests a
  made-up world.
- **Pure core**: if a decision is hard to test, read all state first, decide in a pure function,
  then write. Do this when it also makes the code simpler to read.
- **Generated input**: for a parser or a large state space, use a fuzzer or a random sequence with
  a printed seed, and rules that must always hold.

Done when: each item of § Which that the change has is covered by a test or named with the reason
for no test, and each new test goes red when you remove the code that it guards.
