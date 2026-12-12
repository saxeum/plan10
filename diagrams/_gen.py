#!/usr/bin/env python3
"""Generate plan10 SVG diagrams (dark, grid-backed, standalone)."""
import os

OUT = os.path.join(os.path.dirname(__file__))
MONO = "JetBrains Mono, ui-monospace, 'Nimbus Mono PS', 'Courier New', monospace"

C = {
    "bg": "#020617", "grid": "#1e293b", "card": "#0f172a",
    "cyan": "#22d3ee", "cyan_f": "rgba(8,51,68,0.4)",
    "emerald": "#34d399", "emerald_f": "rgba(6,78,59,0.4)",
    "violet": "#a78bfa", "violet_f": "rgba(76,29,149,0.4)",
    "amber": "#fbbf24", "amber_f": "rgba(120,53,15,0.3)",
    "rose": "#fb7185", "rose_f": "rgba(136,19,55,0.4)",
    "slate": "#94a3b8", "slate_f": "rgba(30,41,59,0.5)",
    "text": "#e2e8f0", "dim": "#94a3b8",
}

def defs():
    return f'''
<defs>
  <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
    <path d="M 40 0 L 0 0 0 40" fill="none" stroke="{C['grid']}" stroke-width="0.5"/>
  </pattern>
  <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M 0 0 L 10 5 L 0 10 z" fill="{C['dim']}"/>
  </marker>
</defs>'''

def svg_open(w, h, title, subtitle):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="{MONO}">
<rect width="{w}" height="{h}" fill="{C['bg']}"/>
<rect width="{w}" height="{h}" fill="url(#grid)"/>
{defs()}
<text x="40" y="52" fill="{C['text']}" font-size="22" font-weight="700">{title}</text>
<text x="40" y="76" fill="{C['dim']}" font-size="12">{subtitle}</text>
<circle cx="{w-40}" cy="46" r="6" fill="{C['emerald']}"/>
<circle cx="{w-40}" cy="46" r="6" fill="{C['emerald']}" opacity="0.4"><animate attributeName="r" values="6;12;6" dur="2.4s" repeatCount="indefinite"/><animate attributeName="opacity" values="0.4;0;0.4" dur="2.4s" repeatCount="indefinite"/></circle>'''

def box(x, y, w, h, fill, stroke, rx=8, sw=1.5):
    # opaque base + translucent fill
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{C["card"]}"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

def txt(x, y, s, size=12, fill=None, weight="400", anchor="start"):
    return (f'<text x="{x}" y="{y}" fill="{fill or C["text"]}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{s}</text>')

# ---------------------------------------------------------------- diagram 1
def stack():
    w, h = 900, 640
    s = [svg_open(w, h, "plan10 — system stack", "plan10 is the layer; plan9port + the 9P stack are declared prerequisites")]
    layers = [
        (100, "plan10 — the layer   (plan10 + plan10-&lt;tool&gt; packages)", C["emerald"], C["emerald_f"],
         ["nsrun (unshare)  ·  netsrv /net  ·  srvfs /srv",
          "plumbing + factotum + $NAMESPACE wiring  ·  drives plan9port tools"]),
        (244, "prerequisites — declared metapackage dependencies", C["cyan"], C["cyan_f"],
         ["plan9port  rc sam acme mk plumber factotum 9p 9pfuse venti · 9base",
          "v9fs · diod · 9mount · 9pfuse  ·  FUSE · unshare/bwrap"]),
        (388, "Arch base", C["violet"], C["violet_f"],
         ["rolling kernel — mount/pid/net/user namespaces  ·  FUSE  ·  overlayfs"]),
    ]
    for y, label, stroke, fill, lines in layers:
        s.append(box(60, y, w-120, 112, fill, stroke))
        s.append(txt(80, y+30, label, 13, stroke, "700"))
        for i, ln in enumerate(lines):
            s.append(txt(80, y+58+i*24, ln, 12, C["text"]))
    # hardware
    s.append(box(60, 528, w-120, 44, C["slate_f"], C["slate"]))
    s.append(txt(80, 556, "hardware  (x86_64)", 12, C["dim"]))
    # seam: everything above the base kernel line is userspace (except v9fs)
    s.append(f'<line x1="42" y1="96" x2="42" y2="386" stroke="{C["amber"]}" stroke-width="1.5" stroke-dasharray="4,4"/>')
    s.append(f'<text x="34" y="241" fill="{C["amber"]}" font-size="11" transform="rotate(-90 34 241)" text-anchor="middle">userspace-only layer + prereqs</text>')
    # arrows
    for y0, y1 in [(216, 244), (360, 388), (504, 528)]:
        s.append(f'<line x1="{w/2}" y1="{y0}" x2="{w/2}" y2="{y1}" stroke="{C["dim"]}" stroke-width="1.5" marker-end="url(#arrow)"/>')
    s.append(f'<text x="{w/2+10}" y="236" fill="{C["dim"]}" font-size="10">depends on (never forks/vendors)</text>')
    s.append("</svg>")
    return "\n".join(s)

# ---------------------------------------------------------------- diagram 2
def concept_map():
    rows = [
        ("per-process name space", "mount + user namespaces (bwrap)", "PARTIAL", "amber"),
        ("bind / unprivileged mount", "mount(2) in userns", "PARTIAL", "amber"),
        ("9P universal protocol", "v9fs · 9pfuse", "SHIPPED", "emerald"),
        ("unprivileged 9P mount", "— v9fs lacks FS_USERNS_MOUNT —", "BLOCKED", "rose"),
        ("union directories", "overlayfs · unionfs-fuse", "SHIPPED", "emerald"),
        ("/net (network as files)", "— none native —", "BUILD", "cyan"),
        ("/srv (service registry)", "— none native —", "BUILD", "cyan"),
        ("plumber", "plan9port plumber", "SHIPPED", "emerald"),
        ("factotum", "plan9port factotum", "SHIPPED", "emerald"),
        ("rfork / clone", "clone(2) · unshare(2)", "SHIPPED", "emerald"),
        ("text kernel state", "/proc · /sys · cgroupfs", "SHIPPED", "emerald"),
        ("synthetic file servers", "FUSE + 9P libs", "SHIPPED", "emerald"),
        ("rc · acme · rio · mk", "plan9port · 9base", "SHIPPED", "emerald"),
        ("Venti / Fossil", "Venti: ported · Fossil: no", "PARTIAL", "amber"),
        ("/fd · /env · /prof", "/proc/self/fd · perf", "PARTIAL", "amber"),
        ("#-devices (drivers as fs)", "— kernel-owned —", "BLOCKED", "rose"),
        ("namespace tooling (ANTS)", "— none —", "BUILD", "cyan"),
    ]
    w = 900
    rh = 26
    h = 150 + rh*len(rows) + 30
    s = [svg_open(w, h, "plan10 — concept map", "Plan 9 concept → Linux userspace mechanism → status")]
    s.append(f'<text x="60" y="112" fill="{C["dim"]}" font-size="11" font-weight="700">PLAN 9 CONCEPT</text>')
    s.append(f'<text x="360" y="112" fill="{C["dim"]}" font-size="11" font-weight="700">LINUX USERSPACE MECHANISM</text>')
    s.append(f'<text x="{w-70}" y="112" fill="{C["dim"]}" font-size="11" font-weight="700" text-anchor="end">STATUS</text>')
    for i, (c, m, st, col) in enumerate(rows):
        y = 126 + i*rh
        if i % 2 == 0:
            s.append(f'<rect x="50" y="{y}" width="{w-100}" height="{rh}" fill="{C["card"]}" opacity="0.5"/>')
        s.append(txt(60, y+18, c, 11.5, C["text"]))
        s.append(txt(360, y+18, m, 11.5, C["dim"]))
        s.append(f'<rect x="{w-150}" y="{y+4}" width="{80}" height="{rh-8}" rx="4" fill="{C[col+"_f"]}" stroke="{C[col]}" stroke-width="1"/>')
        s.append(txt(w-110, y+18, st, 10, C[col], "700", "middle"))
    s.append("</svg>")
    return "\n".join(s)

# ---------------------------------------------------------------- diagram 3
def base_decision():
    w, h = 900, 620
    s = [svg_open(w, h, "plan10 — base choice: Arch vs Debian", "five criteria, one decision")]
    criteria = [
        ("Plan 9 userland packaged", "plan9port + 9base in extra", "9base (sid) only", "arch"),
        ("9P plumbing", "diod/9mount/9pfuse (AUR)", "diod + 9mount (main)", "debian"),
        ("Kernel / feature freshness", "rolling — newest kernel", "stable, ~2yr lag", "arch"),
        ("Unprivileged userns default", "enabled; opt into hardening", "enabled; hardening trend", "arch"),
        ("Custom image + own packages", "archiso + AUR PKGBUILD", "live-build + policy", "arch"),
    ]
    cx_a, cx_d = 300, 620
    y0 = 150
    rh = 78
    # headers
    s.append(box(cx_a-150, 108, 280, 40, C["cyan_f"], C["cyan"]))
    s.append(txt(cx_a-10, 133, "ARCH", 15, C["cyan"], "700", "middle"))
    s.append(box(cx_d-150, 108, 280, 40, C["rose_f"], C["rose"]))
    s.append(txt(cx_d-10, 133, "DEBIAN", 15, C["rose"], "700", "middle"))
    s.append(txt(40, 133, "CRITERION", 12, C["dim"], "700"))
    for i, (name, a, d, winner) in enumerate(criteria):
        y = y0 + i*rh
        s.append(f'<rect x="30" y="{y}" width="{w-60}" height="{rh-8}" rx="8" fill="{C["card"]}" opacity="0.55"/>')
        s.append(txt(40, y+24, name, 12, C["text"], "700"))
        # split cells
        s.append(f'<line x1="{cx_a+150}" y1="{y}" x2="{cx_a+150}" y2="{y+rh-8}" stroke="{C["grid"]}"/>')
        s.append(txt(cx_a-10, y+48, a, 11.5, C["cyan"] if winner=="arch" else C["dim"], "700" if winner=="arch" else "400", "middle"))
        s.append(txt(cx_d-10, y+48, d, 11.5, C["rose"] if winner=="debian" else C["dim"], "700" if winner=="debian" else "400", "middle"))
        # tick inside the winning cell, vertically centred
        wx = (cx_a-150)+16 if winner=="arch" else (cx_d-150)+16
        col = C["cyan"] if winner=="arch" else C["rose"]
        s.append(f'<text x="{wx}" y="{y+(rh-8)/2+5}" fill="{col}" font-size="16" font-weight="700">✓</text>')
    # verdict
    vy = y0 + len(criteria)*rh + 12
    s.append(box(30, vy, w-60, 72, C["emerald_f"], C["emerald"]))
    s.append(txt(50, vy+30, "DECISION: ARCH", 16, C["emerald"], "700"))
    s.append(txt(50, vy+54, "only base of the two that ships the Plan 9 userland in official repos + tracks the newest kernel", 11.5, C["text"]))
    s.append("</svg>")
    return "\n".join(s)

# ---------------------------------------------------------------- diagram 4
def namespace_model():
    w, h = 940, 620
    s = [svg_open(w, h, "plan10 — the per-process name space, and where it breaks", "nsrun composes namespaces; 9P-over-FUSE is the unprivileged path")]
    # left: parent namespace
    s.append(box(50, 120, 250, 430, C["slate_f"], C["slate"]))
    s.append(txt(70, 148, "session name space", 12.5, C["slate"], "700"))
    items = ["/  (root bind)", "/tmp", "/net   (netsrv)", "/srv   (srvfs)", "/dev, /proc", "/n/&lt;remote&gt; (9P)"]
    for i, it in enumerate(items):
        s.append(box(66, 164+i*58, 218, 44, C["card"], C["grid"]))
        s.append(txt(80, 191+i*58, it, 11.5, C["text"]))
    # middle: nsrun
    s.append(box(345, 240, 170, 150, C["emerald_f"], C["emerald"]))
    s.append(txt(430, 276, "nsrun", 16, C["emerald"], "700", "middle"))
    s.append(txt(430, 300, "unshare(1)", 11, C["text"], "400", "middle"))
    s.append(txt(430, 320, "mount ns", 11, C["text"], "400", "middle"))
    s.append(txt(430, 340, "user ns", 11, C["text"], "400", "middle"))
    s.append(txt(430, 360, "overlayfs", 11, C["text"], "400", "middle"))
    # arrow parent -> nsrun
    s.append(f'<line x1="300" y1="315" x2="345" y2="315" stroke="{C["emerald"]}" stroke-width="1.5" marker-end="url(#arrow)"/>')
    # right: child namespace
    s.append(box(560, 120, 330, 300, C["cyan_f"], C["cyan"]))
    s.append(txt(580, 148, "child process name space (private)", 12.5, C["cyan"], "700"))
    citems = ["private / view (bind + union)", "writable scratch layer", "inherited or fresh /net", "own /dev, own mounts"]
    for i, it in enumerate(citems):
        s.append(box(576, 166+i*44, 298, 34, C["card"], C["grid"]))
        s.append(txt(590, 188+i*44, "· "+it, 11.5, C["text"]))
    s.append(f'<line x1="515" y1="290" x2="560" y2="290" stroke="{C["cyan"]}" stroke-width="1.5" marker-end="url(#arrow)"/>')
    # break callout
    s.append(box(560, 440, 330, 110, C["rose_f"], C["rose"], rx=8, sw=1.5))
    s.append(txt(578, 468, "⚠ the crack", 12.5, C["rose"], "700"))
    s.append(txt(578, 492, "v9fs kernel client lacks", 11, C["text"]))
    s.append(txt(578, 510, "FS_USERNS_MOUNT → a 9P mount", 11, C["text"]))
    s.append(txt(578, 528, "cannot be done unprivileged.", 11, C["text"]))
    s.append(txt(578, 546, "→ use FUSE (9pfuse) instead.", 11, C["amber"]))
    # legend
    s.append(f'<text x="50" y="586" fill="{C["dim"]}" font-size="10.5">SHIPPED / works today · PARTIAL / caveat · BUILD / new work · BLOCKED / needs kernel</text>')
    s.append("</svg>")
    return "\n".join(s)

for name, fn in [("plan10-stack", stack), ("concept-map", concept_map),
                 ("base-decision", base_decision), ("namespace-model", namespace_model)]:
    p = os.path.join(OUT, name + ".svg")
    open(p, "w").write(fn())
    print("wrote", p, os.path.getsize(p), "bytes")
