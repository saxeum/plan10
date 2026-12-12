#!/bin/sh
# jacme test suite. Creates scratch windows in the running acme and removes
# them afterwards; touches nothing else.
#
#   NAMESPACE=/tmp/ns.$USER tests/test.sh
set -u
export NAMESPACE=${NAMESPACE:-/tmp/ns.${USER:-acme}}
JA=${JACME:-"$(cd "$(dirname "$0")/.." && pwd)/jacme"}
J=${JACME_MNT:-/tmp/jacme-${USER:-acme}}
A="unix!$NAMESPACE/acme"
pass=0; fail=0
ok(){ pass=$((pass+1)); }
no(){ fail=$((fail+1)); echo "  FAIL: $1"; printf '        got:[%s]\n        want:[%s]\n' "$2" "$3"; }
eq(){ [ "$2" = "$3" ] && ok || no "$1" "$2" "$3"; }
has(){ case "$2" in *"$3"*) ok;; *) no "$1" "$2" "…$3…";; esac; }
mkwin(){ "$JA" win new "$1"; }
body(){ cat "$J/$1/body"; }
delwin(){ printf 'delete\n' | 9p -a "$A" write "$1/ctl" 2>/dev/null; }
fresh(){ id=$(mkwin "$1"); "$JA" -w "$id" insert '0' "$2"; echo "$id"; }
setbody(){ "$JA" -w "$1" replace '0,$' "$2"; }   # for existing non-empty bodies

echo "[1] core text ops"
W=$(mkwin t1); "$JA" -w "$W" insert '0' $'alpha beta gamma\nsecond line here\n'
eq "list sees window"  "$("$JA" list|awk -v w="$W" '$1==w{print $1}')" "$W"
eq "find '1'"          "$("$JA" -w "$W" find '1')" "0 17"
eq "print '1'"         "$("$JA" -w "$W" print '1')" "alpha beta gamma"
eq "find /beta/"       "$("$JA" -w "$W" find '/beta/')" "6 10"
eq "print /beta/"      "$("$JA" -w "$W" print '/beta/')" "beta"
eq "print whole lines" "$("$JA" -w "$W" print|wc -l)" "2"
"$JA" -w "$W" replace '/beta/' BETA; eq "replace" "$(body "$W"|sed -n 1p)" "alpha BETA gamma"
"$JA" -w "$W" select '/BETA/'; eq "select+sel" "$("$JA" -w "$W" sel)" "BETA"
"$JA" -w "$W" insert '$' THEEND; eq "insert at \$" "$(body "$W"|grep -c THEEND)" "1"
delwin "$W"; eq "win del" "$("$JA" list|awk -v w="$W" '$1==w{print $1}')" ""

echo "[2] addresses"
W=$(fresh t2 $'one\ntwo\nthree\nfour\nfive\n')
eq "line 3"       "$("$JA" -w "$W" print '3')" "three"
eq "regex /t.o/"  "$("$JA" -w "$W" print '/t.o/')" "two"
eq "0,\$ 5 lines" "$("$JA" -w "$W" print '0,$'|wc -l)" "5"
eq "3,4 range"    "$("$JA" -w "$W" print '3,4')" $'three\nfour'
eq "/two/+1"      "$("$JA" -w "$W" print '/two/+1')" "three"
eq "4-1 back"     "$("$JA" -w "$W" print '4-1')" "three"
eq "#0,#3"        "$("$JA" -w "$W" print '#0,#3')" "one"
eq "\$ = eof"     "$("$JA" -w "$W" find '$')" "24 24"
delwin "$W"

echo "[3] big window (addr read-offset fix)"
W=$(mkwin t3)
{ i=1; while [ $i -le 5000 ]; do echo "line $i content"; i=$((i+1)); done; } \
  | { exec 9<>"$J/$W/body"; cat >&9; exec 9>&-; }
eq "find last"    "$("$JA" -w "$W" find '/line 5000 content$/')" "88875 88892"
eq "print 5000"   "$("$JA" -w "$W" print '5000')" "line 5000 content"
eq "print 1"      "$("$JA" -w "$W" print '1')" "line 1 content"
delwin "$W"

echo "[4] deletion + the zero-length-write gap"
W=$(fresh t4 abcdef)
"$JA" -w "$W" replace '#1,#4' ''; eq "delete middle (rmw)" "$(body "$W")" "aef"
out=$("$JA" -w "$W" replace '0,$' '' 2>&1); rc=$?
eq "delete-all refused" "$rc" "1"; has "refusal msg" "$out" "cannot delete the entire body"
delwin "$W"

echo "[5] run: ctl vocab + tag words"
W=$(fresh t5 'abc def')
"$JA" -w "$W" run name jt-name; eq "run name" "$(awk '{print $1}' "$J/$W/tag")" "jt-name"
tf=/tmp/jacme-t5-$$.txt; rm -f "$tf"; W2=$(fresh t5b ''); "$JA" -w "$W2" run name "$tf"
"$JA" -w "$W2" insert '0' PUTDATA; "$JA" -w "$W2" run Put
eq "run Put writes file" "$(cat "$tf" 2>/dev/null)" "PUTDATA"; rm -f "$tf"
W3=$(mkwin t5c); "$JA" -w "$W3" run Del; sleep 0.3
eq "run Del closes" "$("$JA" list|awk -v w="$W3" '$1==w{print $1}')" ""
"$JA" -w "$W" run Newcol >/dev/null 2>&1; eq "run bad cmd rc" "$?" "1"
delwin "$W"; delwin "$W2"

echo "[6] send (button-2 execute)"
W=$(fresh t6 $'echo JT_OK_42\n')
"$JA" -w "$W" send '0,$'; sleep 0.6
got=$(for i in $(9p -a "$A" read index|awk '{print $1}'); do t=$(9p -a "$A" read "$i/tag" 2>/dev/null); case "$t" in *Errors*) 9p -a "$A" read "$i/body";; esac; done | grep -o JT_OK_42 | head -1)
eq "send executes" "$got" "JT_OK_42"
delwin "$W"

echo "[6b] primary-window workflow"
[ -n "${winid:-}" ] || { echo "  (skipped: no primary \$winid)"; }
if [ -n "${winid:-}" ]; then
  "$JA" close-others >/dev/null
  a=$("$JA" open wfA); b=$("$JA" open wfB)
  eq "open returns id A" "$([ -n "$a" ] && echo ok)" "ok"
  eq "open returns id B" "$([ -n "$b" ] && echo ok)" "ok"
  "$JA" close "$winid" >/dev/null 2>&1; eq "close refuses primary" "$?" "1"
  "$JA" close "$a" >/dev/null 2>&1;     eq "close task window"    "$?" "0"
  eq "A gone" "$("$JA" list|awk -v w="$a" '$1==w{print $1}')" ""
  eq "B still open" "$("$JA" list|awk -v w="$b" '$1==w{print $1}')" "$b"
  "$JA" close-others >/dev/null
  eq "close-others keeps primary" "$("$JA" list|awk '{print $1}'|tr '\n' ' ')" "$winid "
fi

echo "[7] literal text, unicode, targeting, errors"
for txt in '$HOME' 'a%b' 'back\slash' 'a.b*c?d' 'a/b' 'x&y'; do
  W=$(fresh t7 "$txt"); eq "literal: $txt" "$(body "$W")" "$txt"; delwin "$W"
done
W=$(fresh t8 $'café ☕\n日本語\n')
eq "unicode print" "$("$JA" -w "$W" print '/café/')" "café"
eq "cjk select"   "$("$JA" -w "$W" select '/日本語/';  "$JA" -w "$W" sel)" "日本語"
eq "env JACME_WIN" "$(JACME_WIN=$W "$JA" print '/café/')" "café"
delwin "$W"
"$JA" -w 999999 print '0,$' >/dev/null 2>&1; eq "bad window rc" "$?" "1"
out=$(JACME_MNT=/tmp/jm-$$ NAMESPACE=/tmp/ns.nope "$JA" list 2>&1); eq "no acme rc" "$?" "1"
has "no acme msg" "$out" "no acme 9P service"

echo
echo "PASS=$pass FAIL=$fail"
# cleanup any stray +Errors windows from send
for id in $(9p -a "$A" read index|awk '{print $1}'); do
  t=$(9p -a "$A" read "$id/tag" 2>/dev/null)
  case "$t" in *Errors*) delwin "$id";; esac
done
[ "$fail" = 0 ]
