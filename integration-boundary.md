# plan10 is a layer on top of plan9port (and the 9P stack)

*Decision doc extending `README.md`, revised after the call that plan10 "has
plan9port and some other bits as a prereq — it is a layer on top." That is the
right model, and it supersedes the earlier "ship zero userland / optional
companion" stance below in §1. Verdict: **plan9port and the 9P stack are declared
prerequisites; plan10 is the integration layer above them. Depend on them; do not
fork, vendor, or link them.***

---

## 1. The correction

An earlier draft of this doc argued plan10 should ship **no** Plan 9 userland and
treat plan9port as an optional, separately-installed recommendation. That was
wrong on the *distribution* axis, for a simple reason the prerequisite model gets
right:

> A **declared dependency** is reproducible; a **recommendation in a doc** is not.
> If plan10 is a layer, the thing it is a layer *on* must be a name the package
> manager can resolve — `depends=(plan9port …)` — not a sentence telling the user
> to go install something.

Nothing in the Glendix cautionary tale[12][13] argues against depending on
plan9port: Glendix died doing **kernel** work, not from a package dependency. So
the correction stands. Two axes, and the earlier draft only got one right:

| Axis | Question | Call |
|---|---|---|
| **Composition** | Is the base (plan9port + 9P stack) a prerequisite of the plan10 layer? | **Yes — declared dependency.** |
| **Implementation** | Does plan10's own code *link* plan9port (`lib9`) or bind its build? | **No — orthogonal.** |
| **Interface** | Does plan10 talk to plan9port and to other 9P servers? | **Yes — via 9P only.** |

The pair that matters: **depend on it, don't link it.** Depending is the layer
model; linking is the coupling that made the earlier draft reach for
"orthogonal".

---

## 2. What the prerequisite actually is

plan9port is not one thing. Its own `intro(4)`[37] describes a suite of **9P
clients, servers, and a socket-directory convention**:

- **Reusable services** (what plan10 builds on): `factotum`, `plumber`, the
  `9p`/`9pfuse` clients, `post9pservice`/`9pserve`[38][40].
- **User-facing apps**: `rc`, `sam`, `acme`, `rio`, `mk`[1].
- **The pseudo-namespace convention**: a directory of Unix sockets, default
  `/tmp/ns.$USER.$DISPLAY`, overridable with `$NAMESPACE`[37] — a *client-side*
  convention, not a kernel namespace.

So the prerequisite set for the plan10 layer is:

| Prerequisite | Provides | Why plan10 needs it |
|---|---|---|
| **plan9port** | `rc acme sam mk plumber factotum`, `9p`/`9pfuse`, `$NAMESPACE` | the Plan 9 tool surface + the 9P clients/servers plan10 composes |
| **v9fs** / **diod** / **9mount** | kernel 9P client + a server + mount safety[3][4][6] | the transport |
| **FUSE** (`9pfuse`) | unprivileged 9P mount path[39] | the only unprivileged way to mount 9P (v9fs lacks `FS_USERNS_MOUNT`[21]) |
| **unshare/bwrap**, **overlayfs** | user/mount namespaces, unions[30] | the namespace primitives plan10 shapes |

And the one thing the prerequisite **cannot** provide — because Unix has no kernel
support for it[37] — is what plan10 exists to add: per-process namespaces,
unprivileged `bind`, `rfork`.

---

## 3. The layer, drawn

```
   plan10 — the layer                nsrun · netsrv(/net) · srvfs(/srv) · plumbing/factotum wiring · $NAMESPACE
                                     ──────────────────────────────────────────────────────────────────────────
   prerequisites (declared deps)     plan9port · 9base   |   v9fs · diod · 9mount · 9pfuse   |   FUSE · bwrap
                                     ──────────────────────────────────────────────────────────────────────────
   base                              Arch Linux — mount/pid/net/user ns · FUSE · overlayfs · v9fs
```

- **plan10 (layer):** `nsrun` (unshare + overlay), `netsrv` (`/net`), `srvfs`
  (`/srv`), and the wiring that points plan9port's tools at a plan10-managed
  `$NAMESPACE`.
- **Prerequisites:** installed packages, declared as dependencies of the `plan10`
  metapackage. **Not** forked, **not** vendored.
- **Base:** Arch[9][10] with the standard kernel namespaces/FUSE/overlayfs.

---

## 4. The seam stays 9P — that part is unchanged

- **plan9port's servers are ordinary 9P servers** at Unix-socket paths[37][40];
  plan10 connects to *any* 9P server the same way, no special-casing.
- **`$NAMESPACE` is the control hook.** plan10 points it at a plan10-managed
  directory, which both drives the tool suite and **removes plan9port's
  `$DISPLAY` session-coupling**[37] (wrong for a headless DevOps/lab box).
- **Version-negotiate.** plan9port's clients speak the **9P2000** family[39][41];
  v9fs/diod centre on **9P2000.L**[3][4]. plan10's servers negotiate both (or
  expose FUSE mounts).

---

## 5. Why the code stays orthogonal (the one surviving constraint)

The prerequisite model is about **composition**; this is about **coupling**:

1. **Wrong layer for `lib9`.** plan10's daemons use `unshare(2)`, `clone(2)`, FUSE
   and a standalone 9P library[33], not p9p. Linking lib9 drags in p9p's own
   libc-compatibility layer + build system, which exists to compile *Plan 9 source
   unchanged*[37][38] — irrelevant to new Linux-native daemons.
2. **Don't fork.** A fork of plan9port is exactly the maintenance burden that
   killed Glendix and Harvey[12][16]. Depend on upstream; never carry a patched copy.
3. **Don't vendor the toolset either.** Arch's `plan9port` and `9base` **conflict
   and both provide `plan9`**[9][10]; a plan10 that bundled one could not also let
   the user install the other (`frontbase`, Edwood, …). Declaring a dependency
   (rather than shipping a copy) keeps that choice with the user.

---

## 6. Verdict

- **plan9port + the 9P stack are prerequisites** of plan10 — declared
  dependencies of the metapackage.
- **plan10 is the layer on top**: nsrun, `/net`, `/srv`, and the `$NAMESPACE`
  wiring.
- **plan10's own code does not link `lib9`, fork, or vendor plan9port.**
- **The contract is 9P over Unix sockets (version-negotiated) + `$NAMESPACE`.**

---

Internal: supersedes the "optional companion" framing in the first draft;
extends `README.md` §2 and §6. See `prior-art.md` §A and `concepts.md`.

## Sources

[1] https://9fans.github.io/plan9port — Plan 9 from User Space (plan9port) home
[3] https://www.kernel.org/doc/html/latest/filesystems/9p.html — v9fs: Plan 9 Resource Sharing for Linux (kernel docs)
[4] https://github.com/chaos/diod — diod: Distributed I/O Daemon, 9P file server
[6] https://packages.debian.org/sid/9mount — Debian package: 9mount (sid)
[9] https://archlinux.org/packages/extra/x86_64/plan9port — Arch package: plan9port (extra)
[10] https://archlinux.org/packages/extra/x86_64/9base — Arch package: 9base (extra)
[12] https://www.glendix.org — Glendix: Bringing the beauty of Plan 9 to Linux
[13] https://www.glendix.org/docs/quickstart — Glendix quickstart (kernel patch 2.6.31.6)
[16] https://harvey-os.github.io — Harvey OS (retired 2023)
[21] https://lwn.net/Articles/652468 — LWN: Filesystem mounts in user namespaces
[30] https://wiki.archlinux.org/title/Bubblewrap — ArchWiki: Bubblewrap
[33] https://github.com/pfpacket/rust-9p — pfpacket/rust-9p (Tokio 9P2000.L library)
[37] https://9fans.github.io/plan9port/man/man4/intro.html — intro(4) - Plan 9 from User Space: name space = dir of unix sockets
[38] https://9fans.github.io/plan9port/man/man3/post9pservice.html — post9pservice(3) - Plan 9 from User Space
[39] https://9fans.github.io/plan9port/man/man4/9pfuse.html — 9pfuse(4) - Plan 9 from User Space
[40] https://9fans.github.io/plan9port/man/man4/9pserve.html — 9pserve(4) - Plan 9 from User Space
[41] https://9fans.github.io/plan9port/man/man1/9p.html — 9p(1) - Plan 9 from User Space
