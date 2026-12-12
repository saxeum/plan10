# Module <N> — <title>

*<one-line hook: the idea and the surprising thing about it>*

| | |
|---|---|
| **Plan 9 origin** | <the mechanism in Plan 9, with a Bell Labs ref> |
| **Linux mechanism** | <the syscall/feature/fs that carries the idea> |
| **Prereqs** | <modules / knowledge assumed> |
| **Est. time** | <tutorial: N min · lab: N min> |

## 1. The idea

<Short prose: what Plan 9 did, stated so a systems engineer gets it fast. One
paragraph on the design intent, not a history lesson.>

## 2. How it carried over (or didn't)

<The Linux mechanism, named precisely (syscall, mount option, file). If it didn't
cross, the closest analogue and the gap. Cite the kernel doc / man page.>

## 3. Why it matters for DevOps

<The concrete operational consequence — what breaks, what you can now do, what
you've been cargo-culting.>

## 4. Lab

**Goal:** <the artefact the learner produces>

```sh
# every command runnable on a stock box; no Docker unless the module is *about* it
```

**Observe:** <what should happen>

**Break it (negative test):** <remove the flag / drop the capability / unset the
env var, and the specific failure to observe — this is where understanding lives>

## 5. Check

> **<falsifiable assertion>** — passes iff <objective condition>.

## Sources

<Primary only: kernel docs, man pages, Bell Labs papers. Numbered.>

---
*Template: keep tutorial prose under one page; the lab is the product.*
