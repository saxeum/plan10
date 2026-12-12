name          = "acme-del-window"
surface       = "acme"
intent        = "Close/delete an acme WINDOW by id over the 9P socket (the 'del col right' reflex)"
run           = "printf 'del\\n' | 9p -a \"unix!$NAMESPACE/acme\" write <id>/ctl"
preconditions = "see acme-connect; know the window <id> from 'read index'"
verified      = "2026-12-12"
evidence      = "wrote 'del' to 5/ctl (a runaway 3.75MB shell window); rc=0; index no longer listed 5; a second write to 5/ctl returned 'file does not exist'"
gotchas       = "This deletes a WINDOW, not a COLUMN. 'del col right' is a misnomer: it closes the window under focus; the column disappears only if it was the sole window."
gotchas       = "<id> is the FIRST field of 'read index'. NEVER hardcode — the id is allocated by acme and dies with the window (5 above is long gone)."
gotchas       = "A dirty window (last index col = 1) is NOT deleted by 'del'; write to it again or use 'delete' in ctl to force. Check dirty first."
gotchas       = "To close a whole COLUMN (acme tag command 'Delcol') there is NO file route — Delcol is a button-2 action on the column tag. See acme-layout-not-scriptable."
---
Socket form (no /mnt/acme mount exists here; acme is socket-only):

    export NAMESPACE=/tmp/ns.george; A="unix!$NAMESPACE/acme"
    id=$(9p -a "$A" read index | awk 'NR==1{print $1}')   # or eyeball the index
    printf 'del\n' | 9p -a "$A" write "$id/ctl"
    9p -a "$A" read index                                   # confirm it is gone

`ctl` is per-window only; its messages are clean/dirty/show/name/font/dump/
dumpdir/delete/... — `del` here means Del (checked delete), `delete` forces.
Neither touches layout. This is the safe way for the AI to clean up a window
the human (or a runaway shell) left behind.
