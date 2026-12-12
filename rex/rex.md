# rex from Arch — driving a headless terminal multiplexer

Session note, 2026-12-12. Companion to `SESSION-NOTES.md` and `rexctl.py` in
this directory. Every claim below was checked against the live server.
Continues the plan10 thread that left `ai/` (acme over 9P) and `jacme`; see
`../ai-status.md` for that context.

## 1. Why rex, after acme hit two walls

`jacme` drives acme over 9P and passes 48/48 tests against the live acme, but
acme cannot cross two lines:

1. **No injection into a live process.** acme's `win(1)` shell is a terminal,
   and 9P exposes its text, not its pty. You can edit what is on screen; you
   cannot feed a running program's stdin.
2. **Layout is not scriptable over 9P.** Columns and placement have no file
   route; the old workaround was `xdotool` on pixels.

acme's 9P is excellent for text windows and weak for orchestration. rex brings
a real socket API, so the orchestration and live-process problems get first-class
answers. This note records what was verified on the Linux side, with no Mac
client.

## 2. What rex is

A **headless terminal multiplexer**: a daemon that owns sessions, windows, and
blocks (a block is one terminal running one program) and keeps them running
whether or not anything is watching. Organization:

```
session   a group of related work; survives with no client attached
window    a tab within a session; holds a layout of blocks
block     one terminal program; shown as a pane by a GUI client
client    a program connected to the server (GUI, `rex` CLI, or a script)
```

A window's **layout** divides space with **splits**; a window may also hold
**floating layers**. A block running but unplaced is **detached**. Every block is
made by a **creator** (`com.superlogical.terminal`) and a **flavor**
(`com.superlogical.terminal.shell`).

The `rex` binary is **Go and embeds `libghostty`**
(`go.mitchellh.com/libghostty`, version `…20261123…`). So rex *is* a Ghostty VT
emulator per block, and its data stream speaks Ghostty's snapshot format. The
installed Ghostty 1.4.0 is a separate program and exposes no runtime IPC.

## 3. The socket and the two connections

Everything runs over one Unix socket, `/run/user/1000/rex/server.sock` (also
`$REX_SERVER` inside rex terminals). The server self-documents:

| Endpoint | What |
|---|---|
| `GET /api/control` | WebSocket `rex.control.v1`: every method call and every event |
| `GET /api/data` | WebSocket data connections, each streaming one block's output |
| `GET /api/help` | every method as JSON, with exact input/output schemas |
| `GET /llms.txt` | the whole API as Markdown (write-your-own-client doc) |
| `GET /llms.html` | the same, as HTML |

Wire format, one JSON object per WS text frame:

```
client -> server:  {"type":"hello", ...}   then  {"type":"request",...}
server -> client:  {"type":"welcome",...}
                   {"type":"response","id":...,"payload":...|"error":...}
                   {"type":"event","seq":N,"payload":...}   (unsolicited)
```

The server offers `permessage-deflate` and works fine without it.

## 4. What was verified this session

- server up, **revision 24**, one live session `arid-alcove`.
- the stdlib client (`rexclient.py`) passes its smoke test.
- the **event stream works**; the earlier "zero events" was a *client* bug (see
  section 5), not a server or timing problem.
- **live-process injection**: create a session whose program is a `while read`
  loop, `block.method write` a line, then `format` shows the program's reply.
  The exact thing acme could not do:

      write "hello-from-rexctl\n"
      format -> "hello-from-rexctl\nGOT:hello-from-rexctl"

- **layout is scriptable**: a three-way split plus a `float_block` floating
  layer, built entirely by API calls and confirmed in `session.view`.
- **a data connection opens**: `data.connect` ticket, `/api/data` HELLO, a
  `WELCOME` with a channel nonce, then the stream begins with a `GHOSTSNP`
  (Ghostty snapshot) header.

## 5. The event-stream gotcha (the one that cost the earlier attempt)

The server **interleaves events with responses**, and events may arrive *before*
the response to the request that caused them. A client that sends a request and
then reads "the next frame" as its response silently discards every event that
raced ahead of it. That was the whole of the old "zero events" mystery.

Each response carries a `seq`: the `seq` of the last event the server had queued
for the connection when it started the request, or 0. Each event's `seq` counts
up from 1 with no gaps. So a correct client demultiplexes by message `type`
(`rexctl.py` does this with a reader thread), and combines a result with events
by skipping events whose `seq` is at most the response's `seq`.

Other gotchas, all confirmed by doing:

1. **Client WS frames must set the mask bit (0x80) in byte 2.** Missing it makes
   the server silently drop every message and close the socket. Server frames
   are unmasked.
2. `com.superlogical.terminal.shell` `options.command` is a **string array**
   (`["sh","-c","..."]`), not a string. A bare string fails 400.
3. A connection must `session.attach` (or `session.bootstrap`) before
   `session.*` calls on that session, or you get `conflict: stream is not
   attached`. `session.attach_all` alone is not enough to open a data
   connection or to `session.own_block`.
4. Split directions are `horizontal`/`vertical` and sides `before`/`after`;
   `right`/`left` are rejected.

## 6. What the API makes possible

**Orchestration** (acme's wall #2): `session.create` with an `initial_windows`
layout, then `new_split`, `new_window`, `new_block`, `move_block`,
`swap_blocks`, `resize_pane`, `zoom_block`, `float_block` / `new_layer` with
fractional `[x,y,w,h]` bounds, `set_layer_state`, `transfer_window`. `session.view`
returns the layout as a tree (`layer.layout` holds `rect` plus `block_id`/`split`;
`layers[].kind` is `tiled` or `floating`).

**Live control** (acme's wall #1): `block.method write` types into a running
program; `block.event` sends key/paste/mouse/wheel/focus; `client.key` gives Lua
key bindings the first shot; `resize` and `set_theme` change geometry and colors.

**Reading terminals as data**: `terminal.format` (text, HTML, or VT);
`pwd`, `process`, `ports`, `title`, `modes`, `program_status` (OSC 7501),
clipboard read, and file up/download via the `rex.data.bytes.v1` stream. The
`rex capture` CLI wraps `format`.

**Ownership**: `session.own_block` (`mode: take`) makes a client the owner of a
block's size and colors, which is how a GUI client controls geometry. It needs a
real `session.attach`.

**Client-side extensibility**: `client.set_script` loads **Lua** into rex;
`client.inspect` and `client.perform` provide cross-client remote actions;
`client.action` and `client.keymap` bind keys.

**Ops**: `rex events --json`, `rex wait`, `rex forward` (port forwarding),
built-in Tailscale, and multi-host `hosts.*`.

## 7. Driving it via Ghostty: two readings

**(a) Ghostty as the renderer.** rex's data stream is Ghostty's snapshot format
(`GHOSTSNP`), so the intended client is a Ghostty-based GUI — Rex.app, which is
macOS-only. On Arch, Ghostty exposes no runtime IPC (`+new-window`, `+new-tab`,
`+toggle-quick-terminal` place surfaces but cannot inject into a live pty), and
there is no `libghostty` on disk: the only artifact is a stale
`/usr/share/pkgconfig/libghostty-vt.pc` pointing at a nonexistent build
directory, because the library is statically bundled inside the `rex` binary. A
real Ghostty front-end would mean writing a small client that opens
`rex.data.terminal.v1` streams and feeds the snapshots to an embedded libghostty.

**(b) Ghostty as the host.** You sit in a Ghostty window and run `rexctl.py`, the
`rex` CLI, or `rex events --json`, treating rex as an orchestratable backend.
This needs no new client and works today.

## 8. Artifacts and next moves

In this directory:

```
rexctl.py     reusable client: reader-thread demux of events vs responses,
              call/call_payload, event helpers, session/block/write/format
              helpers. `python3 rexctl.py` smoke-tests it.
rexclient.py  older stdlib client; superseded by rexctl.py.
api-help.json GET /api/help snapshot (revision 24)
llms.txt      GET /llms.txt snapshot (revision 24)
SESSION-NOTES.md   running handoff
```

Open threads:

1. **A data-stream reader** in `rexctl.py`: open `/api/data`, parse
   `WELCOME`/`REJECT`, the `GHOSTSNP` snapshot, and Rex's APC control messages
   (`ESC _ rex1;<nonce>;<json> ESC \`). This is the missing piece for any real
   Ghostty-style client.
2. **`jrex`**, a front-end porting jacme's verbs onto rexctl
   (`split`/`capture`/`run`/`send`/`focus`, plus an events tail).
3. A plan10 `ai/` catalog entry for the rex interface (verified-only schema).
4. An ownership-aware client if geometry control is ever wanted
   (`attach` + `own_block` + `resize`).

The recommendation is to start with the data-stream reader: it is the one
capability not yet coded, and everything else builds on it.
