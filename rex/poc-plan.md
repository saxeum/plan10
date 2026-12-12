# PoC plan — Ghostty as a live front-end for a rex block

Plan, 2026-12-12. Companion to `rex.md` and `rexctl.py` in this directory.
Goal: prove a stock Ghostty window can be an interactive front-end for a block
running in the rex server, with no custom GUI and no libghostty build.

## Goal and success criteria

Success is: in one Ghostty window you can

1. see a remote block's colored screen,
2. resize it (Ghostty pane size drives the block size),
3. type into it, with the remote program reacting,

all while rex stays the orchestratable backend. Demonstrating (3) end to end is
the point: it is the "inject into a live process" wall that acme's 9P could not
cross, now visible and drivable through Ghostty.

## Architecture (Tier 1 — the VT bridge)

rex already renders each block as a Ghostty virtual terminal and can *export*
that screen as escape sequences (`com.superlogical.terminal.format` with
`format: vt`). So the PoC does not render snapshots itself; it relays VT both
ways through a small helper that Ghostty runs as its child process.

```
Ghostty window  ──keys──▶  rex-bridge helper (raw pty)
      ▲                          │  write / block.event
      │  stdout (VT frames)      ▼
      └────────────────────  rex server ──▶ block (program)

                          rex.format(format:"vt")  ◀── polled (~15 Hz)
                          rex.resize(cols,rows)    ◀── on start and SIGWINCH
```

- **Render (server to screen).** Poll `format {format:"vt", extra_cursor:true}`
  on an attached control connection, and repaint with `ESC[2J ESC[H` followed by
  the frame. A full repaint needs no state to reconcile.
- **Input (keys to server).** Put the helper's own pty in raw mode, read
  keystrokes from stdin, and forward the bytes with `write` (which accepts escape
  sequences, so an arrow key arrives as `ESC[A` and passes straight through).
- **Geometry.** Read the pty's size (from `TIOCGWINSZ`) at start and on
  `SIGWINCH`, and call `terminal.resize {columns, rows}` so the block matches the
  Ghostty pane.

**Why not the "real" path.** rex's data stream is Ghostty's own snapshot format
(`GHOSTSNP`), which needs a libghostty to consume, and there is no libghostty on
this box. Tier 1 needs nothing that is not already installed. It is a
batched-repaint mirror rather than byte-perfect streaming, which is fine for a
proof of concept.

## Milestones

**M0 — transport.** Reuse `rexctl.py`. Done when one process can attach, find a
block, `format=vt`, and `write`.

**M1 — one-way mirror.** `rex-bridge <session> <block>`: resume or find the
target block, size it from the pty, poll and repaint. Launch with
`ghostty -e ./rex-bridge <session> <block>`. Demo: a colored program running in
rex shows live in a stock Ghostty window.

**M2 — input.** Raw-mode stdin forwarded to `write`; `SIGWINCH` to `resize`.
Demo: type a command in Ghostty, see it run in the rex block; `C-l`, arrows,
and `C-c` work.

**M3 — second pane / orchestration.** Run two bridges into one rex session (two
Ghostty tabs, or a `new_split`-aware bridge) and drive layout with
`new_split`/`focus_block`. Demo: Ghostty shows two live rex blocks while rex's
layout stays scriptable underneath.

**M4 (stretch) — real snapshot client.** Consume `/api/data` plus `GHOSTSNP`;
either build a tiny libghostty renderer, or keep the VT relay but drive it from
the stream (translating Rex's APC control messages) instead of polling.

## Feasibility evidence already in hand

- A `/api/data` connection produced a `WELCOME` (with a channel nonce) and a
  stream beginning with `GHOSTSNP 01`.
- `format {format:"vt"}` returned replayable sequences, for example
  `ESC[38;5;1mRED ESC[0m` and `ESC[1m ESC[38;5;2m`, ending with a cursor-position
  sequence; `extra_cursor` adds the cursor.
- Input via `write` returned `bytes_written`, and an escape-sequence arrow was
  delivered to the program.
- Layout (`new_split` plus `float_block`) is fully scriptable; server revision
  24; one Unix socket.
- Ghostty 1.4.0 spawns a child with `-e` and forwards keys (standard pty).

## Risks and mitigations

| Risk | Mitigation |
|---|---|
| Full-repaint flicker | Repaint only when the `format=vt` text changes; accept coarse first |
| Key translation edge cases (IME, bracketed paste, C- combos) | Forward bytes verbatim first; grow a small keymap; fall back to `client.key` |
| `format=vt` is a redraw, not a byte-exact screen | That is what repaint wants; if insufficient, use the Tier M4 data stream |
| No libghostty, so no native client | Out of scope by design; documented as Tier M4 |
| Polling cost | About 15 Hz on a daemon socket is trivial; back off when idle |

## Non-goals

No new GUI, no libghostty build, no cross-machine (Tailscale) layer, no
ownership or theme work, no Windows.

## Why this is worth doing

It turns the two acme walls into a demo in a tool already at hand: live-process
injection and scriptable layout, now visible and drivable from a stock Ghostty
window, with rex still the orchestratable backend. It also exercises the exact
socket API that a future `jrex` front-end and a real Ghostty client would use.
