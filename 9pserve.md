# 9pserve — the multiplexer that stands in for the Plan 9 kernel

*A tutorial. What `9pserve` is, why it exists at all, and how to see it working
on this box. `9pserve` is the least glamorous and most load-bearing piece of the
Plan 9 → Unix port: it is the reason a user-space file server on Linux can look
like a real mounted service.*

| | |
|---|---|
| **Plan 9 origin** | the kernel's 9P multiplexer: `mount`/`srv` post a user-level file server, the kernel serialises many clients onto one conversation[1] |
| **Linux mechanism** | `9pserve(4)` — a user-space program that does that kernel job, announcing a Unix socket and proxying it |
| **Prereqs** | `plan9port` installed (`9pserve` is at `$PLAN9/bin/9pserve`) |
| **Est. time** | tutorial 15 min · lab 20 min |

---

## 1. The one-sentence version

**`9pserve` announces a 9P service on an address and multiplexes every client
that connects into a single 9P conversation with one server.** It is the glue
between "a program that speaks 9P on its stdin/stdout" and "many clients that
want to talk to it over a socket."

## 2. Why it exists — the job the kernel used to do

In Plan 9, when a user-level file server wants to be *used*, it does one of two
things:

- **mounts itself** into the current name space (`mount(2)`), or
- **posts itself** in `/srv` (`srv(3)`),

and that is the end of its concerns. The *kernel* then takes over the hard part:
it accepts the many processes that will open files in the mounted tree, keeps
their 9P messages in order, and — critically — when a process dies or hangs up,
it **flushes that process's outstanding transactions and clunks its file
identifiers (fids)**, so the server never has to clean up after a crashed client.

On Unix none of that exists for an arbitrary user-space 9P server. There is no
kernel path that says "here is a pipe speaking 9P, publish it and multiplex it."
So plan9port provides a *user-space* stand-in for the kernel's role, and that
stand-in is `9pserve`. Its own man page says it plainly:

> On Unix, 9pserve takes the place of the Plan 9 kernel, multiplexing clients
> onto a single server conversation and cleaning up after clients when they hang
> up unexpectedly.[1]

That is the whole reason the program exists: **a file server written once, on a
pipe, becomes a many-client network service with correct disconnect handling,
for free.**

## 3. What it actually does, mechanically

`9pserve addr` performs four jobs:

1. **Announce.** Claim the address `addr` and listen there. The address is a
   dial string, e.g. `unix!/tmp/ns.george/acme` (a Unix-domain socket) or
   `tcp!host!port`.
2. **Accept many, serialise to one.** Each client that connects gets its own
   9P stream, but all of them are folded into a **single conversation** with the
   server. The server on the other end only ever sees one client at a time, in
   order — it never has to be concurrency-safe.
3. **Relay.** It reads/writes 9P messages on its **standard input/output**,
   which is where the server lives. The socket side fans out to clients.
4. **Clean up on disconnect.** When a client hangs up, `9pserve` flushes any
   outstanding 9P transactions and clunks that client's fids — the kernel job
   from §2.

Two interface details that surprise people:

- The server is on **stdin/stdout**, not on a socket. `9pserve` is normally
  started by the *server*, with a pipe wired to fds 0 and 1 (see §5).
- The man page lists options `[-lnv] [-A aname afid] [-c addr] [-M msize]`, but
  the callers pass `-u` as well. `-u` is accepted by the program (`isunix++`) and
  marks the address as a Unix socket; in current plan9port the `unix!` **prefix
  on the address** is what actually selects the transport, so `-u` is now
  belt-and-braces. Worth knowing so the flag doesn't look like a typo.

## 4. How acme uses it (the live example)

You have been talking to `9pserve` all session without knowing it. acme's file
interface is a 9P service, and acme does **not** mount it into the kernel — it
posts it through `9pserve`. In `src/cmd/acme/fsys.c`:

```c
int p[2];
pipe(p);                                   /* p[0] read, p[1] write */
post9pservice(p[0], "acme", mtpt);         /* publish as a service */
sfd = p[1];                                /* acme speaks 9P on the other end */
```

`post9pservice` (in `src/lib9/post9p.c`) does the work. Stripped down:

```c
addr = smprint("unix!%s/%s", getns(), name);   /* getns() reads $NAMESPACE */
pid = fork();
if(pid == 0){
    dup(fd, 0); dup(fd, 1);                    /* the pipe becomes 9pserve's stdio */
    execlp("9pserve", "9pserve", "-u", addr, nil);
}
```

So: acme creates a **pipe**, hands the read end to a child `9pserve` as its
stdin/stdout, keeps the write end, and speaks 9P down it. `9pserve` publishes
`unix!$NAMESPACE/acme` and fans clients in. That is exactly the process on this
box:

```
$ ps -o pid,args -C 9pserve
  PID COMMAND
1838533 9pserve -u unix!/tmp/ns.george/acme
```

And `lsof` shows both halves of its job — the **listening** socket and the
connected client stream:

```
$ lsof -U | grep ns.george/acme
9pserve  1838533  george  3u  unix ... /tmp/ns.george/acme  (LISTEN)
9pserve  1838533  george  7u  unix ... /tmp/ns.george/acme  (CONNECTED)
```

`fd 0` and `fd 1` of that process are the pipe back to acme; `fd 3` is the
listening socket; `fd 7` is a client's connection. One server (acme), many
clients, one multiplexer.

## 5. The options

| Option | Meaning |
|---|---|
| `-u` | address is a Unix socket (accepted; the `unix!` prefix is what really selects it now) |
| `-n` | no authentication: answer `Tauth` with an error |
| `-l` | write a debugging log to `addr.log` |
| `-v` | verbose (repeatable) |
| `-c addr` | multiplex into a connection to a *remote* server at `addr` instead of stdin/stdout (proxy mode) |
| `-A aname afid` | rewrite every attach to use `aname`/`afid` (implements `srv(4)`'s `-a`); requires `-M` |
| `-M msize` | skip the initial `Tversion`; assume 9P2000 with message size `msize` |

## 6. Lab — watch it multiplex

**Goal:** see one `9pserve`, serving two independent clients, and watch a
disconnect be handled cleanly.

**1. Confirm the service and its multiplexer:**

```sh
ls -l "$NAMESPACE/acme"          # the Unix socket 9pserve is listening on
ps -o pid,args -C 9pserve        # the process, with its -u unix!... address
lsof -U | grep acme              # LISTEN fd + CONNECTED client fds
```

**2. Open two clients at once** (two shells, or two background jobs):

```sh
9p -a "unix!$NAMESPACE/acme" read index &
9p -a "unix!$NAMESPACE/acme" read index &
wait
```

Both clients talk to acme through the *same* `9pserve` conversation. acme never
saw two clients.

**3. Prove the disconnect cleanup.** Start a client that opens a window and then
dies without clunking its fids, and confirm the service stays healthy:

```sh
( printf 'x\n' | 9p -a "unix!$NAMESPACE/acme" write new/body ) & kill %1
9p -a "unix!$NAMESPACE/acme" read index    # still works: 9pserve cleaned up
```

**Observe:** the service keeps serving after a client is killed mid-transaction.
That is the kernel job from §2 being done in user space.

**Break it (negative test):** point a client at an address where *nothing* is
announced, and read the exact failure:

```sh
9p -a "unix!$NAMESPACE/nosuchservice" read index
# expect: a dial/connect error — there is no 9pserve listening there
```

The lesson: `9pserve` is not magic and not ambient. A 9P service exists **only
because some process announced it**. No announcement, no service.

## 7. Check

> **`9pserve` is the user-space reimplementation of the Plan 9 kernel's 9P
> multiplexing** — passes iff you can (a) name the acme process as
> `9pserve -u unix!$NAMESPACE/acme` on this box, and (b) show two simultaneous
> clients served by that one process via `lsof`.

## Sources

[1] `9pserve(4)` — `$PLAN9/man/man4/9pserve.4` (plan9port): "takes the place of
the Plan 9 kernel, multiplexing clients onto a single server conversation".
[2] `post9pservice(3)` — `$PLAN9/man/man3/post9pservice.3`: invokes `9pserve(4)`
to post a service; mounts via `9pfuse(4)` if `mtpt` is given.
[3] Source: `$PLAN9/src/cmd/9pserve.c` (options, announce, relay);
`$PLAN9/src/lib9/post9p.c` (`post9pservice`); `$PLAN9/src/cmd/acme/fsys.c`
(`fsysinit`, the pipe + post).
[4] `intro(4)` — the 9P protocol and name space.
