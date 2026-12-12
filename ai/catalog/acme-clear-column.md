name          = "acme-clear-column"
surface       = "acme"
intent        = "Empty a column so it can be Delcol'd — delete each of its windows over the socket"
run           = "for id in $IDS; do printf 'delete\\n' | 9p -a \"unix!$NAMESPACE/acme\" write \"$id/ctl\"; done"
preconditions = "see acme-connect; ids of the target column (from 'read index', which is column-ordered); kill any win shell first if desired"
verified      = "2026-12-12"
evidence      = "deleted windows 10,12,13 of the right column via 'ctl delete'; index then showed only the left column's 3,9; the following Delcol click succeeded"
gotchas       = "Use 'delete' (unconditional), not 'del' — 'del' refuses a dirty window and warns."
gotchas       = "A window running an external command (win shell) set to 1 in the modified column; kill the underlying process first if you don't want a live shell lingering."
gotchas       = "index is column-ordered (left-to-right, top-to-bottom), so the tail ids are the rightmost column's windows."
gotchas       = "The 9P 'ctl del/delete' closes a WINDOW; a COLUMN needs the Delcol tag click once it is empty (see acme-delcol)."
---
    export NAMESPACE=/tmp/ns.george A="unix!$NAMESPACE/acme"
    # right column's window ids are the last lines of index:
    for id in $(9p -a "$A" read index | awk 'NR>2{print $1}'); do
      printf 'delete\n' | 9p -a "$A" write "$id/ctl"
    done
    # the column is now empty -> Delcol it with the acme-delcol xdotool recipe
