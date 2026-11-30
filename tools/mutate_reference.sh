#!/bin/bash
# Plant known defects in src/reference3d.py one at a time; each must make tests/test_reference3d.py fail.
set -u
REPO=$(cd "$(dirname "$0")/.." && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
bad=0
run(){
  rm -rf "$TMP/r"; cp -r "$REPO" "$TMP/r"; sed -i "$2" "$TMP/r/src/reference3d.py"
  if cmp -s "$REPO/src/reference3d.py" "$TMP/r/src/reference3d.py"; then echo "$1: NOT APPLIED"; bad=1; return; fi
  if (cd "$TMP/r" && python -m pytest -q -x tests/test_reference3d.py >/dev/null 2>&1); then echo "$1: SURVIVED"; bad=1; else echo "$1: caught"; fi
}
run no_ransac 's/inl = err <= inlier_px$/inl = err >= 0/'
run inlier_flip 's/inl = err <= inlier_px  # one/inl = err > inlier_px  # one/'
run no_min_check 's/^MIN_INLIERS = 3/MIN_INLIERS = 0/'
run score_filter 's/if sc\[c\]\[t, j\] >= score_min/if sc[c][t, j] >= 0/'
exit $bad
