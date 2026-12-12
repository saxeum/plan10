name          = "acme-new-window-in-column"
surface       = "acme"
intent        = "Put a NEW window into a SPECIFIC column (e.g. the right one) — the missing half of the 'win in new col' recipe"
run           = "xdotool mousemove $LX $LY && xdotool click 1   # focus the target column, THEN: printf '%s\\n' \"$TEXT\" | 9p -a \"unix!$NAMESPACE/acme\" write new/body"
preconditions = "see acme-connect + acme-new-window-write; acme on the same X display to focus the column"
verified      = "2026-12-12"
evidence      = "after focusing the new right column (button-1 in its blank body), 'write new/body' created window 11; OCR showed its text at x~3119 and a second window-tag Del at x=3140 -> it landed in the RIGHT column, not the left"
gotchas       = "New windows go to acme's activecol. Interaction sets it: button-1 (or keyboard) in a column => activecol=that column (acme.c). A plain socket 'write new/body' with no prior focus uses whatever column was last active — NOT necessarily the one you want."
gotchas       = "A bare button-1 in an empty column body is harmless (selects nothing). Click in the target column's body/tag area, then write. Confirm with 'getmouselocation' (logical coords!)."
gotchas       = "Verify placement by OCR: the new window-tag 'Del' appears at the right column's x (e.g. 3140), not the left's (528). Do not trust that it 'looks right'."
gotchas       = "The index lists columns left-to-right, windows top-to-bottom within a column — so the new window appends after the last window of its column."
---
The recipe (right column, this box scale 2):

    export DISPLAY=:0 NAMESPACE=/tmp/ns.george A="unix!$NAMESPACE/acme"
    # right-column body center, screenshot px ~ (3500,374) -> logical (1750,187)
    xdotool mousemove 1750 187 && xdotool click 1        # focus right column
    printf '%s\n' "$TEXT" | 9p -a "$A" write new/body     # window appears there
    9p -a "$A" read index

Acme mechanics (util.c makenewwindow): the target column is activecol; falls back
to seltext->col, then t->col, then the LAST column (row.col[row.ncol-1]). Focusing
the column first is what pins it.

## Correction — blank window vs win terminal (2026-12-12)

'write new/body' (this entry) creates a BLANK TEXT window: an idle file buffer,
no shell, no Send. For a live TERMINAL use win(1) instead — see
acme-win-terminal.md. Same column-targeting rule (focus the column first), but
the two produce very different windows: one is a dead text box, the other a
shell. If the request is 'win in new col', reach for win(1), not new/body.
