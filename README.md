# plan10 — a Plan 9 laboratory on a Linux base

*Concept/feasibility brief. Prompted by an idea-thread: "Plan 9 is a dead project;
what if we took a bare Debian or Arch distro and used agentic AI to add
plan9-inspired features, userspace-only?" This brief extends the seed's ten
concepts, adds the ones it missed, and answers the two questions the seed left
open: **is it feasible**, and **which base**.*

---

## 1. Thesis

The seed's ten ideas are mostly **re-derivations of things that already run on
Linux today** — `plan9port` alone ships rc, sam, acme, mk, plumber, factotum, a
9P client (9p/9pfuse) and a Venti port[1][2], and it is a one-command install on
Arch[9]. "Bring Plan 9 userspace to Unix" is a twenty-year-old solved problem.
So plan10's defensible contribution is **not** the userland, and **not** the
kernel (Glendix tried that and died[12][13]). It is the *integration and the
namespace tooling*: an opinionated overlay that wires the existing pieces into a
coherent Per-Process-Namespace environment and fills the two or three gaps
nothing packaged fills today.

Two corrections to the premise before anything else:

- **"Plan 9 is a dead project" is half-wrong.** Plan 9-from-Bell-Labs is frozen,
  but **9front is actively released** ("This Was Supposed to Be Fun", 2025-style
  cadence)[26], `plan9port` is maintained[1], and Inferno got a 64-bit revival in
  2026[28]. More to the point, **Plan 9 the *ideas* won**: Linux namespaces were
  explicitly inspired by Plan 9 namespaces (Al Viro, `CLONE_NEWNS`, 2002)[20], and
  Fuchsia, Redox and Genode all borrow the model[17][18]. plan10 is a laboratory
  for the ideas Linux *only partially* adopted — not a resurrection.
- **This is not a distro; it is an overlay.** Installer, repos, support and
  security response are what "distro" promises, and that is what killed Glendix
  and Harvey[12][16]. Ship it as an Arch **repo + `plan10` metapackage +
  archiso profile**, and call it a distro only if it earns that later.

**Verdict in one line:** the idea is feasible, worth building, and ~70 % of it is
already packaged — but **step one is documentation, not code.** Phase 1 closes the
educational gap (see §Phases and `course/`); the build (namespace tooling + a
couple of synthetic servers, on **Arch**) is Phase 2.

---

## Phases — Phase 1 builds nothing

| Phase | What it is | Deliverable | Builds anything? |
|---|---|---|---|
| **1 — Education** | Document the Plan 9 → Linux gap: which ideas crossed, which never did, why, and how to exploit them | a tutorial + lab **course** in `course/` | **No. Nothing is built.** |
| **2 — The layer** | the `plan10` overlay: `nsrun`, `netsrv` (`/net`), `srvfs` (`/srv`), `$NAMESPACE` wiring | packages + `archiso` image | yes |
| **3 — Distro** *(optional)* | a standalone ISO, only if it outlives Glendix and Harvey[12][16] | a distro | yes |

Phase 1 exists because the interesting question is not "can we rebuild Plan 9"
(barely, and it isn't usable daily[1]) but "**which Plan 9 ideas already live in
Linux uncredited, and which never crossed and why**". That gap is closed by
teaching, and teaching is cheaper than code — so Phase 1 produces **only
documents and labs**, never a running system. The Phase-2 build roadmap is §7.

---

## 2. What plan10 actually is

plan10 is a **layer on top of a prerequisite stack**, not a self-contained
system. plan9port and the 9P machinery are *declared dependencies* of the `plan10`
metapackage — depended on, never forked or vendored.

```
   ┌───────────────────────────────────────────────────────────────┐
   │ plan10 — the layer   (own repo: plan10 + plan10-<tool>)       │
   │  • nsrun    per-process namespace launcher (Plan 9 semantics) │
   │  • netsrv   9P/FUSE /net  (network as a file tree)            │
   │  • srvfs    /srv service registry over unix sockets + 9P      │
   │  • wiring   plumbing rules + factotum + $NAMESPACE            │
   ├── prerequisites (metapackage dependencies) ───────────────────┤
   │ plan9port  rc sam acme mk plumber factotum 9p 9pfuse venti    │
   │ 9base · v9fs · diod · 9mount · 9pfuse · FUSE · unshare/bwrap  │
   ├───────────────────────────────────────────────────────────────┤
   │ Arch base  (x86_64, rolling kernel: ns · FUSE · overlayfs)    │
   └───────────────────────────────────────────────────────────────┘
```

The buildable artefact is small: a metapackage plus three or four daemons, over
a prerequisite stack that already exists. See `integration-boundary.md` for the
layer/prerequisite split.

---

## 3. Base recommendation: **Arch** (not Debian)

| Factor | Arch | Debian | Winner |
|---|---|---|---|
| Plan 9 **userland** packaged | `plan9port` **and** `9base` in official `extra`[9][10] | `9base` in sid only[7]; **`plan9port` not in Debian at all**[36] | **Arch** |
| 9P plumbing | diod/9mount/9pfuse in AUR | `diod`[5] + `9mount`[6] in main | Debian (mainline) |
| Update model | rolling, newest kernel/FUSE/9p | stable lags ~2 yrs; testing is not a product | **Arch** |
| Unprivileged-userns default | enabled on all official kernels except linux-hardened[11] | enabled since bullseye[11]-class, but AppArmor profiles ship and the 2024-26 trend is restriction[32] | **Arch** (opt-in hardening) |
| Custom-ISO tooling | `archiso` — the standard path for Arch derivatives | `live-build` — heavier | **Arch** |
| Packing plan10's own tools | AUR PKGBUILD today, custom repo later | Debian-Policy/mentor or hand-rolled apt repo | **Arch** |

**Decision: Arch.** The project exists to exercise the *newest* namespace, FUSE
and 9P behaviour, and Arch is the only base of the two that ships the Plan 9
userland in official repos and tracks the kernel that makes the exercise
meaningful. Debian would be the right base if plan10 were a long-support,
enterprise-facing product — it explicitly is not (see `base-choice.md`).

---

## 4. Feasibility, by the ten seed concepts

Grade key: **SHIPPED** = runs today, packaged · **PARTIAL** = works with a real
gap · **BUILD** = new userspace work, feasible · **BLOCKED** = needs kernel work.

| # | Seed concept | Linux mechanism | Grade | Note |
|---|---|---|---|---|
| 1 | Per-process namespace (bind/mount) | mount+user ns (`unshare`/`bwrap`)[30] | PARTIAL | bind mounts OK in userns; *new* mounts restricted (see §5) |
| 2 | 9P as universal glue | v9fs + `9pfuse`[3][1] | SHIPPED | 9P2000 / 9P2000.L |
| 3 | Union directories | overlayfs / unionfs-fuse | SHIPPED | semantics differ: P9 union merges+concatenates; overlay layers |
| 4 | `/net` network-as-filesystem | none native; FUSE daemon | BUILD | the genuine new server work |
| 5 | Plumber | `plumber` ships in plan9port[1] | SHIPPED | rules not wired system-wide by default |
| 6 | Factotum | `factotum` ships in plan9port[1] | SHIPPED | overlaps ssh-agent/gpg-agent; not system-integrated |
| 7 | `/srv` service registry | none native | BUILD | thin wrapper over `/run` + unix sockets + 9P |
| 8 | `rfork`/clone | `clone(2)`, `unshare(2)`, p9p `rfork`[1] | SHIPPED | API exists; no Plan 9 *semantics* layer |
| 9 | Text kernel state (`ctl`/`data`) | `/proc`,`/sys`,cgroupfs,configfs | SHIPPED | Linux already did this — least novel item |
| 10 | Synthetic file servers for everything | FUSE + 9P server libs (`rust-9p`[33], lib9p/styx) | SHIPPED | the umbrella; tooling exists |

**None of the ten is infeasible.** Seven are shipped today, two are modest new
servers, one (per-process namespace with *unprivileged new mounts*) has a hard
kernel caveat.

---

## 5. The three things that actually bite

1. **Unprivileged 9P mount is not possible on the v9fs kernel client.** v9fs
   lacks `FS_USERNS_MOUNT`, so a 9P filesystem cannot be mounted from inside an
   unprivileged user namespace; only `FS_USERNS_MOUNT`-flagged filesystems
   (proc, sysfs, tmpfs…) mount there, and bind mounts of already-mounted trees
   are the exception[21]. The workaround is a **FUSE client** (`9pfuse`[1]) or a
   SUID `9mount`[6]. This is *the* crack in the "Plan 9 namespace model,
   per-process, unprivileged" promise, and the one place plan10 does real work:
   either ship FUSE-based 9P and accept its cost, or push `FS_USERNS_MOUNT` for
   9p upstream. Everything else in the design leans on this.
2. **The core primitive is under security pressure.** Unprivileged userns
   creation expands reachable kernel attack surface and has driven a wave of
   CVEs; through 2024-26 distros are tightening it (Ubuntu AppArmor profiles;
   "3.4×" attack-surface figure)[32]. plan10 must *decide* its posture — a lab
   box that enables unprivileged userns, or a hardened profile — and not pretend
   the default is neutral.
3. **The "AI generates synthetic file servers" pillar is the weakest claim.**
   Generating boilerplate is not the bottleneck; correctness and the security of
   a filesystem-shaped attack surface are. This survives only in the narrow form
   in §6.

---

## 6. What is genuinely new (and what to cut)

**Build this (the missing 30 %):**
- **`nsrun`** — a launcher that gives a process a *Plan 9-shaped* namespace:
  `bind`/`mount` semantics, union dirs, selective inheritance, all unprivileged.
  casey/9x sketches exactly this as a FUSE filesystem[15]; plan10 packages it
  and gives it Plan 9 ergonomics instead of raw `unshare`.
- **`netsrv`** — the `/net` filesystem (clone/data/ctl) as a FUSE or 9P server.
  Nothing packaged does this; it is the most Plan 9-defining missing piece.
- **`srvfs`** — `/srv` as a rendezvous over `/run` + unix sockets + 9P.
- **Integration layer** — plumbing rules, factotum, and rc/acme/mk wired into a
  coherent profile, so the pieces compose as one environment. This layer
  *depends on* plan9port + the 9P stack (declared metapackage deps); it does not
  fork, vendor or link them — see `integration-boundary.md`.

**Cut / reframe:**
- "AI scaffolds servers on the fly" → **AI as dev convenience only** (scaffold
  boilerplate 9P servers in a typed language with a real library[33], generate
  tests including negative ones). Not an architectural pillar, not
  "self-optimizing plumbing rules" — that claim is unfalsifiable.
- "New distro" → an **overlay/repo + archiso image**.

---

## 7. Phase-2 build roadmap (after the course)

*(These steps build. Phase 1 — the course in `course/` — builds none of them.)*

| Step | Deliverable | Proves |
|---|---|---|
| 0 | `pacman -S plan9port 9base fusermount` on a stock Arch VM; run `rc`, `acme`, `9p` against a local 9P server | the base is real, not theoretical |
| 1 | `plan10` metapackage (declares `plan9port`, `9base`, `diod`, v9fs/FUSE as deps) + repo skeleton (archiso profile) | packaging + prerequisite path exists |
| 2 | `nsrun` MVP over unshare/overlayfs, unprivileged | the core primitive works end-to-end |
| 3 | `netsrv` `/net` FUSE server (`clone`/`data`/`ctl`) | the defining Plan 9 server exists on Linux |
| 4 | `srvfs` + plumbing rules + factotum wiring | services compose as one system |
| 5 | (stretch) upstream `FS_USERNS_MOUNT` for 9p | removes the last hard limit |

Each step is a runnable artifact, not a document. If step 2 cannot be made to
work unprivileged on the chosen base, that is the finding that matters.

---

## 8. The uncomfortable conclusion

plan10 is **not** a resurrection of Plan 9 and should stop being framed as one.
Plan 9's ideas already won inside Linux, unevenly: `/proc` is here, per-process
mount namespaces are here, "everything is a file" is here in part. What is
missing is *coherence and reach* — a unified, unprivileged, networked namespace
model, and the small servers (`/net`, `/srv`) that make it feel like a system
rather than a bag of syscalls. That is a real, bounded, buildable gap. It is also
**narrower than the seed doc implies**, and the honest pitch is a laboratory for
Unix professionals — not a general-purpose OS, not an AI product, and not a
distro until it survives longer than Glendix and Harvey did.

---

## Folder index

- `concepts.md` — the full concept catalogue (28 items: the seed's 10 + 18 more).
- `prior-art.md` — graded survey of what already exists.
- `base-choice.md` — Arch vs Debian, decided.
- `integration-boundary.md` — how plan10 and plan9port should relate (in / orthogonal).
- `sources.md` — graded evidence table (claim → source → weight).
- `evidence/pages/` — raw page extracts behind every claim.
- `diagrams/*.svg` — stack, concept map, base decision, namespace model.
- `pdf/` — every doc above plus the diagrams as PDF (Garamond body, Courier mono).
- `course/` — **Phase 1**: the tutorial + lab course on the Plan 9 → Linux gap
  (scope/plan `course/README.md`, module map `course/syllabus.md`), organised into
  five threads — **containers, security, performance, networking, distributed
  compute**. Builds nothing.
- `md2pdf.sh` — standalone md→PDF renderer: Garamond body, Courier mono, and it
  **checks/repairs** ASCII-art grid alignment (`--check`, `--fix`) and auto-sizes
  the mono font so art never wraps. `build-pdf.sh` rebuilds the whole `pdf/` set.

## Sources

[1] https://9fans.github.io/plan9port — Plan 9 from User Space (plan9port) home
[2] https://en.wikipedia.org/wiki/Plan_9_from_User_Space — Plan 9 from User Space - Wikipedia
[3] https://www.kernel.org/doc/html/latest/filesystems/9p.html — v9fs: Plan 9 Resource Sharing for Linux (kernel docs)
[5] https://packages.debian.org/trixie/diod — Debian package: diod (trixie/stable)
[6] https://packages.debian.org/sid/9mount — Debian package: 9mount (sid)
[7] https://packages.debian.org/unstable/9base — Debian package: 9base (sid)
[9] https://archlinux.org/packages/extra/x86_64/plan9port — Arch package: plan9port (extra)
[10] https://archlinux.org/packages/extra/x86_64/9base — Arch package: 9base (extra)
[11] https://wiki.archlinux.org/title/Security — ArchWiki: Security (unprivileged userns default)
[12] https://www.glendix.org — Glendix: Bringing the beauty of Plan 9 to Linux
[13] https://www.glendix.org/docs/quickstart — Glendix quickstart (kernel patch 2.6.31.6)
[15] https://github.com/casey/9x — casey/9x: Plan 9 for Unix (FUSE namespaces)
[16] https://harvey-os.github.io — Harvey OS (retired 2023)
[17] https://doc.redox-os.org/book/everything-is-a-file.html — Redox: Everything is a File
[18] https://fuchsia.dev/fuchsia-src/concepts/process/namespaces — Fuchsia Namespaces
[20] https://en.wikipedia.org/wiki/Linux_namespaces — Linux namespaces - Wikipedia
[21] https://lwn.net/Articles/652468 — LWN: Filesystem mounts in user namespaces
[26] https://9front.org — 9front.org
[28] https://www.theregister.com/os-platforms/2026/11/24/infernode-gives-bell-labs-inferno-os-a-64-bit-second-wind/5311704 — The Register: InferNode 64-bit Inferno revival (2026)
[30] https://wiki.archlinux.org/title/Bubblewrap — ArchWiki: Bubblewrap
[32] https://www.systemshardening.com/articles/linux/linux-unprivileged-namespace-restriction — Restricting Unprivileged User Namespaces (3.4x attack surface)
[33] https://github.com/pfpacket/rust-9p — pfpacket/rust-9p (Tokio 9P2000.L library)
[36] https://packages.debian.org/search?keywords=plan9port&searchon=names&suite=all&section=all — Debian package search: plan9port (no results)
