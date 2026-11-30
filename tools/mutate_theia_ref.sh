#!/bin/bash
# Plant known defects in src/theia_ref.py one at a time; each must make tests/test_theia_ref.py fail.
set -u
REPO=$(cd "$(dirname "$0")/.." && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
bad=0
run(){
  rm -rf "$TMP/r"; cp -r "$REPO" "$TMP/r"; sed -i "$2" "$TMP/r/src/theia_ref.py"
  if cmp -s "$REPO/src/theia_ref.py" "$TMP/r/src/theia_ref.py"; then echo "$1: NOT APPLIED"; bad=1; return; fi
  if (cd "$TMP/r" && python -m pytest -q -x tests/test_theia_ref.py >/dev/null 2>&1); then echo "$1: SURVIVED"; bad=1; else echo "$1: caught"; fi
}
run up_sign 's/out\[("+" if sgn > 0 else "-") + name\]/out[("-" if sgn > 0 else "+") + name]/'
run vertical_in_path 's/horiz = \[i for i in range(3) if i != up\]/horiz = [0, 1, 2]/'
run lead_min 's/return max(d, key=d.get)/return min(d, key=d.get)/'
exit $bad
