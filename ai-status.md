# AI-assisted acme — where the work stands

Status brief, 2026-12-12. Scope: the agent-facing layer built on plan10. Complements
`ai/README.md` (the contract) and `ai/catalog/*` (the executable truth).

## 1. The two assumptions, checked

| Assumption | Verdict | Reality on this box |
|---|---|---|
| Drive acme over the **socket** `$NAMESPACE/acme` **with `9s`** | half right | Socket yes; the client is **`9p`**, not `9s`. p9p ships `9p`, `9pfuse`, `9pserve`, `9fs`, `9import`. There is no `9s`. |
| **Mount with 9FUSE**, then use stdio | read-only | `9pfuse` mounts the socket and lists fine, but writing `new/body` over the mount gives **EPERM**. Over the raw 9P socket the same write works. |

**Rule that falls out:** the agent drives acme with `9p` on the socket; a FUSE
mount is for *inspection only*.

acme is **not** kernel-mounted here — `ls /mnt/acme` finds nothing. It is a 9P
service reached through a Unix socket:

    $ 9pserve -u unix!$NAMESPACE/acme        # the server end
    $ NAMESPACE=/tmp/ns.$USER
    $ 9p -a "unix!$NAMESPACE/acme" read index

## 2. What the agent can do (all verified 2026-12-12)

    enumerate  9p -a "unix!$NAMESPACE/acme" read index
    create     printf '%s\n' "$TEXT" | 9p -a "unix!$NAMESPACE/acme" write new/body
    write body 9p -a "unix!$NAMESPACE/acme" write <id>/body      # appends
    rename     9p -a "unix!$NAMESPACE/acme" write <id>/ctl  <<< 'name X'
    delete     9p -a "unix!$NAMESPACE/acme" write <id>/ctl  <<< 'del'
    watch      9p -a "unix!$NAMESPACE/acme" read log             # BLOCKS, streams events

Key mechanics (from `ai/notes/0001-acme-interface.md`):

- `index` is a **level-triggered** snapshot; `log` is the **edge-triggered**
  event stream (`new` / `zerox` / `del`). An AI watcher blocks on `log` to see
  the human act, then reacts.
- `body` and `tag` are `QTAPPEND|DMAPPEND`: the **server** enforces append-only,
  so writes ignore offset. To replace, delete the window first.
- Writing to `new` (the dir) creates an empty window then errors — target
  `new/body`. Addresses are relative to the service root.
- **Layout is not scriptable.** There is no `acme/ctl`; column/row placement is
  acme's, cursor-driven. The fallback is verbs in a window **tag** (a menu,
  middle-click runs the word) spawning a helper. Logged as a first-class
  *negative* entry.

## 3. What is built

`plan10/ai/` — a plain-file agent memory, greppable by human or agent, no DB:

    ai/README.md      the schema/contract
    ai/index          generated TOC (rebuild-index)
    ai/journal.log    append-only raw record
    ai/catalog/*.md   5 executable entries, fixed schema
    ai/notes/*.md     prose (0001-acme-interface)

Catalog entries: `acme-connect`, `acme-new-window-write`, `acme-read-index`,
`acme-watch-log`, `acme-layout-not-scriptable`. The governing rule: `verified`
is written **only** if the agent actually ran it and saw the result — everything
else is a labelled hypothesis. Negative results are first-class entries.

Supporting glue outside the tree:

    ~/bin/acme-follow      blocks on 'read log'; r-click parent-to-close-folder
    ~/bin/acmeclients      lists processes attached to the acme socket
    ~/lib/plumbing         plan10 plumb rules (pdf->evince, hostname->browser)

## 4. Documentation already produced

Phase-1 concept set (rendered to `pdf/`): `README`, `integration-boundary`,
`concepts`, `prior-art`, `base-choice`, `sources`, and tutorials `9p`, `9pserve`,
`fuse`, `plumber`. Course plan: `course/README`, `course/syllabus` (5 tracks, 21
modules) — but only **Module 0** is written.

## 5. Loose ends

- The tree is under git (`saxeum/plan10`); the p9p hi-DPI tree is separate.
- No *standing* agent watcher exists: the `log`-blocking primitive is documented
  but the loop that watches and acts is not built.
- Phase 1 course modules 1..21 are unwritten.

## Sources

[1] plan9port `9p(1)`, `9pfuse(4)`, `9pserve(4)` man pages
[2] acme(4) — the acme file interface
[3] `ai/notes/0001-acme-interface.md`, `ai/catalog/*`, `ai/journal.log` (this box, 2026-12-12)
