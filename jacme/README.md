# jacme — drive acme from the keyboard

acme is built around the mouse: button 1 selects, button 2 executes/looks, and
the tag's menu words run built-in commands. `jacme` gives every one of those
operations a deterministic command-line spelling, speaking to acme's 9P service.

The point is *composition*: because each action is a process that reads and
writes the same files the mouse does, you can drive acme from a script, a
Makefile, or another acme window — no pointer required.

## The workflow it exists for

The agent (phlaude) runs in one primary `win(1)` window — `$winid` — which is
never closed; closing it kills the agent. Every other window is ephemeral: open
one to do a task, work it, close it.

    id=$(jacme open scratch)      # open a task window, note its id
    jacme -w "$id" insert 0 'hello'
    jacme -w "$id" select '/hello/'
    jacme close "$id"             # done

`jacme close` and `jacme close-others` both refuse to touch the primary `$winid`,
so you can clear the desk in one command without ending yourself:

    jacme close-others            # keep $winid, close all the rest

## How it talks to acme

acme serves its control files over 9P (see `acme(4)`), reached here through a
Unix socket at `$NAMESPACE/acme` and mounted with `9pfuse(1)` at
`$JACME_MNT` (default `/tmp/jacme-$USER`).

Why a mount and not `9p(1)`? A single button action often needs two files open
at once — you set `addr`, then read or write `data` at that address. `9p(1)`
opens one file per invocation, so the address is lost between calls; a held-open
mount keeps both fids alive. Two quirks of the 9P files shaped the code:

* Opening a window's `addr` file **resets** it to `0,0`, so `addr` must be
  written *and read back on the same open* (`write addr; cat <&addr`).
* 9pfuse refuses `O_WRONLY` opens, so every file is opened read-write (`<>`).
* `data` reads run to end-of-file; `xdata` stops at the address end — use it for
  `print`.

## Verbs

| mouse | jacme |
|---|---|
| button-3 address `5` `/re/` `,` `+` `$` | `jacme find ADDR` |
| button-3 in tag (`print` the match) | `jacme print [ADDR]` |
| button-3 edit / Cut / Paste | `jacme replace ADDR TEXT`, `jacme insert ADDR TEXT` |
| button-1 select | `jacme select ADDR` (read back with `jacme sel`) |
| button-2 execute (`Send` in a shell window) | `jacme send [ADDR]` |
| a tag-menu word (`Del` `Snarf` `Undo` `Redo` `Put` `Get` `Look`) | `jacme run CMD` |
| a window-tag block message (`name`, `clean`, `dirty`, …) | `jacme run name X`, `jacme run clean` |
| open / close a window | `jacme open [NAME]` / `jacme close ID` |
| close every task window | `jacme close-others` |
| `index` (window inventory) | `jacme list` |

The target window is `-w ID`, `$JACME_WIN`, or `$winid` (set for you inside a
`win(1)` window), so within acme you can omit `-w`.

`run` maps a word to the right file: tag-menu words (`Del Snarf Undo Redo Put Get
Look`) are sent as a button-2 event on the window tag (the `event` file executes
the word where it sits); the window-tag block messages (`name clean dirty show
get put del delete cleartag mark nomark menu nomenu font dump dumpdir`) are
written to `ctl`. Column/global words (`Newcol` `Delcol` `Sort` `Zerox` `Kill`
`Dump` `Exit`) have no file and are rejected with a clear message.

`send` writes a button-2 event to the window's `event` file; acme then
**executes** the addressed text. In a plain window the output appears in the
`+Errors` window. (Feeding a *specific* running `win` shell is a mouse-only path
inside acme — no file route — so `jacme send` gives you acme's execute, not an
injection into a live shell.)

## Examples

    jacme list                          # what is open
    jacme -w 9 print '/TODO/'           # show the line matching TODO
    jacme -w 9 replace '/old/' new      # button-3 edit
    jacme -w 9 select '/function/' ; jacme -w 9 sel
    jacme -w 9 run Put                  # save the window's file
    jacme -w 9 send '$'                 # execute the last line
    id=$(jacme win new notes); jacme -w $id insert 0 'hello'

## One real gap: deleting the last characters

A zero-length `data` write — the mouse's Cut of a selection — is silently dropped
by both `9pfuse` and `9p(1)` (0-byte writes never reach acme). So `jacme replace
ADDR ""` cannot delete through `data`. `jacme` works around it by doing such a
deletion as a whole-body read-modify-write; deleting the *entire* body that way
would leave nothing to write, so that one case is refused with a clear message.
Use the mouse's Cut to empty a window completely.

## Not covered

Column layout and a few global commands (`Newcol`, `Delcol`, `Kill`, `Dump`,
`Exit`) have no 9P file and are reached only through the window system's tag
menu. Everything that acts on *text* is here.
