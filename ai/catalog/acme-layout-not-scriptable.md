name          = "acme-layout-not-scriptable"
surface       = "acme"
intent        = "do NOT try to script window LAYOUT (close col right / open below) — impossible"
run           = "n/a — not possible over the acme file interface"
preconditions = "n/a"
verified      = "2026-12-12"
evidence      = "read acme source: global files are only . acme cons consctl draw editout index label log new; no acme/ctl; ctl messages are per-window only"
gotchas       = "Window column/row placement is owned by acme based on cursor; the files bring windows into EXISTENCE, not into a position."
gotchas       = "There is no 'acme/ctl'. Layout is not in the file protocol."
gotchas       = "Workaround for one-click placement: put verbs in a window TAG (tag is a menu; middle-click runs the word) that run a helper (e.g. 'win -dr') doing the spawn."
---
Per-window ctl (in xfid.c) supports: clean dirty show name font dump dumpdir delete
lock unlock addr dot etc. NONE of them move the window in the layout. acme
decides layout when a window is created. If an AI layer needs 'open project
below', it must either patch acme or spawn layout via a helper program invoked
from a tag click — not via the file tree.

## Column close — 2026-12-12 follow-up

'Delcol' (delete column and all its windows) is an acme TAG command, executed
by button-2 on the COLUMN tag. It has NO file-protocol route: there is no
acme/ctl and no column object. Per-window `<id>/ctl 'del'` closes a window; the
column vanishes only when it holds no more windows. An attempted button-2
xdotool click on the Delcol tag was NOT confirmed (no index change observed), so
the click route stays a HYPOTHESIS: the only verified way to remove a window is
the socket ctl write above.

## SUPERSEDED — Delcol IS reachable externally (2026-12-12)

The click hypothesis above is now VERIFIED. Layout still cannot be scripted over
9P, but acme's tag menu CAN be driven from outside with xdotool when acme shares
the X display: a button-2 click on the column tag's 'Delcol' word closes the
column. See acme-delcol.md. (The earlier 'no index change' was a coordinate bug:
xdotool mousemove uses logical px = physical/screenscale.)
