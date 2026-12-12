name          = "acme-new-window-write"
surface       = "acme"
intent        = "Create a NEW acme window and put text in its body"
run           = "printf '%s\\n' \"$TEXT\" | 9p -a \"unix!$NAMESPACE/acme\" write new/body"
preconditions = "see acme-connect"
verified      = "2026-12-12"
evidence      = "created window id 12; index showed 12 with 37 chars body; read 12/body back OK"
gotchas       = "Writing to 'new' (the directory) creates an EMPTY window then errors; target new/body."
gotchas       = "Address is relative to service root: 'new/body', not '/new/body'."
gotchas       = "body always APPENDS and ignores file offset; to replace, delete the window first."
---
`new` is an acme directory that behaves like the numbered window dirs. Walking
to any file inside it *creates a new window* as a side effect of the walk
(acme's fsys sends to its cnewwindow channel on the walk). So the path you
write to is what creates the window.
