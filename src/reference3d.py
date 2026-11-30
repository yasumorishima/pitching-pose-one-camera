"""R2 and R2-c: multi-camera 3D reference from our own 2D detections (RANSAC over camera pairs + weighted DLT).

R2   = all eight cameras.  R2-c = the seven cameras other than c (what one view loses by geometry alone).
Per frame and COCO joint: views with score >= SCORE_MIN are candidates. Every candidate pair is a hypothesis
(two-view DLT); its inliers are the candidates whose reprojection error is <= INLIER_PX. The hypothesis with the
most inliers wins (tie: smaller median inlier error); the point is re-fitted on its inliers with
`rig.triangulate` (score-weighted). Fewer than MIN_INLIERS inliers -> NaN. Camera lags are taken as 0: the
task-1 sync check found every camera within 0.7 frame of the others (results/sync).
Units: metres, camera-19 frame of the OBP provisional rig (not Theia's lab frame). No Theia3D value is read.
Declared 2026-11-30 before any comparison with R1: SCORE_MIN, INLIER_PX, MIN_INLIERS below.

usage: python src/reference3d.py [--out results/r2] [--plant CAM:DX]   (DX px added to one camera's x, test only)
"""
import argparse
import itertools
import json
from pathlib import Path

import numpy as np

import rig
import sync_check

SCORE_MIN = 0.5
INLIER_PX = 15.0
MIN_INLIERS = 3


def ransac_point(Ps, xs, w, inlier_px=INLIER_PX, min_inliers=MIN_INLIERS):
    """Ps: list of 3x4, xs: (n, 2), w: (n,). Returns (X or NaN(3), inlier mask (n,), median inlier px)."""
    n = len(Ps)
    best = None
    for i, j in itertools.combinations(range(n), 2):
        X = rig.triangulate([Ps[i], Ps[j]], xs[[i, j]], w[[i, j]])
        err = np.array([np.linalg.norm(rig.project(P, X) - x) for P, x in zip(Ps, xs)])
        inl = err <= inlier_px
        key = (int(inl.sum()), -float(np.median(err[inl])) if inl.any() else -np.inf)
        if best is None or key > best[0]:
            best = (key, inl)
    if best is None or best[0][0] < min_inliers:
        return np.full(3, np.nan), np.zeros(n, bool), float("nan")
    inl = best[1]
    X = rig.triangulate([P for P, k in zip(Ps, inl) if k], xs[inl], w[inl])
    err = np.array([np.linalg.norm(rig.project(P, X) - x) for P, x in zip(Ps, xs)])
    inl = err <= inlier_px  # one refinement of the inlier set
    if inl.sum() < min_inliers:
        return np.full(3, np.nan), inl, float("nan")
    X = rig.triangulate([P for P, k in zip(Ps, inl) if k], xs[inl], w[inl])
    err = np.array([np.linalg.norm(rig.project(P, X) - x) for P, x in zip(Ps, xs)])
    return X, inl, float(np.median(err[inl]))


def reconstruct(P, kp, sc, cams, score_min=SCORE_MIN):
    """kp[c]: (T, J, 2), sc[c]: (T, J). Returns X (T, J, 3), inliers (T, J, len(cams)) bool, resid (T, J)."""
    T, J = kp[cams[0]].shape[:2]
    X = np.full((T, J, 3), np.nan)
    inl = np.zeros((T, J, len(cams)), bool)
    res = np.full((T, J), np.nan)
    for t in range(T):
        for j in range(J):
            use = [k for k, c in enumerate(cams) if sc[c][t, j] >= score_min]
            if len(use) < 2:
                continue
            Ps = [P[cams[k]] for k in use]
            xs = np.array([kp[cams[k]][t, j] for k in use])
            w = np.array([sc[cams[k]][t, j] for k in use])
            Xj, m, r = ransac_point(Ps, xs, w)
            X[t, j], res[t, j] = Xj, r
            inl[t, j, use] = m
    return X, inl, res


def summary(X, inl, res, cams):
    ok = ~np.isnan(X[..., 0])
    return {"cameras": cams, "points_defined_pct": round(100 * float(ok.mean()), 1),
            "median_inlier_residual_px": round(float(np.nanmedian(res)), 2),
            "median_inlier_views": float(np.median(inl.sum(-1)[ok])) if ok.any() else None,
            "inlier_pct_by_camera": {str(c): round(100 * float(inl[..., k][ok].mean()), 1) for k, c in enumerate(cams)}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/r2")
    ap.add_argument("--plant", default=None)
    a = ap.parse_args()
    P = rig.load()
    kp, sc, frames = sync_check.load_kp()
    if a.plant:
        c, dx = a.plant.split(":")
        kp[int(c)] = kp[int(c)].copy()
        kp[int(c)][..., 0] += float(dx)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    report = {"declared": {"SCORE_MIN": SCORE_MIN, "INLIER_PX": INLIER_PX, "MIN_INLIERS": MIN_INLIERS, "lags": 0},
              "frames": [int(frames[0]), int(frames[-1])], "plant": a.plant, "sets": {}}
    sets = [("all", rig.CAMERAS)]
    if not a.plant:  # a plant only checks R2 (all cameras)
        sets += [(f"minus{c}", [d for d in rig.CAMERAS if d != c]) for c in rig.CAMERAS]
    for name, cams in sets:
        X, inl, res = reconstruct(P, kp, sc, cams)
        if not a.plant:
            np.savez_compressed(out / f"r2_{name}.npz", X=X.astype(np.float32), inliers=inl,
                                residual_px=res.astype(np.float32), frames=frames, cameras=np.array(cams))
        report["sets"][name] = summary(X, inl, res, cams)
        print(name, report["sets"][name], flush=True)
    (out / ("summary.json" if not a.plant else f"plant_{a.plant.replace(':', '_')}.json")).write_text(
        json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    main()
