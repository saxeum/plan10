#!/usr/bin/env bash
# Build the rex session-note PDFs: rex/*.md -> pdf/rex[-NAME].pdf
#   rex/rex.md             the note -> pdf/rex.pdf
#   rex/SESSION-NOTES.md   handoff  -> pdf/rex-SESSION-NOTES.pdf
# Uses md2pdf.sh (Garamond body, Courier mono, grid-checked art), same as the
# rest of plan10. Companion to build-pdf.sh, which covers the top-level docs.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p pdf

SRC="rex/rex.md rex/SESSION-NOTES.md"

echo "Art grid check:"
for f in $SRC; do
  printf "  %-24s " "$f"
  if ./md2pdf.sh "$f" --check >/dev/null 2>&1; then echo "aligned"
  else echo "PROBLEMS -> run: ./md2pdf.sh $f --fix"; fi
done

echo "PDFs:"
for f in $SRC; do
  b="$(basename "${f%.md}")"
  [ "$b" = "rex" ] && out="rex" || out="rex-$b"
  ./md2pdf.sh "$f" -o "pdf/$out.pdf" --quiet && echo "  pdf/$out.pdf"
done

echo "Done."
