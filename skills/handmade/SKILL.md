---
name: handmade
description: Write new code handmade — usage code first, make the next step work directly, then compress what repeats, then test the stable shape. Use before writing a ticket's fix or feature, fresh or resumed from a handoff, unless you can already name its pieces and how they talk; when refactoring code across platforms; or when about to design a layer, interface or abstraction before the code that needs it exists.
---

# Handmade

You **discover** an architecture, you do not draw it first. Work as you drive at night: aim at
the **destination**, and travel only as far as the **headlights** show. Then **compress**: make
the code *semantically* smaller, with no meaning written twice.

- The repository's `CLAUDE.md`, `AGENTS.md` and conventions win over this skill.
- If you can name the pieces and how they talk, from experience, start from that structure. Then
  do only steps 3 and 5.
- A refactor runs the same loop. Its next step is one meaning that moves to its right place. Each
  loop ends in a small commit, and the commits are the plan.

## 1. Headlights

Write these lines in the conversation or in the plan:

- **Destination**: one sentence about the goal. It gives a direction, not a spec.
- **Next step**: the smallest work that does something **observable** (it prints, draws, returns
  or passes a test) and goes toward the destination.
- **Cost**, only if the step loops over data or moves it: the items, the work for each item, the
  bytes moved, and the limit of the hardware. Write the estimate before the code.

Done when: a run can check the next step, and you can name one step that can follow it.

## 2. Explore

Write the **usage code** first: the call as you want to read it, before the function exists. Then
write the step in the most direct way: inline, in the file that uses it, with concrete types and
literal values. Add only the structure that this step needs to run.

If the step has a cost, time it and compare → [COST.md](COST.md).

Done when: you **observed** the step work in a run, a test or an output. A step with a cost also
has its timing beside the estimate.

## 3. Compress

Read the new code together with the code around it. When a meaning occurs a **second** time, pull
it into one function or struct that both places call. Name it after what the two uses share.

- A shape that occurs one time stays inline. The second use shows the right abstraction.
- Keep the small pieces under a bigger one, so that a caller can always go one level down.
- If the code runs on more than one OS, the meaning goes into the core → [PLATFORM.md](PLATFORM.md).
- Write the result in the style of [STYLE.md](STYLE.md).

Done when: no meaning in the touched code occurs twice, each extracted piece has two or more real
callers, and a new run gives the behaviour and the timing of step 2.

## 4. Loop

If the next step needs a different shape, change the shape now, while the code is small. Then go
to step 1 with the new next step.

Done when: the destination is reached, and each loop ended with an observed step.

## 5. Test

The shape is stable now: write the tests that hold it → [TESTS.md](TESTS.md). A known bug is the
exception: its red test comes before the fix.

Done when: the criterion at the end of TESTS.md holds.

## Pressure test

Before you write a layer, an interface, a manager, a plugin point or a config option, ask: *which
two pieces of working code need this today?* With two named callers, compress (step 3). With
fewer, it is a prediction: make the next step work first.

---

[SOURCES.md](SOURCES.md) has the origin of each rule, with links. Read it only when the user asks
where a rule comes from. Do not name the sources or this skill in the files, commits or PRs of a
work repository: give the reason of the rule.
