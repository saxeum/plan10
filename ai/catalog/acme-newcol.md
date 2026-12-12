name          = "acme-newcol"
surface       = "acme"
intent        = "Open a new COLUMN (acme's 'Newcol') from outside — drive the GLOBAL tag with xdotool"
run           = "xdotool mousemove $LX $LY && xdotool click 2   # on 'Newcol' in the global tag (logical coords)"
preconditions = "acme's X window on the SAME X display"
verified      = "2026-12-12"
evidence      = "middle-clicked 'Newcol' (image px 288,10 -> mousemove 144,42, scale 2); a new right column appeared (its Delcol at x~3740) containing a new empty window id 10 (index: '10 18 0 0 0 Del Snarf | Look')"
gotchas       = "Newcol creates a column AND a new empty window in it — the column is never empty. (Contrast: closing that empty window's Delcol via acme-delcol removes the column again.)"
gotchas       = "Newcol lives in the GLOBAL tag (top row: win win win Newcol Kill Putall Dump Exit), not a per-window tag."
gotchas       = "Same coordinate rules as acme-delcol: screenshot/geometry are PHYSICAL px, 'xdotool mousemove' takes LOGICAL (physical/scale; scale=2 here). Confirm with 'xdotool getmouselocation'."
gotchas       = "No file-protocol route: there is no acme/ctl. This is the X/tag route only."
---
Recipe: identical to acme-delcol, but the target word is 'Newcol' in the global
tag. Mechanism (acme window.c/exec.c): 'Newcol' -> newcol() creates a Column and
spawns a window in it. The column tag row then carries its own New/Cut/Paste/
Snarf/Sort/Zerox/Delcol menu.
