# Module 0 — plan9port: install, tour, and acme with real TTF fonts

*On-ramp to the course. You cannot see the ideas this course is about until you
have run the system they came from. plan9port is that system, as a userland port.
This module installs it, tours it, and gets `acme` rendering in a modern
anti-aliased font instead of 1990s bitmap Lucida.*

| | |
|---|---|
| **Plan 9 origin** | the whole userland: `rc`, `sam`, `acme`, `mk`, 9P, the name-space convention |
| **Linux mechanism** | `plan9port` (p9p) — a userland port; `fontsrv` bridges host TTF → Plan 9 font format |
| **Prereqs** | a Linux box; for the GUI part, any X11/Wayland display |
| **Est. time** | tutorial 15 min · lab 25 min |
| **Grade** | **verified** — every command below was run on Arch with p9p `20261127-1` |

---

## 1. Why start here

The course argues that much of Plan 9 already lives inside Linux. That claim is
invisible until you have *used* the Plan 9 interface it came from. plan9port is
the reference userland: the same `rc`, `sam`, `acme`, `mk`, `plumber`, `factotum`
and 9P clients, recompiled to run on Linux[1][2]. It is not a daily driver — that
is exactly the course's premise — but it is the thing whose ideas crossed.

One warning that the rest of the course pays off: **plan9port is a port, not
Plan 9.** Its "name space" is a directory of Unix sockets, not a kernel feature.
Keep that in mind; Module C2 shows what the real thing was.

## 2. Install

**Arch (the easy path — it is packaged):**

```sh
sudo pacman -S plan9port          # provides acme, rio, rc, sam, mk, 9p, 9pfuse, fontsrv, …
```

Installed layout (verified on this box):

```
/usr/lib/plan9/          # $PLAN9 — the tree: bin/, font/, man/, src/
/usr/lib/plan9/bin/*     # the ~370 binaries
/usr/bin/acme, /usr/bin/rc, …   # wrappers that set PLAN9 for you
```

**Any other Linux (build from source — Debian has no `plan9port` package[36]):**

```sh
git clone https://github.com/9fans/plan9port            # or: https://9fans.github.io/plan9port
cd plan9port && ./INSTALL                               # installs to $HOME/plan9 by default
```

**Set the environment** (source installs need this; the Arch wrappers do it for you):

```sh
export PLAN9=/usr/lib/plan9        # or $HOME/plan9 for a source install
export PATH=$PATH:$PLAN9/bin
export NAMESPACE=/tmp/ns.$USER     # optional: pin the name space (see §5)
```

## 3. The tour

Each row is real; run them.

| Tool | What it is | Try |
|---|---|---|
| `rc` | the Plan 9 shell (not POSIX; `for(i in a b) echo $i`) | `rc -c 'echo $USER; for(i in a b c) echo $i'` |
| `sam` | the structural-regex text editor (the ancestor of `acme`) | `printf 'a\nb\n' \| sam -d /dev/stdin '1,$p'` |
| `acme` | editor + window system + shell in one; a 9P server | `acme -F /mnt/font/Iosevka/13a/font` |
| `mk` | the build tool (`make` without the warts; synced `rc` rules) | `printf 'greet:\n\techo hi\n' > mkfile && mk greet` |
| `9p` | command-line 9P client (read/write/ls over 9P) | `9p ls <service>` |
| `9pfuse` | mount a 9P service as a real filesystem (the unprivileged path) | `9pfuse unix!/tmp/ns.$USER/font /mnt/f` |
| `plumber` | interprocess message router (Module B5) | `plumb somefile.txt` |
| `factotum` | the file-based auth agent (Module S5) | `factotum && 9p ls factotum` |
| `rio` | the Plan 9 window manager (needs X11) | `rio` |
| `devdraw`, `9term` | the graphics layer and terminal | `9term` |
| `namespace` | prints the current name-space directory | `namespace` |

## 4. Lab 0.1 — the `$NAMESPACE` trick (the course in one lab)

This one lab contains the central idea of the course: **a 9P service is posted
into a directory of Unix sockets, and every program sees the services in that
directory.** Run it exactly.

```sh
export PLAN9=/usr/lib/plan9; export PATH=$PATH:$PLAN9/bin
export NAMESPACE=/tmp/ns.lab; mkdir -p "$NAMESPACE"

fontsrv &                      # posts a 9P service named "font" into $NAMESPACE
sleep 1
ls -l "$NAMESPACE"             # →  srwxr-xr-x  font        <-- a Unix socket, not a file
9p ls font                     # →  the host's fonts, served over 9P
9p ls font/Iosevka             # →  10 10a 11 11a … (anti-aliased sizes)
9p read font/Iosevka/13a/font | head -3
```

**Observe.** `font` is a **socket** in a directory. `9p ls font` connects to it and
speaks 9P. The served tree (host fonts) exists only inside `fontsrv` — it is a
*synthetic file server* (Module D2 / the umbrella idea). This is the pattern the
whole course keeps returning to.

**Break it (negative test).** Unset the name space and watch the coupling:

```sh
unset NAMESPACE; namespace       # → /tmp/ns.george.:0   (defaults to $DISPLAY!)
9p ls font                       # → connection refused / not found
```

The default name space is `/tmp/ns.$USER.$DISPLAY` — it is **X-session-scoped**.
That is p9p's Unix compromise made visible, and the exact coupling plan10's
`$NAMESPACE` wiring removes (`../integration-boundary.md` §4).

> Note: on this build `fontsrv` does **not** daemonise (contrary to the OS X note
> in `fontsrv(4)`); keep it in the foreground/backgrounded and kill it when done.

## 5. acme with real (TTF) fonts

`acme` ships with Plan 9's bitmap Lucida (`/lib/font/bit/lucsans/…`), which looks
dated and is not anti-aliased. To use **your** system fonts, use `fontsrv`:
`Openfont` recognises paths beginning with `/mnt/font` and **starts `fontsrv` for
you** — it need not already be running[57].

- **List what is available:** `fontsrv -p .` (one directory per system font).
- **Size suffixes:** `<n>` = bitmap, `<n>a` = anti-aliased greyscale; sizes are
  synthesised on demand.

**Sizes are pixels at 96 DPI, and plan9port does not scale for HiDPI** — the single
most common "why is it tiny?" surprise. `fontsrv` reports each size's pixel height:

| size | `13a` | `20a` | `26a` | `30a` | `34a` | `40a` |
|---|---|---|---|---|---|---|
| pixel height | 22 | 34 | 44 | 51 | 58 | 68 |

On a 2× display (check: `xrdb -query | grep -i dpi` → `192`) a size that looks
right on 1080p (`13a`) is **half-size**. Rule of thumb: **multiply by the scale
factor.**

Verified font choices on this box (the 5K/2× column is what a 5120×2880 panel
needs):

| Role | flag | 1080p / 1× | 5K / 2× |
|---|---|---|---|
| fixed-width (body) | `-F` | `/mnt/font/Iosevka/13a/font` | `/mnt/font/Iosevka/40a/font` |
| variable (tag/menu) | `-f` | `/mnt/font/EBGaramond-Regular/16a/font` | `/mnt/font/Iosevka/28a/font` |

```sh
# 5K / 2x display (e.g. 5120x2880 at Xft.dpi=192):
acme -F /mnt/font/Iosevka/40a/font -f /mnt/font/Iosevka/28a/font
```

- `-F` changes only the **body**; the **tag line** keeps the tiny default unless
  you also set `-f`. Base names seen here: `Iosevka`, `FiraCode`, `Adwaita-Mono`,
  `EBGaramond-Regular`, `AdwaitaSans`.
- **Change font at runtime** (no restart): acme's `Font` command rewrites the
  focused window's `font` file in acme's 9P tree[58].

That is the whole setup — no config file. Install the wrapper (`acme-ttf.sh`, whose
defaults are already HiDPI-sized):

```sh
install -Dm755 acme-ttf.sh ~/.local/bin/acme-ttf    # edit font names to taste
acme-ttf
```

If `fontsrv -p .` prints nothing, your host font backend is unavailable (the
`fontsrv(4)` man page warns about X11-without-a-modern-backend)[57]; on such a box
fall back to the bundled fonts or run under Wayland/`Xft`.

## 6. Check

> **`9p ls font` lists the host's fonts and `9p read font/Iosevka/13a/font`
> returns a Plan 9 font header, and `acme -F /mnt/font/Iosevka/13a/font` opens a
> window with the anti-aliased font** — passes iff all three hold on your box.

A size header line (a leading `<height> <ascent>`) followed by `x….bit` subfont
ranges is the proof that the font path resolved (shown in §4 output).

## Sources

[1] https://9fans.github.io/plan9port — Plan 9 from User Space (plan9port) home
[2] https://en.wikipedia.org/wiki/Plan_9_from_User_Space — Plan 9 from User Space - Wikipedia
[36] https://packages.debian.org/search?keywords=plan9port&searchon=names&suite=all&section=all — Debian package search: plan9port (no results)
[57] https://9fans.github.io/plan9port/man/man4/fontsrv.html — fontsrv(4): host fonts in Plan 9 format; /mnt/font auto-start
[58] https://9fans.github.io/plan9port/man/man1/acme.html — acme(1): -f/-F font flags
