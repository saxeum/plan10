# plan10 — sources (graded evidence)

*Every load-bearing claim in this corpus maps to a row here. Grade = evidence
class: **primary** (vendor/project/kernel/package's own page), **secondary**
(wikipedia, blog, press). Weight = how much the claim can rest on it.*

| # | Source | Type | Grade | Weight | Caveat |
|---|---|---|---|---|---|
| 1 | plan9port home — https://9fans.github.io/plan9port | project | primary | high | official project page; lists supported OSes + components |
| 2 | Plan 9 from User Space — Wikipedia | encycl. | secondary | med | lists ported components (rc, sam, acme, mk, plumber, Venti) |
| 3 | v9fs kernel docs — kernel.org | kernel doc | primary | **high** | transports, mount options; source for 9p client limits |
| 4 | diod — github.com/chaos/diod | project | primary | high | 9P2000.L server; states NFS-comparison caveats |
| 5 | Debian diod — packages.debian.org/trixie | package | primary | high | diod in Debian trixie (stable) |
| 6 | Debian 9mount — packages.debian.org/sid | package | primary | high | 9mount in sid; "SUID mounting tools for v9fs" |
| 7 | Debian 9base — packages.debian.org/unstable | package | primary | high | 9base in **sid only** |
| 8 | 9base — tools.suckless.org | project | primary | high | tool list; derived from p9p |
| 9 | Arch plan9port — archlinux.org/…/plan9port | package | primary | **high** | in `extra`; conflicts 9base/acme; provides `plan9` |
| 10 | Arch 9base — archlinux.org/…/9base | package | primary | **high** | in `extra`; conflicts plan9port |
| 11 | ArchWiki Security | wiki | secondary | med | unpriv userns enabled on official kernels except linux-hardened |
| 12 | Glendix site — glendix.org | project | primary | high | "goal … a minimalist Linux distribution … Plan 9 userspace" |
| 13 | Glendix quickstart | project | primary | high | kernel 2.6.31.6 patch; `binfmt_plan9`; dated → project decay |
| 14 | anantn/glendix — GitHub | project | primary | high | source repo; last activity |
| 15 | casey/9x — GitHub | project | primary | **high** | P9 namespaces as FUSE; explicitly a sketch/wishlist (11 commits) |
| 16 | Harvey OS — harvey-os.github.io | project | primary | high | "Harvey has been retired" (2023) |
| 17 | Redox: Everything is a File | project doc | primary | med | scheme-rooted paths; notes it does *not* go as far as P9 |
| 18 | Fuchsia Namespaces | project doc | primary | med | per-component namespaces, capabilities |
| 19 | GNU Hurd translators | project doc | primary | med | "everything is a file server" architecture |
| 20 | Linux namespaces — Wikipedia | encycl. | secondary | med | states namespaces "heavily inspired by Plan 9"; Al Viro 2002 |
| 21 | LWN: Filesystem mounts in user namespaces | press/kernel | primary | **high** | `FS_USERNS_MOUNT` list; bind mounts allowed, new mounts restricted |
| 22 | Yotam — Poor Man's Plan 9 Namespaces | blog | secondary | med | the framing piece; argues P9 ns can't be ported cleanly |
| 23 | Plan 9 → Linux (asyncial) | catalogue | secondary | med | port/inspired inventory; curated, not exhaustive |
| 24 | Notes on 9P (gnoack) | blog | secondary | med | 9P wire walk-through; `/tmp/ns.$USER.$DISPLAY` in practice |
| 25 | sigkill.dk — Plan 9 tools on Unix | guide | secondary | med | practical 9base setup; dated 2012 |
| 26 | 9front.org | project | primary | high | active Plan 9 fork |
| 27 | Inferno — Wikipedia | encycl. | secondary | med | P9 successor; "everything is a file" |
| 28 | The Register — InferNode (2026) | press | secondary | med | 64-bit Inferno revival; press, verify on the project page |
| 29 | plan9ants — GitHub | project | primary | med | Advanced Namespace Tools (P9-native) |
| 30 | ArchWiki Bubblewrap | wiki | secondary | med | unprivileged sandboxing |
| 31 | QEMU: 9p root fs | project doc | primary | med | 9p as rootfs transport |
| 32 | Restricting Unprivileged User Namespaces | vendor blog | secondary | med | "3.4× attack surface" — vendor-authored; direction not magnitude |
| 33 | pfpacket/rust-9p | project | primary | med | 9P2000.L library for plan10's servers |
| 34 | 9fans/drawterm | project | primary | med | remote P9 graphical client |
| 36 | Debian plan9port search | package | primary | **high** | "no results" → plan9port is **not** in Debian |
| 37 | p9p intro(4) | man page | primary | **high** | name space = dir of unix sockets; `$NAMESPACE`; kernel niceties absent |
| 38 | p9p post9pservice(3) | man page | primary | high | servers post via 9pserve into the name space |
| 39 | p9p 9pfuse(4) | man page | primary | high | FUSE 9P client (the unprivileged path) |
| 40 | p9p 9pserve(4) | man page | primary | high | multiplexer standing in for the P9 kernel |
| 41 | p9p 9p(1) | man page | primary | med | CLI 9P client; `9P2000` assumed |
| 42 | Plan 9 from Bell Labs at 9p.io | project | primary | med | 4e + 9legacy images |
| 43 | uglendix | project | primary | low | dead (host down) — recorded as negative evidence |
| 44 | u9fs — GitHub mirror | project | secondary | low | Plan 9's Unix 9P server; legacy |
| 45 | AUR: diod | package | primary | high | Arch community build of diod |
| 46 | AUR: 9mount | package | primary | high | Arch community build |
| 47 | AUR: 9pfuse | package | primary | high | Arch community build |

## Claims and their rows

| Claim | Rows |
|---|---|
| Plan 9 userland is a solved, packaged problem on Unix | 1, 2, 8, 9, 10, 23 |
| Arch ships the Plan 9 userland in official repos | 9, 10 |
| Debian does **not** ship plan9port | 36 (search → no results) |
| Debian ships 9P plumbing in main; Arch via AUR | 5, 6, 45, 46, 47 |
| v9fs cannot be mounted from an unprivileged userns | 3, 21 |
| Linux namespaces were inspired by Plan 9 | 20 |
| Glendix (kernel-level) died; goal was a P9-userland distro | 12, 13, 14 |
| casey/9x is the closest prior art to plan10 and is a sketch | 15 |
| Harvey retired | 16 |
| 9front is alive (so "Plan 9 is dead" is too strong) | 26 |
| Unprivileged userns is under security pressure | 11, 32 |
| p9p's namespace = unix-socket dir, `$NAMESPACE`-controlled | 37, 38, 40 |

## Retrieval note

Page bodies were fetched with the browser and saved verbatim under
`evidence/pages/*.txt`; the `web_extract` backend on this host is search-only and
cannot fetch bodies, so evidence is browser-captured, not API-extracted.
