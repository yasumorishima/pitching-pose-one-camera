"""Frozen scoring: one camera (A2D, A3D) vs R1 (Theia3D) and R2-c (7-camera triangulation), plus the floor R2 vs R1.

Every number that can change a result is in FREEZE below and was fixed before any single-view measure was compared
with a reference (CLAUDE.md discipline 1-2). Later changes go to AMENDMENTS.md with both results.

Sources, all on video frame indices (0-based decoder index):
  A2D_c  results/kp2d/cam{c}.npz, image pixels; a joint below KP_SCORE_MIN -> NaN. Vertical = image up (0, -1).
  A3D_c  MotionBERT-Lite lift of the same keypoints (src/lift3d.py), interpolated to every frame; lifter frame has
         x, y along the image axes (y down) -> up = (0, -1, 0) (the same "image vertical" assumption as A2D).
  R1     Theia joint centres (src/theia_ref.py), lab frame, up = +Z; C3D index = video index + offset (fractional
         offsets by linear interpolation).
  R2/R2-c results/r2 (camera-19 frame) moved into Theia's lab frame by ONE similarity transform fitted from R2 (all
         cameras) to R1 over FIT_FRAMES on the 12 limb joints at the primary offset; the same transform is applied
         to every R2-c. So R2 takes only its orientation, scale and origin from R1. up = +Z.
Each 3D source uses its own throw direction (rear -> lead ankle, horizontal, at its own foot-contact frame).
Filter: zero-phase 2nd-order Butterworth low-pass, FILTER_HZ at 360 Hz, applied to joint positions of every source
(Theia also smooths internally at 30 Hz). NaN gaps are bridged linearly for filtering and put back afterwards.
Primary metric: RMSE of each measure's time series over TS_FRAMES (frames where both are defined; n reported).
Secondary: event values at foot contact and release; sensitivity: events +-2 frames (max |error|), release 950
(OBP's statement), offsets 0 / +0.5 / +1.
Gates: R2 vs R1 median joint residual after the similarity fit <= GATE_R2_M (else stop); lifter bone-length CV
(gate e) reported per camera; it failed on the dev cameras before the freeze and A3D is reported with that flag
(owner's choice (i), 2026-11-30).

usage: python src/score.py [--dry-run]   (--dry-run: dev cameras' A2D/A3D measures only, no reference read)
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import measures  # noqa: E402

FREEZE = {
    "arm": "l",  # throwing arm (results/throwing_arm.json); lead leg = right
    "release_video": 975,
    "release_obp_video": 950,
    "foot_contact_video": 861,  # results/r1/r1_checks.json, offset +1
    "event_sensitivity_frames": 2,
    "c3d_offsets": [1.0, 0.0, 0.5],  # first = primary
    "ts_frames": [800, 1099],
    "fit_frames": [800, 1099],
    "filter_hz": 20.0,
    "fs": 360.0,
    "kp_score_min": 0.3,
    "gate_r2_m": 0.05,
    "layback_min_flexion_deg": 30.0,
    "scoring_cameras": [15, 16, 18, 19, 20, 22],
    "dev_cameras": [17, 21],
    "detector": {"model": "rtmlib 0.0.16 Body balanced (results/kp2d/meta.json)",
                 "rtmpose-m_simcc-body7_pt-body7_420e-256x192-e48f03d0_20230504.onnx":
                     "5c0a4bf67953e6d2ac43ce15e77dc9d5d354ae18430a47d2c5963a7bc5683e3c",
                 "yolox_m_8xb8-300e_humanart-c2c7a14a.onnx":
                     "3dea6513388889f0fff4b77bf7a26013600321b9eb9ceb0e9a400a82572f5f23"},
    "lifter": "src/lift3d.py (HF_REV, sha256, STRIDE 7, window 700-1199, BONE_CV_MAX 0.10)",
    "r2": "src/reference3d.py (score >= 0.5, inlier <= 15 px, >= 3 views, lags 0)",
}
NAMES = ["shoulder", "elbow", "wrist", "hip", "knee", "ankle"]
COCO = {"shoulder": (5, 6), "elbow": (7, 8), "wrist": (9, 10), "hip": (11, 12), "knee": (13, 14), "ankle": (15, 16)}
H36M = {"shoulder": (11, 14), "elbow": (12, 15), "wrist": (13, 16), "hip": (4, 1), "knee": (5, 2), "ankle": (6, 3)}
M2D = ["stride", "knee_flexion", "elbow_flexion", "trunk_tilt", "arm_slot"]
M3D = M2D + ["hip_shoulder_separation", "layback_proxy"]


# ---------- filter ----------
def butter2(fc, fs):
    k = np.tan(np.pi * fc / fs)
    n = 1 / (1 + np.sqrt(2) * k + k * k)
    b = np.array([k * k, 2 * k * k, k * k]) * n
    a = np.array([1.0, 2 * (k * k - 1) * n, (1 - np.sqrt(2) * k + k * k) * n])
    return b, a


def _lfilter(b, a, x):
    y = np.zeros_like(x)
    x1 = x2 = y1 = y2 = x[0]  # start in steady state at the first sample
    for i, xi in enumerate(x):
        yi = b[0] * xi + b[1] * x1 + b[2] * x2 - a[1] * y1 - a[2] * y2
        x2, x1, y2, y1 = x1, xi, y1, yi
        y[i] = yi
    return y


def filtfilt(x, fc, fs, pad=60):
    """Zero-phase Butterworth low-pass of a 1-D series with odd reflection padding; NaNs bridged then restored."""
    x = np.asarray(x, float)
    bad = np.isnan(x)
    if bad.all():
        return x.copy()
    t = np.arange(len(x))
    z = np.interp(t, t[~bad], x[~bad])
    p = min(pad, len(z) - 1)
    zp = np.concatenate([2 * z[0] - z[p:0:-1], z, 2 * z[-1] - z[-2:-p - 2:-1]])
    b, a = butter2(fc, fs)
    y = _lfilter(b, a, _lfilter(b, a, zp)[::-1])[::-1][p:p + len(z)]
    y[bad] = np.nan
    return y


def smooth(J, fc=None, fs=None):
    fc = FREEZE["filter_hz"] if fc is None else fc
    fs = FREEZE["fs"] if fs is None else fs
    return {k: np.stack([filtfilt(v[:, i], fc, fs) for i in range(v.shape[1])], 1) for k, v in J.items()}


# ---------- joints ----------
def joints_from_index(X, table):
    """X (T, K, D) -> measures' joint dict (left index first in `table`)."""
    J = {}
    for n, (li, ri) in table.items():
        J[f"{n}_l"], J[f"{n}_r"] = X[:, li].astype(float), X[:, ri].astype(float)
    return J


def joints_from_coco(kp, sc, score_min):
    X = kp.astype(float).copy()
    X[sc < score_min] = np.nan
    return joints_from_index(X, COCO)


def joints_from_r1(R, c3d_index):
    """R: dict from theia_ref.load (keys like elbow_left), sampled at fractional C3D indices."""
    t = np.arange(len(R["head"]))
    J = {}
    for n in NAMES:
        for s, side in (("l", "left"), ("r", "right")):
            v = R[f"{n}_{side}"]
            J[f"{n}_{s}"] = np.stack([np.interp(c3d_index, t, v[:, i]) for i in range(3)], 1)
    return J


def umeyama(src, dst):
    mu_s, mu_d = src.mean(0), dst.mean(0)
    S, D = src - mu_s, dst - mu_d
    U, sig, Vt = np.linalg.svd(D.T @ S / len(src))
    d = np.eye(3)
    d[2, 2] = np.sign(np.linalg.det(U) * np.linalg.det(Vt))
    R = U @ d @ Vt
    s = np.trace(np.diag(sig) @ d) / (S ** 2).sum() * len(src)
    return s, R, mu_d - s * R @ mu_s


def apply_sim(J, s, R, t):
    return {k: s * v @ R.T + t for k, v in J.items()}


def fit_r2_to_r1(J2, J1):
    """Similarity from R2 to R1 over all limb joints and frames where both are finite; median residual (m)."""
    a = np.concatenate([J2[k] for k in sorted(J2)])
    b = np.concatenate([J1[k] for k in sorted(J1)])
    ok = np.isfinite(a).all(1) & np.isfinite(b).all(1)
    s, R, t = umeyama(a[ok], b[ok])
    res = np.linalg.norm(s * a[ok] @ R.T + t - b[ok], axis=1)
    return (s, R, t), float(np.median(res)), int(ok.sum())


# ---------- measures ----------
def measure_series(J, kind, fc_idx, up=None):
    """kind '2d' or '3d'. fc_idx = row of foot contact in J (for the throw direction). Returns {name: (T,)}."""
    arm = FREEZE["arm"]
    out = {"stride": measures.stride(J, arm), "knee_flexion": measures.knee_flexion(J, arm),
           "elbow_flexion": measures.elbow_flexion(J, arm)}
    if kind == "2d":
        out["trunk_tilt"] = measures.trunk_tilt(J, arm)
        out["arm_slot"] = measures.arm_slot(J, arm)
        return out
    d = measures.throw_direction(J, arm, up, fc_idx)
    out["trunk_tilt"] = measures.trunk_tilt(J, arm, up, d)
    out["arm_slot"] = measures.arm_slot(J, arm, up, d)
    out["hip_shoulder_separation"] = measures.hip_shoulder_separation(J, up)
    out["layback_proxy"] = measures.layback_proxy(J, arm, FREEZE["layback_min_flexion_deg"])
    return out


def compare(S, T, frames, names):
    """S, T: {name: series on `frames`}. RMSE over ts_frames, event errors with sensitivity."""
    lo, hi = FREEZE["ts_frames"]
    w = (frames >= lo) & (frames <= hi)
    k = FREEZE["event_sensitivity_frames"]
    res = {}
    for n in names:
        e = S[n] - T[n]
        ok = w & np.isfinite(e)
        row = {"rmse": round(float(np.sqrt(np.mean(e[ok] ** 2))), 3) if ok.any() else None, "n": int(ok.sum())}
        for ev, f in (("fc", FREEZE["foot_contact_video"]), ("release", FREEZE["release_video"]),
                      ("release950", FREEZE["release_obp_video"])):
            i = int(np.flatnonzero(frames == f)[0])
            row[f"{ev}_source"] = None if np.isnan(S[n][i]) else round(float(S[n][i]), 2)
            row[f"{ev}_target"] = None if np.isnan(T[n][i]) else round(float(T[n][i]), 2)
            row[f"{ev}_error"] = None if np.isnan(e[i]) else round(float(e[i]), 2)
            near = e[max(0, i - k):i + k + 1]
            row[f"{ev}_max_abs_error_pm{k}"] = round(float(np.nanmax(np.abs(near))), 2) if np.isfinite(near).any() else None
        res[n] = row
    return res


# ---------- sources ----------
VF = np.arange(700, 1198)  # common video frames: kp2d 700-1199 and the lifted range 700-1197


def a2d(c):
    d = np.load(f"results/kp2d/cam{c}.npz")
    i = np.searchsorted(d["frames"], VF)
    J = smooth(joints_from_coco(d["keypoints"][i], d["scores"][i], FREEZE["kp_score_min"]))
    return measure_series(J, "2d", None)


def a3d(c, model, root):
    import lift3d
    d = np.load(f"results/kp2d/cam{c}.npz")
    frames = d["frames"]
    sel = np.flatnonzero((frames >= lift3d.WINDOW[0]) & (frames <= lift3d.WINDOW[1]))[::lift3d.STRIDE]
    x = lift3d.normalise(lift3d.coco_to_h36m(d["keypoints"][sel].astype(float), d["scores"][sel].astype(float)))
    y = lift3d.lift(model, root, x)
    cv = lift3d.bone_cv(y)
    full = np.stack([[np.interp(VF, frames[sel], y[:, j, k]) for k in range(3)] for j in range(17)]).transpose(2, 0, 1)
    J = smooth(joints_from_index(full, H36M))
    fc = int(np.flatnonzero(VF == FREEZE["foot_contact_video"])[0])
    S = measure_series(J, "3d", fc, up=np.array([0.0, -1.0, 0.0]))
    return S, {k: round(v, 4) for k, v in cv.items()}, all(v <= lift3d.BONE_CV_MAX for v in cv.values())


def r1_joints(R, offset):
    return joints_from_r1(R, VF + offset)


def r2_joints(name):
    d = np.load(f"results/r2/r2_{name}.npz")
    i = np.searchsorted(d["frames"], VF)
    return joints_from_index(d["X"][i].astype(float), COCO)


def series3d(J):
    fc = int(np.flatnonzero(VF == FREEZE["foot_contact_video"])[0])
    return measure_series(smooth(J), "3d", fc, up=np.array([0.0, 0.0, 1.0]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out", default="results/score")
    a = ap.parse_args()
    import lift3d
    root = lift3d.fetch()
    model = lift3d.load_model(root)
    out = Path(a.out)
    if a.dry_run:  # no reference is read
        rep = {}
        for c in FREEZE["dev_cameras"]:
            S2 = a2d(c)
            S3, cv, ok = a3d(c, model, root)
            ev = {}
            for tag, S in (("A2D", S2), ("A3D", S3)):
                for n, v in S.items():
                    ev[f"{tag} {n}"] = {f: (None if np.isnan(v[VF == f][0]) else round(float(v[VF == f][0]), 1))
                                        for f in (FREEZE["foot_contact_video"], FREEZE["release_video"])}
            rep[c] = ev
        print(json.dumps(rep, indent=1))
        return
    import theia_ref
    R = theia_ref.load("work/theia.c3d")
    off0 = FREEZE["c3d_offsets"][0]
    J1 = r1_joints(R, off0)
    J2 = r2_joints("all")
    lo, hi = FREEZE["fit_frames"]
    w = (VF >= lo) & (VF <= hi)
    sim, med, n = fit_r2_to_r1({k: v[w] for k, v in J2.items()}, {k: v[w] for k, v in J1.items()})
    report = {"freeze": FREEZE, "gate_r2_vs_r1": {"median_residual_m": round(med, 4), "n": n,
                                                   "pass": med <= FREEZE["gate_r2_m"], "scale": round(float(sim[0]), 4)}}
    out.mkdir(parents=True, exist_ok=True)
    if med > FREEZE["gate_r2_m"]:
        (out / "score.json").write_text(json.dumps(report, indent=1) + "\n")
        raise SystemExit(f"gate R2 vs R1 failed: median {med:.3f} m > {FREEZE['gate_r2_m']} m; stop")
    T1 = {off: series3d(r1_joints(R, off)) for off in FREEZE["c3d_offsets"]}
    T2all = series3d(apply_sim(J2, *sim))
    report["floor_r2_vs_r1"] = {f"offset_{off:+.1f}": compare(T2all, T1[off], VF, M3D) for off in T1}
    report["cameras"] = {}
    for c in FREEZE["scoring_cameras"] + FREEZE["dev_cameras"]:
        T2c = series3d(apply_sim(r2_joints(f"minus{c}"), *sim))
        S2 = a2d(c)
        S3, cv, ok = a3d(c, model, root)
        report["cameras"][str(c)] = {
            "role": "dev" if c in FREEZE["dev_cameras"] else "scored",
            "A2D_vs_R1": {f"offset_{off:+.1f}": compare(S2, T1[off], VF, M2D) for off in T1},
            "A2D_vs_R2minus": compare(S2, T2c, VF, M2D),
            "A3D_vs_R1": {f"offset_{off:+.1f}": compare(S3, T1[off], VF, M3D) for off in T1},
            "A3D_vs_R2minus": compare(S3, T2c, VF, M3D),
            "A3D_gate_e": {"pass": ok, "bone_cv": cv}}
        print("camera", c, "done", flush=True)
    (out / "score.json").write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    main()
