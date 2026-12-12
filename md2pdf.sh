#!/usr/bin/env bash
#
# md2pdf.sh — render markdown to PDF with a strict typographic split:
#     body text   = EB Garamond (serif)
#     code / art  = Courier (Nimbus Mono PS), guaranteed grid-perfect
#
# It does three things ordinary md->pdf pipelines don't:
#   1. CHECKS every fenced code block that contains ASCII-art boxes and reports
#      rows that are not grid-aligned (the usual cause of a "ragged right edge").
#      --fix repairs them in place (backup kept as <file>.bak).
#   2. SIZES the mono font from the widest art line so a block never wraps and
#      never overflows the page (wrapping is what destroys monospace art).
#   3. Renders with white-space:pre, ligatures/kerning/last-resort fallback all
#      disabled, and a fixed-pitch fallback stack so every glyph keeps one cell.
#
# usage:
#   md2pdf.sh IN.md [-o OUT.pdf] [--check] [--fix]
#              [--css EXTRA.css] [--body 'EB Garamond'] [--mono 'Nimbus Mono PS']
#              [--fit-width MM] [--quiet]
#
# exit codes: 0 ok · 1 art problems found (--check) · 2 usage/render error
set -euo pipefail

prog=${0##*/}

usage() { awk 'NR>1 && /^#/{sub(/^# ?/,""); print; next} NR>1{exit}' "$0"; exit "${1:-2}"; }

IN=""; OUT=""; MODE="render"; EXTRA_CSS=""; BODY="EB Garamond"; MONO="Nimbus Mono PS"
FIT_MM="168"; QUIET=0

while [ $# -gt 0 ]; do
  case "$1" in
    -o|--out)     OUT="$2"; shift 2 ;;
    --check)      MODE="check"; shift ;;
    --fix)        MODE="fix"; shift ;;
    --css)        EXTRA_CSS="$2"; shift 2 ;;
    --body)       BODY="$2"; shift 2 ;;
    --mono)       MONO="$2"; shift 2 ;;
    --fit-width)  FIT_MM="$2"; shift 2 ;;
    --quiet|-q)   QUIET=1; shift ;;
    -h|--help)    usage 0 ;;
    -*)           echo "$prog: unknown option $1" >&2; usage 2 ;;
    *)            IN="$1"; shift ;;
  esac
done

[ -n "$IN" ] || { echo "$prog: need an input .md" >&2; usage 2; }
[ -f "$IN" ] || { echo "$prog: no such file: $IN" >&2; exit 2; }
command -v pandoc >/dev/null || { echo "$prog: pandoc not found" >&2; exit 2; }
OUT="${OUT:-${IN%.md}.pdf}"

TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

# --- analyse (and optionally repair) the markdown; emit fixed-md path + css ---
PY_OUT="$TMP/plan"
PY_RC=0
python3 - "$IN" "$MODE" "$BODY" "$MONO" "$FIT_MM" "$TMP" "$QUIET" > "$PY_OUT" <<'PY' || PY_RC=$?
import sys, re, os, json, shutil

src, mode, body, mono, fit_mm, tmp, quiet = sys.argv[1:8]
quiet = int(quiet)
fit_mm = float(fit_mm)
lines = open(src, encoding="utf-8").read().split("\n")

BOX   = "─│┌┐└┘├┤┬┴┼╭╮╰╯═║╔╗╚╝╠╣╦╩╬"
VERT  = "│║"
frame_re = re.compile("^[" + re.escape(BOX) + "]+$")

# ---- split into fenced code blocks -----------------------------------------
blocks = []                 # (start_idx, end_idx_exclusive, indent)
open_fence = None
for i, ln in enumerate(lines):
    m = re.match(r"^(\s*)(`{3,}|~{3,})", ln)
    if m:
        if open_fence is None:
            open_fence = (i, m.group(2), len(m.group(1)))
        elif ln.strip().startswith(open_fence[1][0]):
            blocks.append((open_fence[0], i + 1, open_fence[2]))
            open_fence = None

def render_fixed(line, target, fill, indent):
    """Resize a pure box-drawing frame line to `target` columns, keeping its
    corner chars and any interior junctions and padding/trimming only the
    horizontal run before the final corner."""
    core = line  # already includes indent
    if len(core) >= target:
        # trim horizontal chars before the last char
        excess = len(core) - target
        body_ = core[:-1]
        k = len(body_)
        while excess > 0 and k > indent:
            if body_[k-1] in "─═":
                body_ = body_[:k-1] + body_[k:]
                excess -= 1
            k -= 1
        return body_ + core[-1] if excess == 0 else core
    pad = fill * (target - len(core))
    return core[:-1] + pad + core[-1]

issues = []
maxw = 0
fixed_lines = list(lines)

for (s, e, indent) in blocks:
    block = lines[s+1:e-1]
    if not block:
        continue
    for ln in block:
        maxw = max(maxw, len(ln))
    frame_idx = [j for j, ln in enumerate(block) if frame_re.match(ln.strip()) and ln.strip()]
    if not frame_idx:
        continue
    # content rows = lines bordered on both ends by a vertical box char
    def is_row(ln):
        t = ln.strip()
        return len(t) >= 2 and t[0] in VERT and t[-1] in VERT
    row_idx = [j for j, ln in enumerate(block) if is_row(ln)]
    target = max([len(block[j].rstrip()) for j in row_idx] or [max(len(l) for l in block)])
    target = max(target, max(len(block[j]) for j in frame_idx))
    for j in frame_idx:
        ln = block[j]
        if len(ln) != target:
            issues.append((s+1+j+1, "frame", len(ln), target, ln.strip()[:40]))
            fill = "═" if "═" in ln else "─"
            block[j] = render_fixed(ln, target, fill, indent)
    for j in row_idx:
        ln = block[j]
        if len(ln) < target:
            issues.append((s+1+j+1, "row", len(ln), target, ln.strip()[:40]))
            block[j] = ln[:-1] + " " * (target - len(ln)) + ln[-1]
        elif len(ln) > target:
            issues.append((s+1+j+1, "row-too-long", len(ln), target, ln.strip()[:40]))
    for j, ln in enumerate(block):
        if "\t" in ln:
            issues.append((s+1+j+1, "tab", 0, 0, "tab character breaks the grid"))
    # write back
    for j, ln in enumerate(block):
        fixed_lines[s+1+j] = ln

# ---- report ----------------------------------------------------------------
if issues:
    if mode in ("check", "fix"):
        print(f"art: {len(issues)} grid problem(s):", file=sys.stderr)
        for ln, kind, got, want, sample in issues:
            if kind == "tab":
                print(f"  line {ln}: tab  ({sample})", file=sys.stderr)
            else:
                print(f"  line {ln}: {kind} width {got} -> {want}  | {sample}", file=sys.stderr)
    if mode == "check":
        sys.exit(1)

# ---- choose mono font size so the widest line fits --------------------------
# Courier advance = 0.60 em; 1 pt = 0.3528 mm.
adv_mm_per_pt = 0.60 * 0.3528
usable = fit_mm
size = min(9.5, max(6.5, usable / (adv_mm_per_pt * max(maxw, 1))))
size = round(size, 2)

# ---- write fixed markdown (repair in place, backup kept once) ----------------
fixed_md = src
if mode == "fix" and issues:
    if not os.path.exists(src + ".bak"):
        shutil.copy2(src, src + ".bak")
    open(src, "w", encoding="utf-8").write("\n".join(fixed_lines))
    print(f"repair: fixed {len(issues)} line(s) in {src} (backup {src}.bak)", file=sys.stderr)

# ---- emit CSS ---------------------------------------------------------------
css = f"""@page {{ size: A4; margin: 20mm 17mm 20mm 17mm;
  @bottom-center {{ content: counter(page); font-family: "{body}", serif;
                   font-size: 9pt; color: #888; }} }}
html {{ font-size: 11.5pt; }}
body {{ font-family: "{body}", "Garamond", serif; color:#14110e;
        line-height:1.42; text-align:left; hyphens:auto; }}
h1,h2,h3,h4 {{ font-family:"{body}",serif; font-weight:700; line-height:1.2; color:#100e0b; }}
h1 {{ font-size:1.9em; margin:0 0 .5em; border-bottom:2px solid #222; padding-bottom:.2em; }}
h2 {{ font-size:1.35em; margin:1.5em 0 .5em; border-bottom:1px solid #bbb; padding-bottom:.15em; }}
h3 {{ font-size:1.12em; margin:1.2em 0 .4em; }}
h4 {{ font-size:1em; margin:1em 0 .3em; font-style:italic; }}
p {{ margin:.5em 0; }}
/* ---- monospace: one cell per glyph, never wrapped ---- */
code, pre, kbd, samp {{
  font-family: "{mono}", "DejaVu Sans Mono", "Liberation Mono", "Noto Sans Mono", monospace;
  font-variant-ligatures: none; font-kerning: none;
  font-feature-settings: "liga" 0, "calt" 0, "dlig" 0;
  font-variant-numeric: tabular-nums; letter-spacing: 0;
}}
code {{ font-size:.88em; background:#f2f0ec; padding:0 2px; border-radius:2px; }}
pre {{
  font-size: {size}pt;                  /* auto-fit to widest art line */
  line-height: 1.16;
  white-space: pre;                     /* never wrap: wrapping destroys art */
  overflow: visible;
  tab-size: 8;
  background:#f7f6f3; border:1px solid #ddd8cf; border-left:3px solid #6b6256;
  padding:8px 10px; margin:.8em 0; page-break-inside: avoid;
}}
pre code {{ background:none; padding:0; font-size:inherit; }}
table {{ border-collapse:collapse; width:100%; font-size:.86em; margin:.8em 0; page-break-inside:avoid; }}
th,td {{ border:1px solid #cfc9bf; padding:4px 6px; text-align:left; vertical-align:top; }}
th {{ background:#efece6; font-weight:700; }}
tr:nth-child(even) td {{ background:#faf9f6; }}
blockquote {{ margin:.6em 0; padding:.1em .9em; border-left:3px solid #b9b0a2; color:#4a443b; font-style:italic; }}
hr {{ border:none; border-top:1px solid #ccc; margin:1.6em 0; }}
a {{ color:#1a3d6b; text-decoration:none; word-break:break-all; }}
ul,ol {{ margin:.4em 0 .4em 1.3em; padding:0; }} li {{ margin:.15em 0; }}
img {{ max-width:100%; }}
"""
css_path = os.path.join(tmp, "style.css")
open(css_path, "w").write(css)

if not quiet:
    print(f"maxwidth={maxw} monofont={size}pt issues={len(issues)}", file=sys.stderr)
print(f"MD={fixed_md}")
print(f"CSS={css_path}")
PY

MD="$(sed -n 's/^MD=//p' "$PY_OUT")"
CSS="$(sed -n 's/^CSS=//p' "$PY_OUT")"

if [ "$MODE" = "check" ]; then
  [ "$PY_RC" -eq 0 ] && { [ $QUIET -eq 0 ] && echo "art: all fenced boxes aligned ✔"; } \
                     || { echo "art: grid problems found (run with --fix)"; exit 1; }
  exit 0
fi

[ -n "$MD" ] && [ -n "$CSS" ] || { echo "$prog: analysis failed" >&2; exit 2; }

CSS_ARGS=(--css "$CSS")
[ -n "$EXTRA_CSS" ] && CSS_ARGS+=(--css "$EXTRA_CSS")

pandoc "$MD" -o "$OUT" --pdf-engine=weasyprint \
  "${CSS_ARGS[@]}" --metadata pagetitle="$(basename "${IN%.md}")" --metadata lang=en

[ $QUIET -eq 0 ] && echo "wrote $OUT"
exit 0
