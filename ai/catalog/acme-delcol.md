name          = "acme-delcol"
surface       = "acme"
intent        = "Close a whole COLUMN (acme's 'Delcol') from outside — drive the tag with xdotool"
run           = "xdotool mousemove $LX $LY && xdotool click 2   # on a word in the COLUMN tag; LX/LY are LOGICAL coords"
preconditions = "acme's X window on the SAME X display; column is clean (no dirty window) and no window is running an external command"
verified      = "2026-12-12"
evidence      = "middle-clicked the right column's 'Delcol' word; the empty right column collapsed; row-1 OCR then showed only the global tag (win win win Newcol Kill Putall Dump Exit)"
gotchas       = "xdotool mousemove takes LOGICAL pixels; the screenshot (import) and window geometry are PHYSICAL. On this HiDPI/Xwayland box the factor is 2 — mousemove 1862 69 lands on screenshot pixel (3724,138). Always mousemove then 'xdotool getmouselocation' to confirm."
gotchas       = "Screen coord = screenshot pixel + window origin. Get origin with 'xdotool getwindowgeometry --shell $W' (X,Y)."
gotchas       = "Find the word by OCR: 'tesseract shot.png out tsv --psm 6'; read the Delcol token's x,y from the TSV; divide by the display scale for mousemove."
gotchas       = "delcol() returns silently if colclean(c)==0 (a dirty window) and warns if a window 'is running an external command'. Clean up first."
gotchas       = "There is STILL no file-protocol route. Delcol is a tag menu item only; this is the external X route, not a 9P write."
---
Recipe (this box, scale 2):

    export DISPLAY=:0
    W=$(xdotool search --class acme | head -1)          # e.g. 14680065
    xdotool getwindowgeometry --shell $W                # X,Y,W,H in PHYSICAL px
    import -window $W /tmp/acme.png                     # PHYSICAL px screenshot
    tesseract /tmp/acme.png out tsv --psm 6             # find "Delcol" token(s)
    #   choose the Delcol whose x is in the column you want; y<100 => column tag
    S=2                                                 # physical/logical scale
    LX=$(( (imgX + winX) / S )); LY=$(( (imgY + winY) / S ))   # 3724 -> 1862
    xdotool mousemove $LX $LY && xdotool click 2
    import -window $W /tmp/acme2.png; # re-OCR: the column tag's Delcol is gone

The mechanism (acme exec.c): button-2 runs the rune word under the click; `Delcol`
-> delcol() -> rowclose(col, TRUE). Window-tag words (Del/Snarf/Look/Send) resolve
to the window they sit in; column-tag words resolve to the column.

## Refusal: a live win shell blocks Delcol (2026-12-12)

Delcol-on-right FAILED while the column held a win(1) terminal: `delcol()`
refuses any column where `nopen[QWevent/QWaddr/QWdata/QWxdata] > 0` (a window
"running an external command") and writes to acme's `cons`:

    can't delete column; <name> is running an external command

That warning surfaces in a lazily-created "+Errors" window (id with a `+Errors`
tag). The click did NOTHING but the warning appeared. Recovery: find the column's
windows in `read index`, kill the win shell (`ps -ef | grep win`), then delete
each window over the socket (`printf 'delete\n' | 9p -a "$A" write <id>/ctl`),
and only THEN Delcol the now-empty column. (Deleting the shell's window over ctl
works even for a busy win window; the COLUMN close is what is gated.)
