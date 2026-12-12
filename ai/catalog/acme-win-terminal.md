name          = "acme-win-terminal"
surface       = "acme"
intent        = "Open a win(1) TERMINAL (a live shell window), optionally in a chosen column — 'win in new col'"
run           = "xdotool mousemove $LX $LY && xdotool click 1 ; setsid win   # focus target column, then run win(1)"
preconditions = "acme running with $NAMESPACE set; win on PATH ($PLAN9/bin); DISPLAY exported"
verified      = "2026-12-12"
evidence      = "focused the right column, ran 'setsid win'; index gained window 12 whose tag is '</home/george/-archlinux Del Snarf | Look Send>' and whose body is a live prompt '~@archlinux > '; OCR put its name tag at x~3112 (right column)"
gotchas       = "A win window is NOT the same as 'write new/body'. new/body makes a BLANK TEXT window (idle file); win runs $SHELL in it and gives it Send + the shell prompt. Wrong one = a dead text box (learned the hard way)."
gotchas       = "win creates its window via acme's normal new-window path -> it lands in activecol. Focus the target column (button-1) FIRST, or win appears wherever was last active."
gotchas       = "Run win detached (setsid ... &) or it ties up the calling shell; give it ~1s before reading index."
gotchas       = "Verify: the new window's tag ends '| Look Send' (win adds Send) and its body shows a prompt. Placement: OCR the window-tag 'Del' x — right column ~3140-3600, left ~528."
---
    export NAMESPACE=/tmp/ns.george DISPLAY=:0 A="unix!$NAMESPACE/acme"
    xdotool mousemove 1750 187 && xdotool click 1     # focus right column (logical px)
    setsid win >/tmp/win.log 2>&1 &
    sleep 1
    9p -a "$A" read index                              # new id, tag '... Look Send'
    # type into it:  printf 'echo hi\n' | 9p -a "$A" write <id>/body  (2-button Send semantics)
