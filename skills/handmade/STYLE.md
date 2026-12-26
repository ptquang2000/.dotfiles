# Style

- **Plain data and functions.** Structs with visible fields, and free functions that take them.
  Keep the items of one kind in one flat array.
- **Group by operation.** Each operation is one function for all kinds, with a switch or a table.
  A class hierarchy, a virtual interface or a manager needs two real implementations today.
- **Explicit memory.** Each allocation has a known owner and lifetime. Allocate up front or for
  each request (an arena, a buffer that you use again). A hot path allocates nothing.
- **Errors as values.** Return a result that the caller must read. Check at the platform
  boundary, where the OS reports a failure. Assert what the code itself guarantees.
- **Claim only what you traced.** A cause needs evidence: a log line, a disassembly, a
  reproduction. A symptom can be an effect of the failure and not its cause.
- **Few dependencies.** Use the standard library and the OS, and write the small thing yourself.
  A new dependency has its reason in the PR.
- **Easy to debug.** One log line for each decision, with its inputs. An input that you can record
  and replay into the core. A build that compiles the core alone.
