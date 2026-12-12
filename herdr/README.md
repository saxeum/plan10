# herdr — the orchestration thread, and where it went

This directory is the end of a funnel that started in `../ai/` and `../jacme`
and ran through `../rex/`. Read in order, it is one investigation:

1. **`../ai/`** — an agent drives **acme** over 9P (socket `$NAMESPACE/acme`):
   enumerate `index`, write `new/body`, watch the edge-triggered `log`. Verified
   findings and negative results both recorded as first-class entries.
2. **`../jacme/`** — the same acme 9P files from the keyboard, for composition.
   Works (48/48 tests), but hits two walls acme cannot cross: **no injection into
   a live process**, and **layout is not scriptable over 9P**.
3. **`../rex/`** — a terminal multiplexer with a real socket API, driven from
   Arch with stdlib Python. Proves the idea (scriptable layout, live-process
   injection) and proves the cost: rex exposes the terminal's internals, so
   **every client must render a VT stream itself**. That is the tarpit —
   `rex-bridge` is the PoC that pays it.
4. **here** — the pivot. `herdr` exposes the terminal as an **addressable
   object** (panes, splits, focus, output, agents) instead of a byte stream; the
   TUI renders and a CLI controls.

- `herdr-plan.pdf` (also `../pdf/herdr-plan.pdf`) — the plan: why herdr over rex,
  the workspace/tab/pane/agent model, and what the CLI surface gives (each call
  verified live against protocol 22).
- `out/herdr-architecture.svg` / `.pdf` — the topology.

The plan's conclusion is the reason `phlaude-code` exists: the agent belongs
*inside* a herdr pane, orchestrating sibling panes and agents, not outside
driving a multiplexer. `phlaude-code` implements exactly that — its `herdr`
tool and its self-reporting as an agent are the build of this plan.
