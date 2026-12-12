# Course syllabus — five tracks, 21 modules

*Detail behind `README.md`. Each module is a tutorial + lab of the shape in
`_templates/module.md`. Tag **landed** = mechanism exists in Linux (constructive
lab); **never** = it didn't cross (analytical lab + sourced reason).*

Conventions: **Lab artefact** = what the learner produces · **Check** = the
falsifiable assertion · **grade** = provenance (verified / plausible / not-P9).

---

## Track C — Containers (the headline landing)

| # | Module | Plan 9 origin | Linux mechanism | Lab artefact | Check |
|---|---|---|---|---|---|
| C1 | `bind` → bind mounts | `bind`/`mount` | `mount --bind` | assemble a rootfs view purely from bind mounts | a process sees a tree that exists nowhere on disk as one path |
| C2 | Namespaces: mount | per-process name space | `CLONE_NEWNS` (2002)[20], `unshare -m`, `nsenter` | create a mount ns, bind into it, `nsenter`, show host unaffected | a change inside `unshare -m` is invisible outside |
| C3 | Namespaces: the full set | per-process resources | pid/net/ipc/uts/cgroup/time ns | a **minimal container by hand** (`unshare`+`pivot_root`) | a shell runs with its own PID 1 and hostname, no Docker |
| C4 | User namespaces & rootless | unprivileged everything | `CLONE_NEWUSER`, `bwrap`, `podman --userns` | run a workload as "root" inside a userns unprivileged outside | `id` says root inside; outside the process is your UID |
| C5 | OverlayFS & image layers | union directories | `overlayfs`[53] | hand-build a 3-layer overlay, write, inspect layers | a write lands in `upperdir`; lower layers stay read-only |
| C6* | **never:** per-process ns as the *default* | every process owns its ns | containers are opt-in & coarse | Plan 9 `bind` session vs a Linux container, side by side | learner states the design difference, not just "both isolate" |

## Track S — Security

| # | Module | Plan 9 origin | Linux mechanism | Lab artefact | Check |
|---|---|---|---|---|---|
| S1 | **Isolation ≠ security boundary** | — | namespaces + caps | enumerate what a container can still reach (`/proc`, syscalls, kernel) | learner shows a container reaching kernel surface (conceptually) and cites the consensus[51] |
| S2 | User namespaces = attack surface | unprivileged everything | userns CVE history; `kernel.apparmor_restrict_unprivileged_userns`[32][51] | run the restriction on/off and measure what breaks | with restriction on, an unprivileged userns task fails; off, it runs |
| S3 | Why mounts are gated | users may `mount` freely | `FS_USERNS_MOUNT` allow-list, `CAP_SYS_ADMIN`[21] | make a 9P mount fail in a userns, then succeed via FUSE | the failure/success pair is reproduced and explained |
| S4 | **never:** no-root / capability model | `none`/`noworld`, capability-ish, no uid 0 | Linux root + caps + `seccomp` | map Plan 9's model to Linux's and name what's lost | learner explains why "root" still exists in 2026 |
| S5 | **never:** factotum vs auth sprawl | one file-based auth agent | ssh-agent, PAM, kernel keyring, Vault | enumerate the four agents, their scopes and failure modes | learner shows the same secret handled by two incompatible agents |

## Track P — Performance

| # | Module | Plan 9 origin | Linux mechanism | Lab artefact | Check |
|---|---|---|---|---|---|
| P1 | "Everything is a file" — and its cost | files are the only interface | `ioctl`/`mmap`/`io_uring` vs read/write | `dd` through `/proc`/`/sys` vs a syscall path; note the gap | learner shows text-file control is measurably slower for a hot path |
| P2 | OverlayFS copy-up & layer cost | union dirs cheap in intent | copy-up on first write[53] | modify a large file in a container layer; watch the copy | editing one byte copies the whole file up |
| P3 | 9P overhead vs virtiofs / native | one protocol, any distance | v9fs cache modes; virtiofs[49][52] | benchmark 9P (`cache=loose`) vs virtiofs vs a bind | 9P loses to virtiofs for a build workload; cache mode changes the gap |
| P4 | **never:** `/net` as files | connections are files | sockets won on speed | compare a socket round-trip with a file read over 9P | learner states the perf reason sockets displaced files |

## Track N — Networking

| # | Module | Plan 9 origin | Linux mechanism | Lab artefact | Check |
|---|---|---|---|---|---|
| N1 | 9P in the wild | the universal protocol | v9fs[3], virtio-9p (QEMU), WSL2 `/mnt/c`[50], Docker Desktop[54], Kata | mount a 9P filesystem across a VM boundary; read/write a file | a file written on one side is visible on the other via 9P |
| N2 | **never:** `/net` network-as-files | `clone`/`ctl`/`data` per connection | `/proc/net` (read-only), sockets | read `/proc/net`, then a FUSE `/net`-style toy | learner contrasts a sockets program with a file-based one |
| N3 | Importing a namespace over the wire | namespace import/export | v9fs mount of a remote export; `nsenter` over ssh | mount a remote 9P export and enter it as a namespace | a process runs in a namespace assembled from another host |

## Track D — Distributed compute

| # | Module | Plan 9 origin | Linux mechanism | Lab artefact | Check |
|---|---|---|---|---|---|
| D1 | **never:** the CPU/file/auth triad; `cpu` | remote execution as a first-class command | ssh + remote builders; no Canonical analogue | run a build on a remote host; contrast with `cpu` | learner names what `cpu` gave that `ssh` does not (namespace transfer) |
| D2 | Content-addressed storage | Venti / Fossil | OCI layers, git, ZFS, CAS build caches[55] | show an OCI layer and a git object are both CAS; hash a blob twice | identical content ⇒ identical hash across two systems |
| D3 | Remote execution & CAS caches | distributed compute in the file model | Bazel REAPI[55], Nix, remote caches | populate a remote-action cache; re-run a build and hit it | second build is a cache hit with zero recompilation |

## Capstone

**Decompose a real container; map it to Plan 9; then break it.**

```
  image pull        → overlay union dirs        → Plan 9 union directories        [C5, P2]
  rootfs view       → bind mounts               → bind / mount                    [C1]
  isolation         → namespaces               → per-process name space          [C2, C3]
  /proc/<pid>/ns/*  → bind-mountable ns handles → name space as a file           [C2]
  trust boundary    → namespaces are NOT a boundary → (Plan 9 never claimed one) [S1]
  resource limits   → cgroupfs (writable files) → ctl/data files                 [P1]
  volume sharing    → virtio-9p / virtiofs      → the universal protocol          [N1, P3]
```

**Artefact:** the annotated map + the by-hand minimal container from C3.
**Check:** every arrow backed by something observed, not read; and the learner
correctly identifies which links are *not* Plan 9 (e.g. cgroups[48]).

---

## Delivery order & grading rule

Recommended: **Module 0** (`modules/00-plan9port-tour.md` — install plan9port,
tour it, acme with TTF fonts) → **by track** (Containers → Security → Performance
→ Networking → Distributed compute), because you must see what landed before
analysing what didn't. Every module carries a **provenance grade** so the course
cannot over-claim: `verified` (documented Plan 9 origin), `plausible` (same idea,
independent origin), `not-P9` (commonly mis-attributed — cgroups[48] is the
standing example).

---

Internal: catalogue for `README.md` §6. Parent corpus: `../README.md`,
`../concepts.md`, `../prior-art.md`. Sources: `../sources.md`.

## Sources

[3] https://www.kernel.org/doc/html/latest/filesystems/9p.html — v9fs: Plan 9 Resource Sharing for Linux (kernel docs)
[20] https://en.wikipedia.org/wiki/Linux_namespaces — Linux namespaces - Wikipedia
[21] https://lwn.net/Articles/652468 — LWN: Filesystem mounts in user namespaces
[32] https://www.systemshardening.com/articles/linux/linux-unprivileged-namespace-restriction — Restricting Unprivileged User Namespaces (3.4x attack surface)
[48] https://en.wikipedia.org/wiki/Cgroups — cgroups - Wikipedia (origin: Google, 2006 - NOT Plan 9)
[49] https://lwn.net/Articles/774495 — LWN: [RFC] virtio-fs - shared file system for VMs (9p perf issue, mmap)
[50] https://github.com/microsoft/WSL/issues/4197 — WSL issue #4197: WSL2 /mnt filesystem (9p) much slower than WSL1
[51] https://edera.dev/stories/user-namespaces-are-not-a-security-boundary — Edera: user namespaces - 262% more kernel attack surface
[52] https://lwn.net/Articles/1060656 — LWN: 9p performance improvements for build workloads (cache=loose)
[53] https://docs.docker.com/engine/storage/drivers/overlayfs-driver — Docker docs: OverlayFS storage driver (union mount, lowerdir/upperdir)
[54] https://www.docker.com/blog/file-sharing-with-docker-desktop — Docker blog: File Sharing with Docker Desktop (bind-mount perf)
[55] https://github.com/bazelbuild/remote-apis — Bazel remote-apis (REAPI): remote caching + distributed execution
