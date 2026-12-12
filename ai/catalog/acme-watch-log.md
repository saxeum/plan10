name          = "acme-watch-log"
surface       = "acme"
intent        = "React to window create/zerox/delete events (an event stream, not a poll)"
run           = "9p -a \"unix!$NAMESPACE/acme\" read log    # BLOCKS until an event"
preconditions = "see acme-connect; each READER sees events only since IT opened log"
verified      = "2026-12-12"
evidence      = "created a window; reader got: '23 new', '23 focus', '14 focus plan10:ai/index'"
gotchas       = "Blocks: run it in the background or with a timeout if you need to keep going."
gotchas       = "Only ops since the reader opened the file are reported (edge-triggered); missed ops are gone."
gotchas       = "Ops are 'new' (create), 'zerox', 'del'. Name field is empty for externally-created windows."
---
log is the acme analogue of an inotify/event source. index is the level-triggered
snapshot of the same state; log is the edge stream. An AI watcher blocks on log
to SEE the human act, then reacts.
