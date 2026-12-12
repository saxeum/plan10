# Course: the Plan 9 ideas hiding in Linux (and the ones that never crossed)

*Scope and plan for Phase 1 of plan10. **Phase 1 builds nothing.** It documents an
educational gap — the systems ideas Linux inherited from Plan 9 that engineers use
daily without knowing where they came from or how to exploit them, and the Plan 9
ideas that never crossed, and why.*

Status: **plan** — this file scopes the course; `syllabus.md` lists the modules.

---

## 1. The gap

1. **Plan 9 and plan9port are not viable daily drivers** for professional
   DevOps work, so an engineer cannot simply "go learn Plan 9."
2. **A large part of Plan 9 already shipped inside Linux** — bind mounts, mount
   namespaces, union/overlay filesystems, user namespaces, `/proc`, 9P/v9fs.
   Engineers use these every day (every `docker run`, every pod, every rootless
   container) **without knowing their provenance**.
3. **A second set of ideas never crossed** — `/net` as files, the plumber,
   factotum, `/srv`, unprivileged `bind`, `rfork`, the CPU-server model — and few
   can say *why*, though the reasons instruct anyone designing systems.

## 2. What Phase 1 is — and is not

- **Is:** tutorials + hands-on labs teaching the Plan 9 → Linux lineage, the
  mechanism behind each idea, and what it means for real systems work.
- **Is not:** building plan10. **No daemon, package, image or distro is produced
  in Phase 1.** Every artefact is a **document or a lab the learner runs** on a
  stock Linux box. The plan10 overlay is Phase 2 (`../README.md` §Phases).

The gap is closed by teaching, and teaching is cheaper than code.

## 3. Focus — five threads

Everything is filtered through the five things that matter to a modern platform/
DevOps engineer. Each thread appears twice: what **landed** in Linux, and what
**never crossed** (and why).

| Thread | Landed in Linux (build it by hand) | Never crossed (and why) |
|---|---|---|
| **Containers** | bind mounts, namespaces, overlayfs image layers, user namespaces/rootless | per-process namespaces as the *default* model |
| **Security** | namespaces as isolation (and *not* a security boundary), user-name-space attack surface, mount gating | Plan 9's no-root / capability model; one auth agent (factotum) |
| **Performance** | the cost of "everything is a file" (ioctl/`mmap`/`io_uring`), overlayfs copy-up, 9P overhead vs virtiofs | `/net` as files (sockets won on speed) |
| **Networking** | 9P in the wild (QEMU virtio-9p, WSL2, Docker Desktop, Kata), v9fs mounts, namespace import over the wire | `/net` network-as-files; Plan 9's file-based auth |
| **Distributed compute** | content-addressed stores (OCI layers, git, ZFS, Bazel REAPI); remote execution in spirit | Plan 9's CPU / file / auth server triad and the `cpu` command; distributed namespaces |

## 4. Audience

Practising systems / platform / DevOps engineers. Assumed: shell, systemd,
containers *as a user*, basic namespaces. Not assumed: Plan 9 knowledge, kernel
internals, or C.

## 5. Learning outcomes (falsifiable)

By the end a learner can:

- **Containers:** build a minimal container by hand (namespaces + bind mounts +
  `pivot_root` + cgroup) with no Docker, and map every step to its Plan 9 ancestor.
- **Security:** explain *why* a container is not a security boundary, and why
  unprivileged user namespaces expand kernel attack surface yet are how rootless
  containers work — the actual trade-off, sourced, not the slogan.
- **Performance:** measure, not guess — 9P vs virtiofs vs a native bind; overlayfs
  copy-up cost; why `ioctl`/`mmap`/`io_uring` exist despite "everything is a file".
- **Networking:** mount a 9P filesystem across a boundary (VM or host) and reason
  about when a file protocol beats a socket API and when it loses.
- **Distributed compute:** state what Plan 9's CPU-server model did, name the
  modern systems that reassembled it (remote execution, CAS build caches,
  devcontainers), and say what is genuinely different.

Each outcome is shown by a lab whose result is observable and checkable.

## 6. Course shape

Every module is one unit of the same shape (template: `_templates/module.md`):

```
  TUTORIAL   the idea, its Plan 9 origin, the Linux mechanism (short prose)
  LAB        a runnable exercise on a stock box; the learner produces an artefact
  CHECK      a falsifiable assertion the lab satisfies or doesn't
  WHY IT MATTERS   the concrete consequence (security / perf / container / net / distributed)
  SOURCES    primary refs (kernel docs, man pages, Bell Labs papers)
```

Modules are tagged **landed** (constructive: rebuild the mechanism by hand) or
**never crossed** (analytical: meet the Plan 9 design, the closest Linux analogue,
and the reason for the gap). **Module 0 — `modules/00-plan9port-tour.md`** — is the
on-ramp: install `plan9port`, tour the userland, and get `acme` rendering in a host
TTF font (`fontsrv`). It precedes the tracks. Five tracks — containers, security,
performance, networking, distributed compute — 21 modules, numbered `<T>n` by
track, plus a capstone. See `syllabus.md`.

## 7. How the tutorials and labs get made (AI-assisted, human-checked)

Phase 1 is explicitly **AI-generated content**, under constraints:

- **Every lab is runnable and self-checking.** The valuable AI output is the
  *falsifiable* artefact — a lab whose `CHECK` passes or fails on a real box — not
  prose. "Here's roughly how namespaces work" is worth little; "run this, observe
  X, then drop `CLONE_NEWNS` and watch it fail" is the product.
- **Primary sources only.** Every mechanism claim traces to kernel docs, a man page,
  or a Bell Labs paper, cited in the module's `SOURCES`.
- **Negative tests first-class** — remove the flag / drop the capability / unmount
  the layer and observe the specific failure.
- **Human review is the gate.** No module enters the syllabus until a human has run
  its lab end-to-end on a clean VM.

## 8. Non-goals

- Teaching Plan 9 as an admin system (it isn't a daily driver).
- Reimplementing Plan 9 tools (Phase 2, if ever).
- Kernel hacking — everything runs in userspace on a stock kernel.
- A generic containers-101 — the audience already knows containers as users; this
  course shows the machinery and its provenance.

## 9. Success criteria

- The capstone lab runs end-to-end on a clean Arch/Debian VM with no Docker.
- Every `CHECK` is objective; every **never crossed** module names a specific,
  sourced reason its idea didn't cross.
- A working engineer who finishes the Containers track can explain a container's
  isolation and its *limits* from first principles — provenance no longer invisible.

## 10. Open questions (decide before authoring)

1. **Lab harness** — plain shell on a VM, or a container/VM harness? (Recommend:
   plain shell on a VM; a container harness would defeat the "no Docker" premise.)
2. **Also-came-from-Plan-9 correctness guard** — the course must *not* over-claim
   (e.g. **cgroups are a Google 2006 invention, not Plan 9**[48]). Recommend a
   per-module "provenance grade": verified / plausible / not-Plan 9.
3. **Ordering** — by thread (recommended) or landed-then-never-crossed across all
   threads?
4. **Publishing** — Markdown in-repo, rendered via `../md2pdf.sh` (recommend both).

---

Internal: this is Phase 1 of `../README.md`; it has no build output. Phase 2 (the
`plan10` overlay) is in `../README.md` §Phases and §7 and `../integration-boundary.md`.
Module catalogue: `syllabus.md`. Sources: `../sources.md`.

## Sources

[48] https://en.wikipedia.org/wiki/Cgroups — cgroups - Wikipedia (origin: Google, 2006 - NOT Plan 9)
