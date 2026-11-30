#!/bin/bash
# Plant known defects in src/lift3d.py one at a time; each must make tests/test_lift3d.py fail.
set -u
REPO=$(cd "$(dirname "$0")/.." && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
bad=0
run(){
  rm -rf "$TMP/r"; mkdir "$TMP/r"; cp -r "$REPO/src" "$REPO/tests" "$TMP/r/"; sed -i "$2" "$TMP/r/src/lift3d.py"
  if cmp -s "$REPO/src/lift3d.py" "$TMP/r/src/lift3d.py"; then echo "$1: NOT APPLIED"; bad=1; return; fi
  if (cd "$TMP/r" && python -m pytest -q -x tests/test_lift3d.py >/dev/null 2>&1); then echo "$1: SURVIVED"; bad=1; else echo "$1: caught"; fi
}
run head_is_nose 's/y\[:, 10\] = (x\[:, 1\] + x\[:, 2\]) \/ 2/y[:, 10] = x[:, 0]/'
run wrist_swap 's/13: 9, 14: 6/13: 10, 14: 6/'
run cv_not_relative 's/out\[name\] = float(L.std() \/ L.mean())/out[name] = float(L.std())/'
run box_short_side 's/s = max(hi - lo)/s = min(hi - lo)/'
exit $bad
