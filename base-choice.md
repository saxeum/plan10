# plan10 — base choice: Arch or Debian

*Decision doc for `README.md` §3. Question: on which base should plan10 be built?
**Decision: Arch** (with a caveat that the "distro" framing is itself wrong).*

---

## 1. Criteria

Chosen because they are the ones the project actually depends on:

1. Are the **Plan 9 user tools** packaged (so plan10 isn't vendoring them)?
2. Is the **9P/namespace plumbing** packaged?
3. Does the base track the **newest kernel** namespace/FUSE/9p behaviour the
   project exists to exercise?
4. What is the **unprivileged-userns default** and hardening posture?
5. How hard is it to build a **custom image / ship plan10's own packages**?

---

## 2. The matrix

| # | Criterion | Arch | Debian | Winner |
|---|---|---|---|---|
| 1 | Plan 9 userland packaged | `plan9port` **and** `9base` in official `extra`[9][10] | `9base` in sid only[7]; **`plan9port` not in Debian**[36] | **Arch** |
| 2 | 9P plumbing | diod/9mount/9pfuse in **AUR**[45][46][47] | `diod`[5], `9mount`[6] in **main** | **Debian** (mainline) |
| 3 | Kernel/feature freshness | rolling — newest kernel, FUSE, 9p | stable lags ~2 yrs; testing isn't a product | **Arch** |
| 4 | Unprivileged userns default | **enabled** on all official kernels except `linux-hardened`[11]; no AppArmor enforced by default | enabled since bullseye, but ships AppArmor profiles and the 2024-26 hardening trend restricts userns[32] | **Arch** (opt *into* restriction) |
| 5 | Custom image + own packages | `archiso` is the standard path; AUR PKGBUILD is immediate | `live-build` heavier; Debian-Policy/mentor or hand-rolled apt repo | **Arch** |
| | **Score** | **4** | **1** | **Arch** |

---

## 3. Decision and reasoning

**Build on Arch.**

- **Criterion 1 is close to decisive on its own.** Arch is the only base of the
  two that ships the Plan 9 userland (`plan9port`) in its official repos[9] —
  Debian has no `plan9port` package at all[36], only `9base` and that in sid[7].
  On Arch the project's single biggest dependency is `pacman -S plan9port`; on
  Debian it is either a source build or a vendored bundle, which is exactly the
  maintenance burden that killed the earlier attempts[12][16].
- **Criterion 3 matches the project's purpose.** plan10 exists to exercise the
  *newest* namespace/FUSE/9p behaviour. A base that chases stable is the wrong
  substrate for a laboratory — and "testing/unstable" is not a product.
- **Criterion 4 favours Arch and is worth stating plainly.** The single most
  important primitive, unprivileged user namespaces, is enabled by default on
  Arch's official kernels[11]; the industry 2024-26 direction is to restrict
  it[32]. Arch lets plan10 *choose* its posture (a lab box that enables userns,
  or a hardened profile) instead of fighting a hardening default. (Both bases
  enable unpriv userns today; Arch ships fewer restrictions turned on.)
- **Criterion 5 is the practical one.** `archiso` makes a custom image routine —
  the same machinery every Arch derivative uses — and AUR PKGBUILDs let plan10
  ship its own tools from day one.

**The one point for Debian** (criterion 2: 9P plumbing in main, not AUR) is real
but small — it is four packages, and Arch's AUR covers them[D]. It does not
outweigh losing the userland and the rolling kernel.

**When Debian would instead be right:** if plan10 were meant to be a
long-support, enterprise-facing product with a security team and a stable
compatibility promise. Given the stated target — a professional's *experimental*
lab — it is not.

---

## 4. The caveat: "distro" is the wrong word (for now)

Neither base choice makes plan10 a *distribution*. A distro implies installer,
repositories, release engineering, security response and support — the promises
that killed Glendix and Harvey[12][16]. What plan10 actually is:

- an **Arch overlay**: a custom repo (`plan10`, `plan10-nsrun`, …) + a
  `plan10` metapackage + an **archiso profile** for an ISO.

That is shippable by one person. It can *become* a distro — ship an ISO, run it
as the only thing on a machine — but it should not *claim* to be one until it has
outlived the graveyard.

---

## 5. Rejected alternatives (for the record)

| Option | Why not |
|---|---|
| **NixOS** | declarative/reproducible but the whole value is *mutable, per-process* namespaces; Nix fights that, and `plan9port` packaging is thinner |
| **Gentoo** | source-based; the AUR/low-friction packaging argument inverts |
| **A from-scratch base** | that is building a distro *and* a kernel — the Glendix path |
| **Just run 9front in a VM** | the honest counter[26]; rejected because plan10's point is to live inside the Linux tooling the user already runs |

---

Internal: full criterion data in `sources.md`. See `README.md` §3, `prior-art.md` §H.

## Sources

[5] https://packages.debian.org/trixie/diod — Debian package: diod (trixie/stable)
[6] https://packages.debian.org/sid/9mount — Debian package: 9mount (sid)
[7] https://packages.debian.org/unstable/9base — Debian package: 9base (sid)
[9] https://archlinux.org/packages/extra/x86_64/plan9port — Arch package: plan9port (extra)
[10] https://archlinux.org/packages/extra/x86_64/9base — Arch package: 9base (extra)
[11] https://wiki.archlinux.org/title/Security — ArchWiki: Security (unprivileged userns default)
[12] https://www.glendix.org — Glendix: Bringing the beauty of Plan 9 to Linux
[16] https://harvey-os.github.io — Harvey OS (retired 2023)
[26] https://9front.org — 9front.org
[32] https://www.systemshardening.com/articles/linux/linux-unprivileged-namespace-restriction — Restricting Unprivileged User Namespaces (3.4x attack surface)
[36] https://packages.debian.org/search?keywords=plan9port&searchon=names&suite=all&section=all — Debian package search: plan9port (no results)
[45] https://aur.archlinux.org/packages/diod — AUR: diod
[46] https://aur.archlinux.org/packages/9mount — AUR: 9mount
[47] https://aur.archlinux.org/packages/9pfuse — AUR: 9pfuse
