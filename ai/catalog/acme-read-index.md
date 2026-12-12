name          = "acme-read-index"
surface       = "acme"
intent        = "Enumerate open windows and their ids/sizes"
run           = "9p -a \"unix!$NAMESPACE/acme\" read index"
preconditions = "see acme-connect"
verified      = "2026-12-12"
evidence      = "read back 3 lines: id, tagchars, bodychars, isdir, ismodified, then the tag text"
gotchas       = "Format: 5 decimal numbers, each 11 chars + blank; window NAME starts at char 5*12=60."
gotchas       = "Changed windows must be marked 'Put' or the body write shows a modified flag (last col = 1)."
---
index is a table of contents over all windows — the same idiom we use for ai/index.
