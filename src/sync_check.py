"""Task 1 check: are the eight cameras in step? (our own 2D detector only; no Theia3D value is read)

For each target camera c and frame shift s: triangulate each joint at frame i from the other seven cameras
(weighted DLT, keypoints with score >= SCORE_MIN, at least MIN_VIEWS views), project it into camera c and
compare with camera c's detection at frame i + s. The shift with the smallest median pixel error is camera c's
lag (positive = camera c's frame i + s shows what the others show at frame i, i.e. camera c runs behind by s).
A parabola through the minimum and its neighbours gives a fractional value. One round only: a second round
that re-triangulated with the other cameras' lags drifted all cameras together and missed a planted -2
(tried 2026-11-30). A camera that is really off leaks into the others' estimates (planted +3 on camera 21
moved the others by -0.6 to -1.6), so a lag is read relative to the rest.
Two settings, both reported: "arms" (COCO elbows + wrists 7-10, frames 900-999) is the primary one, because
the arm moves several pixels per frame there and the error-vs-shift curve has a sharp minimum; "body"
(COCO 5-16, frames 850-1049) is flatter. The arms setting was chosen after seeing the body curves (2026-11-30).
--plant CAM:SHIFT moves one camera's keypoints by SHIFT frames first; the check must then report that lag.

usage: python src/sync_check.py [--out results/sync] [--plant 21:3]
"""
import argparse
import json
from pathlib import Path

import numpy as np

import rig

SCORE_MIN = 0.5
MIN_VIEWS = 3
SETTINGS = {"arms": ([7, 8, 9, 10], (900, 999)), "body": (list(range(5, 17)), (850, 1049))}
JOINTS, WINDOW = SETTINGS["body"]
SHIFTS = list(range(-8, 9))


def load_kp(kpdir="results/kp2d"):
    kp, sc, frames = {}, {}, None
    for c in rig.CAMERAS:
        d = np.load(Path(kpdir) / f"cam{c}.npz")
        kp[c], sc[c] = d["keypoints"].astype(float), d["scores"].astype(float)
        if frames is None:
            frames = d["frames"]
        elif not np.array_equal(frames, d["frames"]):
            raise SystemExit(f"cam{c}: frame list differs")
    return kp, sc, frames


def plant(kp, sc, cam, shift):
    """Camera `cam` then shows at frame i what it really showed at frame i - shift (edges padded)."""
    kp, sc = dict(kp), dict(sc)
    idx = np.clip(np.arange(len(kp[cam])) - shift, 0, len(kp[cam]) - 1)
    kp[cam], sc[cam] = kp[cam][idx], sc[cam][idx]
    return kp, sc


def loo_errors(P, kp, sc, frames, target, lags, window=WINDOW, shifts=SHIFTS, joints=None):
    """Median px error of camera `target` against the other cameras' triangulation, per shift.
    lags: {camera: integer lag} applied to the other cameras (their frame i + lag is used)."""
    f0 = int(frames[0])
    others = [c for c in P if c != target]
    errs = {s: [] for s in shifts}
    for f in range(window[0], window[1] + 1):
        for j in (JOINTS if joints is None else joints):
            Ps, xs, ws = [], [], []
            for c in others:
                i = f + lags.get(c, 0) - f0
                if 0 <= i < len(frames) and sc[c][i, j] >= SCORE_MIN:
                    Ps.append(P[c]); xs.append(kp[c][i, j]); ws.append(sc[c][i, j])
            if len(Ps) < MIN_VIEWS:
                continue
            X = rig.triangulate(Ps, xs, ws)
            x = rig.project(P[target], X)
            for s in shifts:
                i = f + s - f0
                if 0 <= i < len(frames) and sc[target][i, j] >= SCORE_MIN:
                    errs[s].append(float(np.linalg.norm(x - kp[target][i, j])))
    return {s: (float(np.median(v)) if v else float("nan"), len(v)) for s, v in errs.items()}


def best_shift(table):
    """Integer argmin and parabola-refined fractional shift from {shift: (median, n)}."""
    s = sorted(table)
    m = np.array([table[k][0] for k in s])
    k = int(np.nanargmin(m))
    frac = float(s[k])
    if 0 < k < len(s) - 1:
        a, b, c = m[k - 1], m[k], m[k + 1]
        den = a - 2 * b + c
        if den > 0:
            frac = s[k] + 0.5 * (a - c) / den
    return s[k], frac


def all_view_residuals(P, kp, sc, frames, lags, window=WINDOW, joints=None):
    """Median reprojection px per camera when every camera (lags applied) is used in the triangulation."""
    f0 = int(frames[0])
    res = {c: [] for c in P}
    for f in range(window[0], window[1] + 1):
        for j in (JOINTS if joints is None else joints):
            use = [c for c in P if 0 <= f + lags.get(c, 0) - f0 < len(frames)
                   and sc[c][f + lags.get(c, 0) - f0, j] >= SCORE_MIN]
            if len(use) < MIN_VIEWS + 1:
                continue
            X = rig.triangulate([P[c] for c in use], [kp[c][f + lags.get(c, 0) - f0, j] for c in use],
                                [sc[c][f + lags.get(c, 0) - f0, j] for c in use])
            for c in use:
                res[c].append(float(np.linalg.norm(rig.project(P[c], X) - kp[c][f + lags.get(c, 0) - f0, j])))
    return {c: float(np.median(v)) for c, v in res.items()}


def estimate(P, kp, sc, frames, joints, window, log=print):
    """Leave-one-out lag of every camera against the other seven (no lags applied). Returns (lags, report)."""
    lags, rep = {}, {}
    for c in sorted(P):
        t = loo_errors(P, kp, sc, frames, c, {}, window, joints=joints)
        i, fr = best_shift(t)
        lags[c] = (i, fr)
        log(f"  cam{c}: lag {i:+d} (fractional {fr:+.2f}), median px at 0 = {t[0][0]:.2f}, at lag = {t[i][0]:.2f}")
        rep[f"cam{c}"] = {"lag": i, "lag_fractional": round(fr, 3),
                          "median_px_by_shift": {str(s): round(v[0], 3) for s, v in t.items()},
                          "n_by_shift": {str(s): v[1] for s, v in t.items()}}
    return lags, rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/sync")
    ap.add_argument("--plant", default="")
    a = ap.parse_args()
    P = rig.load()
    kp, sc, frames = load_kp()
    out = {"score_min": SCORE_MIN, "min_views": MIN_VIEWS, "shifts": [SHIFTS[0], SHIFTS[-1]],
           "obp_commit": rig.OBP_COMMIT, "plant": a.plant or None, "settings": {}}
    if a.plant:
        cam, shift = map(int, a.plant.split(":"))
        kp, sc = plant(kp, sc, cam, shift)
    for name, (joints, window) in SETTINGS.items():
        print(name, joints, window, flush=True)
        lags, rep = estimate(P, kp, sc, frames, joints, window)
        out["settings"][name] = {
            "joints_coco": joints, "window": list(window), "cameras": rep,
            "all_view_median_px_no_lag": {f"cam{c}": round(v, 3) for c, v in
                                          all_view_residuals(P, kp, sc, frames, {}, window, joints).items()},
            "all_view_median_px_with_lags": {f"cam{c}": round(v, 3) for c, v in
                                             all_view_residuals(P, kp, sc, frames, {c: v[0] for c, v in lags.items()},
                                                                window, joints).items()}}
        print("  all-view median px, no lag:", out["settings"][name]["all_view_median_px_no_lag"])
    name = "sync_check.json" if not a.plant else f"sync_check_plant_{a.plant.replace(':', '_')}.json"
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / name).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
