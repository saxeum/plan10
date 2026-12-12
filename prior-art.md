# plan10 — prior art

*What already exists in this space, graded. The purpose is to state plainly which
parts of plan10 are prior art (most of them) and which parts are the defensible
contribution.*

---

## A. Plan 9 userland on Unix — **the problem the seed thinks it is solving**

| Project | What it is | Status | Weight |
|---|---|---|---|
| **plan9port** (p9p) | Port of most Plan 9 libraries + programs: `rc`, `sam`, `acme`, `mk`, `plumber`, `factotum`, `9p`/`9pfuse`, `venti`[1][2] | maintained; packaged on Arch[9] | **primary — the incumbent** |
| **9base** | Minimal Plan 9 userland (rc, sam, mk, awk, sed…) derived from p9p[8] | archived-ish; in Arch `extra`[10], Debian sid[7] | primary |
| **frontbase** | 9base rebuilt from the 9front distribution[23] | niche | secondary |
| **goblin / Torgo** | Go re-implementations of the Plan 9 userland[23] | niche | secondary |
| **acme2k / wily / Edwood / vis** | acme/sam re-implementations and structural-regex editors[23] | active-ish | secondary |

**Implication:** "bring Plan 9 userspace to Unix" is a solved, packaged problem.
plan10 cannot own it; it can only compose it (see `integration-boundary.md`).

---

## B. Full Plan 9 systems (not Linux) — **the "just run this instead" counter**

| Project | What it is | Status | Weight |
|---|---|---|---|
| **9front** | The de-facto maintained Plan 9 fork; regular releases[26] | **active** | primary |
| **Plan 9 4e / 9legacy** | Bell Labs release; 9legacy ships updated images[42] | frozen/curated | primary |
| **Harvey OS** | MIT-licensed Plan 9 re-base, Go userspace | **retired 2023**[16] | primary |
| **ANTS** (Advanced Namespace Tools) | Powerful namespace tooling *on 9front*[29] | active, P9-native | primary |

**Implication:** if a user wants the real thing, 9front exists and is alive. plan10's
pitch must be *"Plan 9 ideas on a Linux base you actually run"*, not "Plan 9".

---

## C. Kernel-level Plan 9 on Linux — **the cautionary tale**

| Project | What it was | Outcome | Weight |
|---|---|---|---|
| **Glendix** | Plan 9 binary loader (`binfmt_plan9`), ~51 syscalls, was heading for `/net`; goal a distro with Plan 9 userland instead of GNU[12][13][14] | **dead** (last activity ~2011; kernel 2.6.31) | primary |
| **uglendix** | User-mode re-do of Glendix | **dead** (host down)[43] | secondary |

**Implication:** kernel-patching is the failure mode the seed correctly avoids.
Glendix is the precedent for "userspace-only or don't bother".

---

## D. 9P plumbing on Linux — **the transport plan10 builds on**

| Project | Role | Status | Weight |
|---|---|---|---|
| **v9fs** (kernel) | 9P client; virtio/vsock/tcp/usb transports[3] | in mainline; **no `FS_USERNS_MOUNT`**[21] | primary |
| **diod** | 9P2000.L file server (the "NFS-ish" server)[4][5] | maintained; Debian main[5] | primary |
| **9mount** | SUID mount helper for v9fs[6] | Debian sid[6] | primary |
| **9pfuse** | FUSE 9P client — the unprivileged path[39] | in p9p[1] | primary |
| **u9fs** | Plan 9's own Unix 9P file server[44] | legacy | secondary |
| **rust-9p / lib9p / styx / c9** | 9P server/client libraries in modern languages[33] | active | primary (for plan10 code) |

**Implication:** the transport exists; the *ergonomics and the unprivileged path*
are the gap plan10 fills.

---

## E. Namespaces-as-filesystem for Unix — **closest prior art to plan10**

| Project | What it is | Status | Weight |
|---|---|---|---|
| **casey/9x** | Plan 9-style per-process namespaces as a FUSE filesystem on Linux/OS X; `bind`, `mount`, namespace-inheritance control[15] | **sketch** (11 commits, unbuilt wishlist) | primary |
| **ANS / ANTS** (P9-native) | The namespace tooling that *would* be ported[29] | active on 9front | primary |

**Implication:** casey/9x is the idea plan10 would productise; it is a sketch, not
a product. That is the genuine opening — and the thing to credit.

---

## F. Design-space cousins — **others took the ideas, differently**

| Project | Borrowed | Weight |
|---|---|---|
| **GNU Hurd translators** | "Everything is a file server" as a first-class architecture[19] | primary |
| **Redox** | Scheme-rooted paths; "everything is a URL"[17] | primary |
| **Fuchsia** | Per-component namespaces, capability-based access[18] | primary |
| **Genode** | Component model with file-system sessions | secondary |
| **Linux namespaces** | Directly "heavily inspired by" Plan 9; Al Viro, `CLONE_NEWNS` 2002[20] | primary |

**Implication:** plan10's ideas are mainstream, not fringe. The novelty is
*integration on stock Linux*, not the concept.

---

## G. "Everything is a file" OSes — **the portable-metaphor cousins**

| Project | What it is | Status | Weight |
|---|---|---|---|
| **Inferno** | Plan 9 successor; hosted VM, "everything is a file"[27] | legacy, but **64-bit revival (InferNode, 2026)**[28] | primary |
| **Plan 9 from Bell Labs** | The original[42] | frozen | primary |

---

## H. The honest counter-summary

For every Plan 9 concept the seed lists, something on Linux or in the Plan 9
world already covers it:

- Want the **userland** → `plan9port` / `9base`[1][8].
- Want **9P plumbing** → v9fs + diod + 9mount + 9pfuse[3][4][6][39].
- Want the **real OS** → 9front[26] (or run it in a VM).
- Want the **namespaces idea, taken seriously** → casey/9x[15] (a sketch) or ANTS
  on 9front[29].

What is **not** covered by any single project:
1. A **packaged, unprivileged, Plan 9-shaped namespace layer on stock Linux**.
2. **`/net` and `/srv`** as real synthetic file systems on Linux.
3. A **coherent composition** of the above into one installable environment.

That three-item list is plan10. Everything else in the seed is prior art and
should be cited as such.

---

Internal: see `README.md` §3–6, `concepts.md`, `integration-boundary.md`.

## Sources

[1] https://9fans.github.io/plan9port — Plan 9 from User Space (plan9port) home
[2] https://en.wikipedia.org/wiki/Plan_9_from_User_Space — Plan 9 from User Space - Wikipedia
[3] https://www.kernel.org/doc/html/latest/filesystems/9p.html — v9fs: Plan 9 Resource Sharing for Linux (kernel docs)
[4] https://github.com/chaos/diod — diod: Distributed I/O Daemon, 9P file server
[5] https://packages.debian.org/trixie/diod — Debian package: diod (trixie/stable)
[6] https://packages.debian.org/sid/9mount — Debian package: 9mount (sid)
[7] https://packages.debian.org/unstable/9base — Debian package: 9base (sid)
[8] https://tools.suckless.org/9base — 9base - suckless.org
[9] https://archlinux.org/packages/extra/x86_64/plan9port — Arch package: plan9port (extra)
[10] https://archlinux.org/packages/extra/x86_64/9base — Arch package: 9base (extra)
[12] https://www.glendix.org — Glendix: Bringing the beauty of Plan 9 to Linux
[13] https://www.glendix.org/docs/quickstart — Glendix quickstart (kernel patch 2.6.31.6)
[14] https://github.com/anantn/glendix — anantn/glendix GitHub
[15] https://github.com/casey/9x — casey/9x: Plan 9 for Unix (FUSE namespaces)
[16] https://harvey-os.github.io — Harvey OS (retired 2023)
[17] https://doc.redox-os.org/book/everything-is-a-file.html — Redox: Everything is a File
[18] https://fuchsia.dev/fuchsia-src/concepts/process/namespaces — Fuchsia Namespaces
[19] https://www.gnu.org/software/hurd/hurd/translator.html — GNU Hurd translators
[20] https://en.wikipedia.org/wiki/Linux_namespaces — Linux namespaces - Wikipedia
[21] https://lwn.net/Articles/652468 — LWN: Filesystem mounts in user namespaces
[23] https://asyncial.github.io/plan-9-linux — Plan 9 -> Linux (catalogue of ports/inspired programs)
[26] https://9front.org — 9front.org
[27] https://en.wikipedia.org/wiki/Inferno_(operating_system) — Inferno (operating system) - Wikipedia
[28] https://www.theregister.com/os-platforms/2026/11/24/infernode-gives-bell-labs-inferno-os-a-64-bit-second-wind/5311704 — The Register: InferNode 64-bit Inferno revival (2026)
[29] https://github.com/Plan9-Archive/plan9ants — plan9ants (Advanced Namespace Tools)
[33] https://github.com/pfpacket/rust-9p — pfpacket/rust-9p (Tokio 9P2000.L library)
[39] https://9fans.github.io/plan9port/man/man4/9pfuse.html — 9pfuse(4) - Plan 9 from User Space
[42] https://9p.io/plan9 — Plan 9 from Bell Labs (4e / 9legacy) at 9p.io
[43] https://sr.ht/~arusekk/uglendix — uglendix (user-mode Glendix) - dead, host down
[44] https://github.com/unofficial-mirror/u9fs — u9fs (Plan 9 Unix 9P file server)
