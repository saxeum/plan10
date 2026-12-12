# FUSE and 9pfuse — a filesystem (and a 9P client) in user space

*A tutorial. What FUSE is, why it lets an ordinary program be a filesystem, and
how `9pfuse` turns any 9P service into a mounted directory without root. This is
the third leg of the same story: `9p.md` is the protocol, `9pserve.md` is the
multiplexer, and this is the mount.*

| | |
|---|---|
| **Plan 9 origin** | "everything is a file" — a file server is mounted into a name space; on Linux the *user-space* way to carry that idea is FUSE[1] |
| **Linux mechanism** | the `fuse` kernel module + `/dev/fuse`; the `fusermount` setuid helper; `9pfuse` as the 9P↔FUSE translator[2] |
| **Prereqs** | `plan9port`; the `fuse` kernel module; `fusermount` on `$PATH` |
| **Est. time** | tutorial 15 min · lab 20 min |

---

## 1. The one-sentence versions

- **FUSE is a mechanism that lets an ordinary user program implement a
  filesystem.** The kernel forwards file operations to that program instead of
  handling them itself.
- **`9pfuse` is a FUSE filesystem whose user program is a 9P client** — so it
  makes a 9P service look like an ordinary mounted directory.

## 2. Why FUSE exists

Normally a filesystem lives in the **kernel**: to add one you write kernel code
or at least a loadable module, and typically you need root to mount it. FUSE
breaks both rules. It is a small kernel component with one job: *hand the file
operations to a user process.* Mechanically[3]:

- the kernel side is the **`fuse` module** — on this box it is builtin, shows as
  `nodev fuse` in `/proc/filesystems`, and exposes one device, **`/dev/fuse`**;
- any user process may open `/dev/fuse`; the kernel then forwards operations
  (lookup, open, read, write, stat, …) to it as **FUSE protocol messages**;
- the process answers them; the result is an ordinary-looking mount,
  `/dev/fuse on /mnt type fuse (rw,nosuid,nodev,…)`;
- the **`fusermount` / `fusermount3`** setuid helper performs the actual attach
  (and detach) so the mounting user need not have `mount(2)` privilege.

The point: **you can mount a filesystem you wrote as an unprivileged program.**
No kernel builds, no reboot, no root.

## 3. Why this matters for carrying Plan 9 to Linux

"Everything is a file" is only useful if you can *put services into the file
tree*. On Plan 9 the kernel does that (mount / `/srv`). On Linux the portable,
unprivileged way to do it is FUSE. It is already doing Plan 9's work on this
machine — these were mounted at lecture time:

```
gvfsd-fuse on /run/user/1000/gvfs   type fuse.gvfsd-fuse    # GNOME
portal      on /run/user/1000/doc   type fuse.portal        # xdg portals
/dev/fuse   on /tmp/fontmnt         type fuse                # p9p fontsrv
```

That last one is `fontsrv`, the p9p font server (see the plan9port module): it
publishes host TTF fonts as a 9P tree and is mounted through FUSE.

## 4. 9pfuse — a translator between two protocols

`9pfuse` is a **protocol translator**. On the left it is a filesystem to the
kernel; on the right it is a **9P client**[2]:

```
   Unix tools (ls, cat, vim…)
        │  normal file calls
        ▼
   ┌──────────┐   FUSE protocol    ┌──────────┐    9P     ┌──────────┐
   │  kernel   │ ←───────────────→ │  9pfuse  │ ←──────→  │  9P      │
   │  (VFS)    │    /dev/fuse      │  (user)  │  socket   │  server  │
   └──────────┘                    └──────────┘           └──────────┘
```

The man page states it plainly: *"9pfuse mounts the 9P service running at addr
onto mtpt using the FUSE user-level file system driver… translating the requests
into 9P."* Every FUSE operation becomes a 9P transaction: lookup→`Twalk`,
open→`Topen`, read→`Tread`, stat→`Tstat`, close→`Tclunk` (see `9p.md`).

A detail worth knowing: `9pfuse` **does not link `libfuse`**. `ldd` shows only
libc/libm/libresolv, and its strings include `exec fusermount`. p9p implements
the kernel FUSE wire protocol itself and only execs `fusermount` to do the mount.

**Usage**[2]:

```sh
9pfuse [ -D ] [ -a aname ] [ -A t ] addr mtpt
#   addr : dial string, e.g. "unix!$NAMESPACE/acme"
#   -D   : print every FUSE and 9P message to stderr   (the trace tool)
#   -a   : aname (attach name)
#   -A t : attribute-cache timeout in seconds (default 1.0)
```

So instead of `9p -a unix!$NAMESPACE/acme read index`, you mount it once and use
ordinary tools:

```sh
9pfuse "unix!$NAMESPACE/acme" /tmp/acme
ls /tmp/acme            # a directory
cat /tmp/acme/index     # a file
cat /tmp/acme/$winid/tag
```

## 5. FUSE vs v9fs — the two ways Linux sees 9P

Linux has *two* 9P clients. They are not the same thing:

| | **v9fs** (kernel) | **9pfuse** (FUSE) |
|---|---|---|
| Where it runs | kernel module `9p.ko` | user program |
| Privilege to mount | needs `mount(2)` rights | **none** (setuid `fusermount`) |
| Protocol | `9P2000.L` (Unix semantics) | `9P2000` (p9p) |
| Present here | module not loaded | ✅ works now |
| Performance | faster (no context switches) | slower |
| Mindset | kernel knows 9P | 9P stays a user-level convention |

**This is plan10's central crack, made concrete.** The *kernel* 9P client (v9fs)
is the "proper" mount, but it **lacks `FS_USERNS_MOUNT`** — it cannot mount
inside an unprivileged user namespace. FUSE **can**, because mounting is
delegated to an unprivileged helper. So `9pfuse` is the universal fallback:
*any* user can turn *any* 9P service into a mounted tree — exactly the
"mount without privilege" property the whole project rests on.

## 6. Lab — mount a live 9P service, no root

**Goal:** turn acme's 9P service into a directory, then read it with normal tools.

```sh
mkdir /tmp/acme
9pfuse "unix!$NAMESPACE/acme" /tmp/acme    # no sudo
ls /tmp/acme
cat /tmp/acme/index
stat /tmp/acme                              # it is just a directory
```

**Observe:** `ls /tmp/acme` lists acme's files (`1 2 … acme cons … new`);
`cat /tmp/acme/index` prints the window table. A transient 9P service is now a
mounted directory, and you never had root.

**See the translation** — print both protocols at once:

```sh
9pfuse -D "unix!$NAMESPACE/acme" /tmp/acme 2>/tmp/fuse.log &
sleep 1; ls /tmp/acme >/dev/null; cat /tmp/acme/index >/dev/null
head -20 /tmp/fuse.log
```

Each line shows a FUSE request and the 9P message it became (`Tversion`,
`Tattach`, `Twalk`, `Topen`, `Tread`, …).

**Tear down:**

```sh
fusermount -u /tmp/acme
```

**Break it (negative test) — the defining FUSE failure mode.** Kill the server
process *without* unmounting, then use the mount:

```sh
9pfuse "unix!$NAMESPACE/acme" /tmp/acme
pkill -f '9pfuse.*acme'      # simulate the daemon dying
ls /tmp/acme
# expect: "Transport endpoint is not connected" — a STALE mount
fusermount -u /tmp/acme      # clears it (may need: fusermount3 -u)
```

The lesson: **a FUSE mount outlives its user program.** There is no kernel
filesystem behind it — only your process. If the process is gone, the mountpoint
is a dead handle. (There was exactly such a stale `/tmp/fontmnt` on this box.)

## 7. Check

> **FUSE lets an unprivileged user program be a filesystem, and `9pfuse` is a
> user program that speaks 9P on one side and FUSE on the other** — passes iff
> you can (a) mount a 9P service with `9pfuse` and read it as a directory with no
> root, and (b) reproduce the "Transport endpoint is not connected" stale-mount
> error by killing the daemon.

## 8. Gotchas

- **Stale mounts are the norm, not a bug.** If the user program dies, the mount
  stays and every access returns *Transport endpoint is not connected*. Fix:
  `fusermount -u` (or `fusermount3 -u`), then remount.
- **The process must live.** `9pfuse` forks into the background to serve; kill it
  and the mount goes stale immediately.
- **FUSE is a translation, not the service.** An operation that succeeds on the
  raw 9P socket can fail through FUSE (e.g. the write-mode differences we hit
  writing `new/body`) — the FUSE client and the native 9P session are granted
  different modes.
- **`-D` is the debugger.** It prints both sides; use it before assuming the
  server is at fault.
- **Setuid helper required.** `fusermount` must be on `$PATH`; without it,
  `9pfuse` cannot attach the mount.

## Sources

[1] `intro(9P)` — `$PLAN9/man/man9/0intro.9p` (servers, clients, file trees).
[2] `9pfuse(4)` — `$PLAN9/man/man4/9pfuse.4` ("mount 9P service via FUSE").
[3] FUSE kernel interface — `Documentation/filesystems/fuse`; `/dev/fuse`;
`fusermount`/`fusermount3` setuid helper.
[4] `9p.md`, `9pserve.md` — the protocol and the multiplexer (this course).
[5] `9pclient(3)`, `plumb(4)` — `nsmount`/dial and a synthetic 9P server.
