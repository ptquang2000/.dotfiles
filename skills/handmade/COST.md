# Cost: estimate, time, remove waste

For a step that loops over data or moves it.

## Time the step

- Time the real code, in the real program, with real data: put a cycle counter around the block.
- For the best case of one piece, run it many times and keep the minimum (a **repetition test**).
  Report it as the best case, not as the typical one.
- If the timing is far from the estimate, that gap is the next step.
- Stop when the timing fits the estimate or the need of the user. The maximum is not the goal.

## Make it faster

1. Remove **waste** first: work that the result does not need, such as an allocation, a copy, a
   pointer hop or an indirect call for each item. It gives the largest gain.
2. Then change one thing at a time (dependency chains, SIMD, cache, threads). Time each change.

Done when: each change has a timing before and after, and the last one fits the need.
