# plan10 — concept catalogue (beyond the seed's ten)

*The seed listed ten Plan 9 concepts. Plan 9 has more, and the ten omit the
userland that makes it *feel* like a system. This is the fuller inventory with a
Linux-userspace status for each.*

Grade key:
**SHIPPED** — runs on Linux today, packaged · **PARTIAL** — works with a real
caveat · **BUILD** — new userspace work, feasible · **BLOCKED** — needs kernel
work, out of scope for userspace-only.

| # | Plan 9 concept | Linux mechanism | Grade | Prior art / note |
|---|---|---|---|---|
| 1 | Per-process name space (private `bind`/`mount`) | mount+user namespaces (`unshare`, `bwrap`)[30] | PARTIAL | bind of mounted trees OK; *new* mounts need `FS_USERNS_MOUNT` (see #4) |
| 2 | `bind` / `mount` as an unprivileged operation | `mount(2)` in userns | PARTIAL | new-mount restriction is the crack[21] |
| 3 | 9P as the universal protocol | v9fs (kernel)[3], `9pfuse`[39] | SHIPPED | 9P2000 / 9P2000.L |
| 4 | Unprivileged 9P mount | **none** (v9fs lacks `FS_USERNS_MOUNT`) | BLOCKED* | *workaround: FUSE `9pfuse`[39] or SUID `9mount`[6] |
| 5 | Union directories | overlayfs, unionfs-fuse | SHIPPED | semantics differ: P9 merges + concatenates; overlay layers |
| 6 | `/net` — network as a file tree (`clone`/`ctl`/`data`) | none native | BUILD | the defining missing server |
| 7 | `/srv` — service registry (post/mount fd) | none native | BUILD | thin over `/run` + unix sockets + 9P |
| 8 | Plumber (message routing) | `plumber` ships in plan9port[1] | SHIPPED | rules offline by default |
| 9 | Factotum (auth agent) | `factotum` ships in plan9port[1] | SHIPPED | overlaps ssh-agent/gpg-agent |
| 10 | `rfork` / clone with ns flags | `clone(2)`, `unshare(2)`, p9p `rfork`[1] | SHIPPED | syscalls exist; no P9 semantics layer |
| 11 | Text kernel state (`ctl`/`data`/`status`) | `/proc`, `/sys`, cgroupfs, configfs | SHIPPED | Linux already did this — least novel |
| 12 | Synthetic file servers everywhere | FUSE + 9P libs (`rust-9p`[33], lib9p, styx) | SHIPPED | tooling mature |
| 13 | `rc` shell | `rc` (plan9port[1], 9base[8], Rakitzis rc) | SHIPPED | POSIX-incompatible by design |
| 14 | `acme` / `sam` editors | acme, sam (p9p[1]); acme2k, wily, Edwood, vis[23] | SHIPPED | rich alternative ecosystem |
| 15 | `rio` window manager | rio (p9p[1]); 9wm, wmii, wio, w9wm[23] | SHIPPED | rio needs X11 in p9p |
| 16 | `mk` build tool | `mk` (p9p[1], 9base[8]) | SHIPPED | — |
| 17 | Venti (content-addressed archival store) | `venti` port in p9p[1][2] | PARTIAL | port exists; not system-integrated |
| 18 | Fossil (snapshotting file server) | none native | BLOCKED | kernel-level in Plan 9; no userspace port |
| 19 | `/env` — environment as files | p9p convention; else `env` | PARTIAL | cosmetic on Linux |
| 20 | `/fd` — open fds as files | `/proc/self/fd` | SHIPPED | — |
| 21 | `/prof`, `/debug` — introspection | perf, ptrace, `/proc` | PARTIAL | different shape |
| 22 | `#`-devices (drivers as file servers) | devtmpfs (kernel-owned) | BLOCKED | userspace cannot register `#`-devices |
| 23 | Network-transparent import/export of a name space | `exportfs`/`srv`/9pserve[40], v9fs mount[3] | PARTIAL | works; ergonomics poor |
| 24 | CPU server / remote execution (`cpu`) | ssh/`drawterm`/remote 9P | PARTIAL | no canonical Linux path |
| 25 | `drawterm` (remote graphical name space) | `drawterm`[34] (client needs a P9 server) | SHIPPED* | *needs a Plan 9/9front host |
| 26 | Namespace *tooling* (ANS: `hubfs`, `rerootwin`, `grio`, `aan`) | none | BUILD | the genuinely novel work[29] |
| 27 | `mntgen` / dynamic mount points | `systemd` automount; DIY | BUILD | ergonomic gap |
| 28 | No-`root` / capability-ish permission model | Linux caps + userns | PARTIAL | different model; don't emulate |

\* #4 is "blocked" only for the v9fs kernel path; FUSE makes it *partial* in
practice. #25 needs a non-Linux host.

---

## What this changes about the seed

- **The seed's ten are ~7/10 already shipped.** The list is a re-derivation, not
  a discovery. Items 11 and 12 ("text kernel state", "synthetic file servers")
  are the *least* novel — Linux already did them.
- **The unlisted userland is the point.** rc, acme, sam, rio, mk (13–16) are what
  make Plan 9 *usable*, and they all ship in `plan9port`[1]. Any plan10 that
  ignores them ships a bare toolkit.
- **The unlisted namespace tooling is the real gap.** ANTS-style tooling
  (#26)[29] — namespaces as first-class objects you compose, snapshot and hand to
  processes — has **no Linux equivalent**. This, plus #6 `/net` and #7 `/srv`, is
  where plan10's original engineering lives.
- **Three things are genuinely out of reach userspace-only:** `#`-devices (#22),
  Fossil (#18), and true unprivileged 9p mount (#4). Name them and move on.

---

## Build order (the BUILD/PARTIAL items worth doing)

| Order | Item | Deliverable | Why it earns its place |
|---|---|---|---|
| 1 | #1/#26 | `nsrun` — unprivileged, Plan 9-shaped namespace launcher | the core primitive; everything hangs off it |
| 2 | #6 | `netsrv` — `/net` as a FUSE server (`clone`/`data`/`ctl`) | the most Plan 9-defining missing server |
| 3 | #7 | `srvfs` — `/srv` over `/run` + unix sockets | makes services composable |
| 4 | #4 | 9P-over-FUSE client tuned for the ns layer | removes the v9fs userns limit in practice |
| 5 | #27 | dynamic mount points (`mntgen`) | ergonomics |
| stretch | #4 | upstream `FS_USERNS_MOUNT` for 9p | deletes the last hard limit |

---

Internal: catalogue for `README.md`; per-concept feasibility in `README.md` §4–5;
prior art in `prior-art.md`; the `plan9port` seam in `integration-boundary.md`.

## Sources

[1] https://9fans.github.io/plan9port — Plan 9 from User Space (plan9port) home
[2] https://en.wikipedia.org/wiki/Plan_9_from_User_Space — Plan 9 from User Space - Wikipedia
[3] https://www.kernel.org/doc/html/latest/filesystems/9p.html — v9fs: Plan 9 Resource Sharing for Linux (kernel docs)
[6] https://packages.debian.org/sid/9mount — Debian package: 9mount (sid)
[8] https://tools.suckless.org/9base — 9base - suckless.org
[21] https://lwn.net/Articles/652468 — LWN: Filesystem mounts in user namespaces
[23] https://asyncial.github.io/plan-9-linux — Plan 9 -> Linux (catalogue of ports/inspired programs)
[29] https://github.com/Plan9-Archive/plan9ants — plan9ants (Advanced Namespace Tools)
[30] https://wiki.archlinux.org/title/Bubblewrap — ArchWiki: Bubblewrap
[33] https://github.com/pfpacket/rust-9p — pfpacket/rust-9p (Tokio 9P2000.L library)
[34] https://github.com/9fans/drawterm — 9fans/drawterm
[39] https://9fans.github.io/plan9port/man/man4/9pfuse.html — 9pfuse(4) - Plan 9 from User Space
[40] https://9fans.github.io/plan9port/man/man4/9pserve.html — 9pserve(4) - Plan 9 from User Space
