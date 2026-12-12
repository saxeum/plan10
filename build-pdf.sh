#!/usr/bin/env bash
# Build the plan10 doc + diagram PDFs.
#   docs      -> md2pdf.sh   (Garamond body, Courier mono, grid-checked art)
#   diagrams  -> weasyprint  (one SVG per landscape page)
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p pdf

echo "Art grid check:"
SRC="README.md integration-boundary.md concepts.md prior-art.md base-choice.md sources.md 9pserve.md 9p.md fuse.md plumber.md course/README.md course/syllabus.md course/modules/00-plan9port-tour.md"
for f in $SRC; do
  printf "  %-30s " "$f"
  if ./md2pdf.sh "$f" --check >/dev/null 2>&1; then echo "aligned"
  else echo "PROBLEMS -> run: ./md2pdf.sh $f --fix"; fi
done

echo "Doc PDFs:"
for f in README integration-boundary concepts prior-art base-choice sources 9pserve 9p fuse plumber; do
  ./md2pdf.sh "$f.md" -o "pdf/$f.pdf" --quiet && echo "  pdf/$f.pdf"
done
for f in README syllabus; do
  ./md2pdf.sh "course/$f.md" -o "pdf/course-$f.pdf" --quiet && echo "  pdf/course-$f.pdf"
done
for f in course/modules/*.md; do
  b="$(basename "${f%.md}")"
  ./md2pdf.sh "$f" -o "pdf/module-$b.pdf" --quiet && echo "  pdf/module-$b.pdf"
done

echo "Diagrams PDF:"
cat > diagrams/_diagrams.html <<'HTML'
<html><head><meta charset="utf-8"><style>
@page { size: A4 landscape; margin: 8mm; }
body { margin:0; font-family: "EB Garamond", serif; }
.d { page-break-after: always; }
.d:last-child { page-break-after: auto; }
.d img { width: 100%; max-height: 195mm; }
</style></head><body>
<div class="d"><img src="plan10-stack.svg"></div>
<div class="d"><img src="concept-map.svg"></div>
<div class="d"><img src="base-decision.svg"></div>
<div class="d"><img src="namespace-model.svg"></div>
</body></html>
HTML
( cd diagrams && weasyprint _diagrams.html ../pdf/diagrams.pdf )
rm -f diagrams/_diagrams.html
echo "  pdf/diagrams.pdf"

echo "Done."
