name          = "acme-connect"
surface       = "acme"
intent        = "Locate and talk to the acme file server (it is a 9P service, not a mount)"
run           = "9p -a \"unix!$NAMESPACE/acme\" <read|write|ls> <path>"
preconditions = "acme running; 9pserve serving $NAMESPACE/acme; NAMESPACE=/tmp/ns.$USER"
verified      = "2026-12-12"
evidence      = "ls / returned: 1 2 acme cons consctl draw editout index label log new"
gotchas       = "acme is NOT mounted at /mnt/acme (no wsys). Only the unix socket exists."
gotchas       = "$NAMESPACE may be empty in a non-win shell; derive from /tmp/ns.$(id -un)/acme."
gotchas       = "9pfuse CAN mount it but writing new/body then gives EPERM; use 9p over the socket for writes."
---
Under acme, the environment has `$NAMESPACE` and a `$font` served over a
9P/FUSE path. acme itself serves its control files as the 9P service named
`acme` via `9pserve -u unix!$NAMESPACE/acme`. There is no kernel mount; you
speak 9P to the socket directly.
