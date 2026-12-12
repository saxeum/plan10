# ai/ — the agent's memory about the plan10 lab

A knowledge tree for an AI that drives **acme** and **plan9port** (and later
`nsrun`/`/net`/`/srv`). It is plain files on purpose: a human reads it with
`cat`/`grep`/acme, and the agent reads it the same way. No database.

Three tiers, deliberately separated:

1. **`catalog/`** — the executable truth. One file per command/mechanic, with a
   fixed schema (see below). The agent *runs* these.
2. **`notes/`** — the readable truth. Prose: why, provenance, history, dead
   ends. The agent *reads* these for context; never executes from them.
3. **`index`** — one line per catalog entry, always cheap enough to keep in
   context. The retrieval layer. (Same idea as acme's own `index` file: a table
   of contents over a bigger store.)

Plus **`journal.log`** — append-only. Every attempt (success *or* failure) is
written here first, in the moment. Catalog/notes are promoted out of it.

## Why not one big `learnings.md`

- no schema → the agent guesses fields → hallucinated plan9 lore
- no verification flag → stale/guessed commands look authoritative
- all-or-nothing into context → one file, read whole or not at all

## Schema for `catalog/<slug>.md`

Everything before the second `---` is frontmatter (keep it simple: parseable
`key = value`, arrays as repeated lines). After it comes prose.

```toml
name          = "new-window-write"
surface       = "acme"            # acme | plan9port | linux | shell
intent        = "one line: what this is for"
run           = "the exact command/mechanic ($VARS allowed)"
preconditions = "state that must hold (repeat for many)"
verified      = "YYYY-MM-DD"      # date the agent LAST ran it against the live system
evidence      = "what was observed when it was verified"
gotchas       = "what bites (repeat for many)"
```

### The one rule that matters

**Only write `verified` if the agent actually executed it and saw the result.**
An entry with no/old `verified` is a *hypothesis*, and must be labelled as such
in prose. This is the anti-hallucination rule; it is the whole reason the file
exists instead of a chat log.

### Negative results are first-class

Half of what we learned today was what *fails* (acme layout is not scriptable;
writing to `new` fails after creating a window). Those go in the catalog too —
as entries with `intent = "do NOT do X, because …"`. An agent that stores only
successes re-derives the failures forever.

## Files here

- `README.md` — this file (the schema/contract)
- `index`     — generated TOC; regenerate with `./ai/rebuild-index`
- `journal.log` — append-only raw record
- `catalog/*.md` — executable entries
- `notes/*.md`   — prose
