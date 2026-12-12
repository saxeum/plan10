# rex from Arch — session notes (2026-12-12)

Handoff for restarting after closing acme / opening ghostty.

## Where we are

We set out from plan10's `ai/` (agent drives acme over 9P) and `jacme` (a shell
front-end that arrives at the same acme 9P files). `jacme` works — 48/48 tests
pass against the live acme — but hit two walls acme cannot cross:

1. No injection into a *live* process (`win(1)` shell has no file route).
2. Layout (columns/placement) is not scriptable over 9P; the old workaround was
   `xdotool` on pixels.

Conclusion: acme's 9P is great for text windows, weak for orchestration.

rex (and herdr) are terminal multiplexers with real socket APIs. herdr's server
is not running and wants `HERDR_ENV=1`. **rex's server is running now** and its
API is fully self-documented. That is the thread we picked up.

## What we proved (verified this session, no Mac client)

The Linux *client* is unpublished (mac only), but the **server speaks plain HTTP
+ WebSocket over its Unix socket**, and we drove it from Arch with stdlib Python.

Endpoints (from the server itself):

| Endpoint | What |
|---|---|
| `GET /api/help` | full JSON: every method + input/output JSON Schema + examples |
| `GET /llms.txt` | whole API as Markdown (the "write your own client" doc) |
| `GET /api/control` | WebSocket `rex.control.v1` — every method call + events |
| `GET /api/data` | WebSocket streaming one block's output (ticket-gated) |

Wire format: one JSON object per WS text frame. hello -> welcome ->
{type:request,id,method,payload} -> {type:response,id,payload|error}; server
pushes {type:event} unprompted. Revisions 0..24 negotiated (server speaks 24).

Socket: `/run/user/1000/rex/server.sock`  (also `$REX_SERVER` inside rex terms)
CLI convenience already present: `rex api list | describe <m> | call [-s S] <m>`.

End-to-end demonstrated (rexclient.py):
    session.create (window running com.superlogical.terminal.shell,
                    options.command = ["sh","-c","...read loop..."])
    session.attach
    session.list_blocks            -> block_id
    block.method format {"content":"READY"}
    block.method write {"data":"ping-one\n"} -> {"bytes_written":9}
    block.method format {"content":"READY\nping-one\nGOT:ping-one"}   # live proc
    session.destroy

## Gotchas found by doing it

1. **Client WS frames must set the mask bit (0x80) in byte 2.** Missing it made
   the server silently drop every message and close the socket. Server frames are
   unmasked.
2. `com.superlogical.terminal.shell` options: `command` is a **string array**,
   not a string (`{"command":["sh","-c","..."]}`). Bare string fails 400.
3. A connection must `session.attach` before `session.*` calls on that session,
   or you get `conflict: stream is not attached`.
4. Server offers `permessage-deflate` but works fine without it (we don't ask).
5. Events interleave with responses and can precede the response to the request
   that caused them. Never read "the next frame" as your response — demux by
   `type` (rexctl.py does this with a reader thread).

## Artifacts in this dir

- `rexctl.py`      [NEW 2026-12-12] reusable client. `Rex` class: reader-thread
                   demux of events vs responses, `call`/`call_payload`,
                   `next_event`/`drain_events`, plus helpers bootstrap/attach/
                   attach_all/sessions/blocks/first_shell_block/write/fmt/
                   create_session/shell_window. `python3 rexctl.py` smoke-tests.
- `rexclient.py`   older stdlib WS client (ws_connect/client/call). Superseded by
                   rexctl.py; its `call()` is the buggy block-on-next-frame kind.
- `api-help.json`  GET /api/help snapshot (343 KB, revision 24)
- `llms.txt`       GET /llms.txt snapshot (364 KB, revision 24)
- `the two above are snapshots` — re-fetch from the live server to stay current.

## Open threads / next moves

- ~~Tidy `rexclient.py` into a reusable `rex-ctl`.~~  [DONE 2026-12-12]  see
  `rexctl.py` below.
- ~~Event stream: an early attempt saw 0 events.~~  [DONE 2026-12-12]  It was a
  *client* bug, not a server one. Root cause: events are interleaved with, and
  may arrive *before*, the response to the request that caused them. A client
  that sends a request then blindly reads "the next frame" as its response
  silently eats every event. `rexctl.py` uses a reader thread that demuxes
  {type:event} from {type:response}. Verified live with
  `session.attach_all {event_scope:"all"}`: session_created, session_destroyed,
  and block_event all arrive, each with a monotonic `seq` starting at 1. Each
  response also carries `seq` = last event already in its result; combine per
  llms.txt "Combining Results With Events" (skip events with seq <= response.seq).
- plan10 `ai/` catalog entry for the rex interface (verified-only schema, same as
  jacme used).  [not written]
- Decide deliverable: `jrex` front-end (port jacme verbs onto rex) vs. leave it.
  [open — rexctl.py now provides the transport that such a front-end would sit on]

## Verified this session (2026-12-12)

- server up, revision 24, sock /run/user/1000/rex/server.sock; session `arid-alcove`.
- rexclient.py smoke test passes.
- event stream works (see above); the old "0 events" was a client framing bug.
- round-trip into a live process: created a shell session whose program is a
  `while read` loop, `block.method write "hello\n"`, then `format` shows
  `hello-from-rexctl\nGOT:hello-from-rexctl`. live injection confirmed.

## Fast restart

    rex ls                                   # sessions; 'arid-alcove' is the live one
    rex api call server.status               # server up? revision 24
    python3 rex/rexctl.py      # smoke test (rexctl, preferred)
    python3 rex/rexclient.py   # old smoke test

## PoC built (2026-12-12): ghostty <-> rex bridge

Plan: `poc-plan.md` (rendered `../pdf/poc-plan.pdf`).
Helper: `rex-bridge` — runs under ghostty, mirrors one rex block:
  * render: poll `terminal.format {format:"vt",extra_cursor:true}`, repaint on
    change with `ESC[2J ESC[H` (full repaint).
  * input: raw-mode stdin bytes -> `terminal.write` (escape sequences pass
    through, so arrows/C-c/C-l work).
  * geometry: `TIOCGWINSZ` at start + SIGWINCH -> `terminal.resize`.
Launch: `ghostty -e ./rex-bridge <session> [block]`.

rexctl.py gained: find_session/find_block (id|label|prefix), resize, format.

Verified:
  * headless pty test: render (colored DEMO visible), input (server echoed
    "echo:[hello world]"), resize (server -> 132x44) all pass.
  * REAL ghostty launch: `ghostty -e rex-bridge <session> <block>`; the rex
    block's size became 61x20 — the live ghostty pane, proving the full loop
    ghostty -> bridge -> rex.resize -> block. (Wayland: grim can't screenshot
    this compositor and xdotool can't drive native Wayland, so typed-input
    proof stayed in the headless test.)

Gotcha: `session.destroy` also needs `session.attach` first (conflict
otherwise). `TIOCGWINSZ` can read 0x0 in a race at startup; guard it.

## rex-bridge: window compositor mode (2026-12-12)

Added `rex-bridge --window <session>`: composites the session's active window's
tiled vertical split into one terminal — it resizes the two panes to fit (split
the caller's height, minus one row), renders each with `format=vt`, and draws a
`─` rule between them with absolute cursor positioning. Input goes to the
focused block. Verified headless (both panes + divider + typed echo) and under
real ghostty (panes sized to the actual 61-col pane).

So "open a new window and split it vertically" is done at the rex level
(`session.create` + `session.new_split direction=vertical`) and made visible by
running the bridge under ghostty. Note: ghostty's own CLI has `+new-window` but
no `+new-split`, and no way to run a command in a split, so the compositor is
our own.

## rex-bridge fixes after "looks weird" (2026-12-12)

Problems seen live: couldn't type in the top pane, couldn't exit, generally odd.

Root causes and fixes:
  * NO way to quit. Added Ctrl-] to quit the bridge (feeds the user's terminal
    back, leaves alt screen). Ctrl-o now switches focus between the two panes.
    Before, focus was fixed (and had been set to the *bottom* pane, so the top
    pane looked dead).
  * NO visible cursor: window mode omitted extra_cursor. Now each pane renders
    with extra_cursor and the bridge repositions the real cursor into the
    focused pane after each repaint.
  * LATENT render bug: the bottom pane's vt uses absolute cursor addressing
    (CUP/VPA) as if its screen were 1..N, so pasting it at row H+1 put anything
    below the first rows in the wrong place. Fixed by offset_rows() adding H to
    CUP/VPA row numbers.
  * Repaint hides the cursor during the frame write to cut flicker.
  * Top pane is now a shell too (the earlier live-counter pane looked frozen and
    swallowed nothing).

Verified: focus switch (Ctrl-o moves input TOP->BOT), both panes get bytes,
Ctrl-] exits with status 0, composite decode shows correct rows + divider.
