#!/bin/sh
# acme-ttf — launch acme with host TTF fonts via plan9port's fontsrv.
# Course: plan10 Phase 1, Module 0 (course/modules/00-plan9port-tour.md)
#
# fontsrv(4): Openfont recognises paths under /mnt/font and starts fontsrv
# automatically. -F is the fixed-width font; -f is the variable (tag/menu) font.
#
# SIZE AND HiDPI: fontsrv sizes are in PIXELS at 96 DPI; plan9port does NOT scale
# for HiDPI. On a 2x display (e.g. a 5K panel at Xft.dpi=192) use ~2x the size you
# would on a 1080p screen -- otherwise everything looks tiny. Rule of thumb:
#     Iosevka/na  ->  ~1.7n px line height      (list sizes: fontsrv -p Iosevka)
#   1080p/1x : 12a-16a   |   1440p/2x : 26a-34a   |   5K/2x : 34a-48a
# Check your scale:  xrdb -query | grep -i dpi   (192 => 2x)
#
# Install:  install -Dm755 acme-ttf.sh ~/.local/bin/acme-ttf
# Override: ACME_FIXED=/mnt/font/FiraCode/40a/font acme-ttf

PLAN9="${PLAN9:-/usr/lib/plan9}"
FIXED="${ACME_FIXED:-/mnt/font/Iosevka/40a/font}"           # monospaced (body)
VAR="${ACME_VAR:-/mnt/font/Iosevka/28a/font}"               # proportional (tag/menu)

exec "$PLAN9/bin/acme" -F "$FIXED" -f "$VAR" "$@"
