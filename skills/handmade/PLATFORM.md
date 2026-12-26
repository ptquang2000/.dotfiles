# Platform layer and core

Code that runs on more than one OS has two parts. Design this one interface on purpose: each
platform is a real caller of it.

- **Core**: the decisions, the data and the rules. It includes no OS header. The platform layer
  calls it with an input (an event, a request, a config) and the memory to work in. It answers
  with plain data (a verdict, a list of actions).
- **Platform layer**, one for each OS: it owns the process, the entry point, the threads, the OS
  APIs, IPC and UI. It changes an OS event into the core's input, and does what the core answers.
- **Interface**: a few functions that the core exports, and the few OS services that the core
  needs (one struct of function pointers, or one small header). Count them. A wide interface shows
  a compression that you missed.

**What goes into the core**: only meaning with no OS in it (parsing, formatting, decisions,
names), and only when a second platform writes the same meaning.

**What stays per OS**: each call to the OS, also when two OSes look the same. Two APIs with one
standard differ where it matters (epoll and kqueue, fanotify and Endpoint Security), and the
difference grows.

**Build**: each OS builds its platform layer and the shared core from one build file. A file in the
build of one OS only must be platform code of that OS.

**A refactor across platforms**: move one meaning from the platform layers into the core for each
commit. Build and test on each platform that the commit touches. If it changes what runs against
the OS, run it on that OS.
