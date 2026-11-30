#!/bin/bash
# Plant known defects in src/score.py one at a time; each must make tests/test_score.py fail.
set -u
REPO=$(cd "$(dirname "$0")/.." && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
bad=0
run(){
  rm -rf "$TMP/r"; mkdir "$TMP/r"; cp -r "$REPO/src" "$REPO/tests" "$TMP/r/"; sed -i "$2" "$TMP/r/src/score.py"
  if cmp -s "$REPO/src/score.py" "$TMP/r/src/score.py"; then echo "$1: NOT APPLIED"; bad=1; return; fi
  if (cd "$TMP/r" && python -m pytest -q -x tests/test_score.py >/dev/null 2>&1); then echo "$1: SURVIVED"; bad=1; else echo "$1: caught"; fi
}
run filter_one_pass 's/y = _lfilter(b, a, _lfilter(b, a, zp)\[::-1\])\[::-1\]\[p:p + len(z)\]/y = _lfilter(b, a, zp)[p:p + len(z)]/'
run nan_not_restored 's/    y\[bad\] = np.nan/    pass/'
run umeyama_no_reflection_fix 's/d\[2, 2\] = np.sign(np.linalg.det(U) \* np.linalg.det(Vt))/d[2, 2] = 1.0/'
run sim_no_scale 's/return {k: s \* v @ R.T + t for k, v in J.items()}/return {k: v @ R.T + t for k, v in J.items()}/'
run rmse_window 's/    w = (frames >= lo) \& (frames <= hi)\n    k = /XX/; s/ok = w \& np.isfinite(e)/ok = np.isfinite(e)/'
run event_pm 's/near = e\[max(0, i - k):i + k + 1\]/near = e[i:i + 1]/'
run r1_offset_ignored 's/J\[f"{n}_{s}"\] = np.stack(\[np.interp(c3d_index, t, v\[:, i\])/J[f"{n}_{s}"] = np.stack([np.interp(np.round(c3d_index), t, v[:, i])/'
run score_mask 's/X\[sc < score_min\] = np.nan/X[sc < 0] = np.nan/'
exit $bad
