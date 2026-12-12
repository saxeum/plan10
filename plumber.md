# The plumber — a message switchboard you program with rules

*A tutorial. How the Plan 9 plumber works: messages, the file server, and the
rule language — using "middle-click a PDF to open it" as the worked example. The
plumber is the same species as `acme`: a user-level 9P file server, posted by
`9pserve`.*

| | |
|---|---|
| **Plan 9 origin** | the plumber (`plumber(4)`, `plumb(7)`) — one daemon that rewrites and dispatches messages between programs[1][2] |
| **Linux mechanism** | p9p `plumber`, posted via `9pserve` as `plumb` in `$NAMESPACE`[3] |
| **Prereqs** | `plan9port`; a rule file at `$HOME/lib/plumbing`; the plumber running[3] |
| **Est. time** | tutorial 20 min · lab 20 min |

---

## 1. The one-sentence version

**The plumber is a file server that receives messages, examines and rewrites them
against a rule file, and dispatches them to other programs** — a programmable
switchboard, so a click on a word can mean "open that file," "send that address
to my mail client," or "show that image."

## 2. Why it exists, and how it fits beside acme

Every program used to re-implement "figure out what the user pointed at and do the
right thing." The plumber centralises that: **one** daemon holds the `file→editor`,
`url→browser`, `pdf→viewer` knowledge, and every program just hands it a string.

It is built exactly like `acme`: a **user-level 9P file server**[1][3]:

- its services are **posted via `9pserve` as `plumb`** — a Unix socket at
  `$NAMESPACE/plumb` (verify: `ls -la $NAMESPACE/plumb`);
- it exposes **two fixed files**, `plumb/send` and `plumb/rules`, **plus one output
  port per destination named in the rules**;
- programs **write messages to `send`** and **read them from a port**.

So on this box the two long-lived daemons are the same shape:

```
   acme   › 9pserve › socket $NAMESPACE/acme      (windows as files)
   plumb  › 9pserve › socket $NAMESPACE/plumb     (messages as files)
```

## 3. What a message looks like

A plumb message is textual, one field per line[2]:

```
src      application/service generating the message
dst      destination port (usually empty)
wdir     working directory (used if data names a file)
type     form of the data, e.g. text
attr     name=value pairs, space separated, e.g. click=12
ndata    number of bytes of data
data     the data itself (the only field that may contain newlines)
```

All fields are optional (a missing one is an empty line); `ndata` must be exact.
A click in an editor adds `attr=click=N` — the offset of the mouse point inside
`data` — which is how the plumber knows *what part* of a line the user meant.

## 4. The rule language

The rule file (default **`$HOME/lib/plumbing`**) is a sequence of **rule sets**
separated by blank lines[2]. Each rule set is one or more **patterns** plus one or
more **actions**, every line in the form:

```
object   verb   arguments
```

**Patterns** check/rewrite message fields (`object` is a field name, or `arg`):

| object | verb | meaning |
|---|---|---|
| `data` | `matches` | regex the data must match (see the click note) |
| `arg` | `isfile` | the argument must name an existing file → sets `$file` |
| `arg` | `isdir` | …an existing directory → sets `$dir` |
| `src`/`dst`/`type` | `is` | exact string match |
| `attr` | `add` / `delete` | append/remove attributes (always succeed) |
| `data`/`src`/… | `set` | rewrite a field (always succeeds) |

**Actions** always have object `plumb` and one of three verbs:

| verb | effect |
|---|---|
| `plumb to PORT` | send the message to `PORT`; if the message already has a `dst`, it must match this port or the rule set is skipped |
| `plumb client CMD` | if no one has `PORT` open, run `CMD` **and hold the message** for when the port opens |
| `plumb start CMD` | like `client`, but **discard** the message (fire-and-forget) |

**Control flow**[2]:

- Rule sets are tried **in order**; the **first** set whose patterns *all* match
  wins, and the rest are ignored.
- Patterns within a set are evaluated **in sequence**; the first failure fails the
  set. Rewriting verbs (`add`) are permanent, so put them **last** in a set.
- **Variables**: rc-style assignments sit *between* rule sets (`editor = acme`).
  After a `matches`, `$0` is the whole match and `$1`, `$2`… the parenthesised
  groups; after `isfile`, `$file` is the resolved path. There are also `$data`,
  `$dir`, `$src`, `$dst`, `$type`, `$attr`.
- **`include file`** splices in another file (looked up relative to the plumber,
  then `$PLAN9/plumb`), exactly like C's `#include`.

## 5. The worked example: click a PDF, open it

Here is the active PDF rule (read it live with `9p -a "$NAMESPACE/plumb" read rules`):

```
type	is	text
data	matches	'[a-zA-Z0-9_\-./@]+'
data	matches	'([a-zA-Z0-9_\-./@]+)\.[Pp][Dd][Ff]'
arg	isfile	$0
plumb	to	pdf
plumb	start	evince $file
```

Read it line by line:

1. **`type is text`** — only textual messages. (A message with `type=image` skips
   this set.)
2. **`data matches '[a-zA-Z0-9_\-./@]+'`** — with a `click` attribute present, this
   extracts the **longest run of filename characters around the click** — the
   candidate word.
3. **`data matches '…\.[Pp][Dd][Ff]'`** — the second pattern *narrows* that
   candidate to ones ending in `.pdf`. Two patterns, not one: a lone
   `…\.pdf` would misread `horse.pdfx`… and, as `plumb(7)` warns, a single
   `…\.jpe?g|…` could read `horse.gift` as `horse.gif`[2]. `[Pp][Dd][Ff]` accepts
   any case.
4. **`arg isfile $0`** — the candidate must **name a real file**. This is what
   stops a random word ending in `.pdf` from firing, and it **sets `$file`** to
   the resolved absolute path (built from `data` in `wdir`).
5. **`plumb to pdf`** — dispatch to the output port named `pdf`.
6. **`plumb start evince $file`** — if nobody has `pdf` open, run
   `evince $file` and **discard** the message.

The flow for a click on `paper.pdf` in an editor:

```
editor                                   plumber
  │  data="see paper.pdf here" click=5           │
  ├──────── write to plumb/send ──────────▶│
  │                                        │  match rule set:
  │                                        │   word around click  = "paper.pdf"
  │                                        │   ends in .pdf?      yes
  │                                        │   isfile "paper.pdf"? yes → $file=/…/paper.pdf
  │                                        │  action:
  │                                        │   plumb to pdf  (nobody open)
  │                                        │   plumb start evince /…/paper.pdf
  ▼                                        ▼
                                        ┌────────┐
                                        │ evince │  opens the PDF
                                        └────────┘
```

Because it is `plumb **start**`, the message is dropped once evince is launched —
right for a viewer. Use **`client`** instead when the program will *read* the
message back from the port (e.g. an editor that wants the file path plus an
address).

## 6. Why the stock rule says `9 page`

p9p's `$PLAN9/plumb/basic` ships the PDF case as `plumb start 9 page $file` —
Plan 9's `page` viewer. On a Linux desktop you usually **override it with a native
viewer** (evince/zathura/mupdf) by placing your own pdf rule **before**
`include basic`, since first match wins:

```
# $HOME/lib/plumbing
editor = acme

type is text
data matches '[a-zA-Z0-9_\-./@]+'
data matches '([a-zA-Z0-9_\-./@]+)\.[Pp][Dd][Ff]'
arg isfile $0
plumb to pdf
plumb start evince $file

include basic          # everything else: files→editor, urls→browser, …
```

`include basic` is found in `$PLAN9/plumb/` (the plumber's include path)[3], so it
resolves without copying. The PDF set above **shadows** the stock one.

## 7. Lab — plumb a PDF and watch it work

**1. Confirm the service and its ports.**

```sh
ls -la $NAMESPACE/plumb                       # the socket
9p -a "$NAMESPACE/plumb" ls /                 # send, rules, and one port per destination
9p -a "$NAMESPACE/plumb" read rules           # the LIVE rule set
```

`ls /` lists `send`, `rules`, plus `edit image msword openoffice pdf postscript
seemail sendmail …` — one file per `plumb to` destination[1].

**2. Send a message by hand.**

```sh
plumb /home/george/The-PDF-Skill.pdf           # writes to plumb/send
pgrep -a evince | tail -1                      # a new evince appeared
```

`plumb` formats a `type=text` message with that data and writes it to
`plumb/send`[4]. The rule matches, and evince opens the file.

**3. Inspect what a message carries.** `plumb -i` reads data from stdin and, if
no `action=` is given, tags the message `action=showdata` — handy to see fields:

```sh
echo "some data" | plumb -i -s mysrc -t text
```

**Observe:** the plumber matched the message, resolved `$file`, and ran the
action. **Break it:** plumb a word that *looks* like a PDF but is not a file:

```sh
plumb not_really_a_pdf.pdf        # no such file → rule's `arg isfile` fails → no viewer
```

The `arg isfile $0` predicate is the guard: a non-existent file never reaches the
action, and (with no matching rule) the message is discarded.

**4. Reload rules without restarting the plumber**[1]:

```sh
9p -a "$NAMESPACE/plumb" write rules < $HOME/lib/plumbing
# or simply: cat $HOME/lib/plumbing | 9p write plumb/rules
```

Opening `plumb/rules` with truncate (`OTRUNC`) **clears** the rule set; appending
**adds** rules[1]. (Ports, once created, are never removed at runtime.)

## 8. Check

> **The plumber is a rule-programmed message switchboard: clients write to
> `plumb/send`, the first matching rule set rewrites and `to`/`start`/`client`s
> the message** — passes iff you can (a) explain why the PDF rule needs **two**
> `data matches` lines plus `arg isfile`, and (b) plumb a PDF and see a viewer
> open, then plumb a non-file `.pdf` and see nothing happen.

## 9. Gotchas

- **First match wins — order matters.** A specific rule must precede
  `include basic`, or the stock rule fires first. (Same lesson as the earlier
  plumbing config.)
- **`start` vs `client`.** `start` runs the command and **discards** the message;
  `client` runs it only if the port is closed and **holds** the message for the
  program to read. A viewer wants `start`; an editor wants `client`.
- **`data matches` + `click`.** With a `click` attribute the regex extracts the
  longest leftmost match *containing the click*; without one it must match the
  **whole** `data`. That is why two staged patterns are idiomatic[2].
- **`arg isfile` is the guard.** Without it, any word matching the regex fires —
  and `$file` would be unresolvable.
- **Ports are files, and persist.** A port exists once a rule names it and is
  **never deleted** at runtime, even if you remove the rule[1].
- **The include path.** A bare `include basic` resolves in `$PLAN9/plumb/`; a
  relative `include fileaddr` you must place where the plumber searches (or use an
  absolute path).

## 10. Where this leads

The plumber is the cleanest example of the whole plan10 thesis: a **synthetic 9P
file server** that turns a *policy* (rules) into *files* (ports), posted by
`9pserve` just like acme. Compare:

- `9p.md` — the protocol underneath;
- `9pserve.md` — the multiplexer that posts `plumb` and `acme`;
- `fuse.md` — mounting such a service into the Unix tree.

## Sources

[1] `plumber(4)` — `$PLAN9/man/man4/plumber.4` (the `send`/`rules` files, ports,
`client`/`start`, dynamic rules).
[2] `plumb(7)` — `$PLAN9/man/man7/plumb.7` (message format, rule language,
`matches`/`click`, variables).
[3] `plumb(1)`, `9pserve(4)` — sending messages and posting the service.
[4] `$PLAN9/plumb/basic` — the stock rule set (`9 page` for PDFs).
[5] `9p.md`, `9pserve.md`, `fuse.md` — the protocol, the multiplexer, the mount.
