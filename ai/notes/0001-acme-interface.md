# 0001 — the acme file interface, learned by probing

Date: 2026-12-12. Context: first session driving acme from a `win` terminal.

## What acme exposes

Serving the `acme` 9P service (via `9pserve -u unix!$NAMESPACE/acme`) gives:

    .  acme  cons  consctl  draw  editout  index  label  log  new

What each root file is FOR (acme(4)):

    acme     mount point used by `win` for the window's own acme dir (no
             function under acme itself)
    cons     standard+diagnostic output of ALL commands run under acme
             (their stdin is /dev/null); text here appears in a "<dir>/+Errors"
             window, created lazily on first write
    consctl  empty, unwritable; present only for compatibility (cannot turn
             off echo)
    draw     a directory, present to SUPPRESS graphics programs launched in acme
    editout  write-only sink (0200)
    index    one line per window: 5 decimal fields (id, tagchars, bodychars,
             isdir, modified) + the tag; name starts at char 5*12=60
    label    empty, writable-no-effect; rio compatibility
    log      BLOCKING read; streams window ops (create / zerox / delete) as
             "<id> <op> <name>". Reading blocks until there is an op — this is
             how a watcher (e.g. an AI) reacts to window changes.
    new      directory of window dirs; accessing a file in it CREATES a window

Concept: `log` is an EDGE-triggered event stream and `index` is a LEVEL-triggered
snapshot of the same state. An agent can poll `index` or block on `log`.
- `<id>/` — per window, the full set (from source `dirtabw`, mode in parens):
    addr(0600) body(0600 append) ctl(0600) data(0600) editout(0200 w-only)
    errors(0200 w-only) event(0600) rdsel(0400 r-only) tag(0600 append)
    wrsel(0200 w-only) xdata(0600)
  - `body`/`tag` are typed `QTAPPEND|DMAPPEND`: the SERVER enforces append-only,
    which is why writes ignore offset. Modes are the API, not just ACLs.
  - `editout`/`errors`/`wrsel` are write-only sinks; `rdsel` is a read-only source.

## What is NOT exposed (important)

- No `acme/ctl`. No row/column control. Layout is acme's, driven by the cursor.
- `ctl` is per-window only; its messages (in xfid.c): clean dirty show name
  font dump dumpdir delete delete lock unlock dot addr etc. None move a window.

So an AI layer can only: bring windows into existence, put text in them, run
commands in them, read them, name them, delete them. "Open below / close
column" must be a human action or a helper program (spawned, e.g., by a tag
click), never a file write.

## The mechanics that bit us

- Write text to `new/body` (relative to service root), NOT to `new` itself.
  `new` creates an empty window then fails; that littered 9 scratch windows.
- `body` appends and ignores offset; replacing means deleting first.
- Over a 9pfuse mount, `new/body` write gave EPERM; over the 9p socket it worked.
  (FUSE client vs native 9P session differ in what write modes the server grants.)

## Why this matters for plan10

There is no mount at /mnt/acme in this environment — acme is socket-only. That
is exactly the brief's §5 crack: 9P *mount* (unprivileged) is the missing piece.
For now the AI talks to the socket.

## Tag-as-menu

The tag line is a menu: middle-click a word in the tag or body to run it. So
"verbs" (commands) can be offered by writing them into a tag. This is the
acme-native way to give the AI clickable actions, and the fallback for layout
verbs we cannot script.
