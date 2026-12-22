"""Score the A3I arm (src/mesh3d.py) next to the frozen A3D arm, as fixed in PLAN_A3I.md.

usage: python tools/score_a3i.py      -> results/score/a3i.json
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import lift3d  # noqa: E402
import mesh3d  # noqa: E402
import rig  # noqa: E402
import score  # noqa: E402
import theia_ref  # noqa: E402

LIMBS = [("shoulder", "elbow"), ("elbow", "wrist"), ("hip", "knee"), ("knee", "ankle")]
IMAGE_UP = np.array([0.0, -1.0, 0.0])


def a3i_raw(c):
    d = np.load(f"results/a3i/cam{c}.npz")
    return score.joints_from_index(d["joints"][np.searchsorted(d["frames"], score.VF)], mesh3d.TABLE)


def a3d_raw(c, model, root):
    """The joints that score.a3d() builds, before smoothing."""
    d = np.load(f"results/kp2d/cam{c}.npz")
    sel = np.flatnonzero((d["frames"] >= lift3d.WINDOW[0]) & (d["frames"] <= lift3d.WINDOW[1]))[::lift3d.STRIDE]
    x = lift3d.normalise(lift3d.coco_to_h36m(d["keypoints"][sel].astype(float), d["scores"][sel].astype(float)))
    y = lift3d.lift(model, root, x)
    full = np.stack([[np.interp(score.VF, d["frames"][sel], y[:, j, k]) for k in range(3)] for j in range(17)])
    return score.joints_from_index(full.transpose(2, 0, 1), score.H36M)


def bone_cv(J):
    out = {}
    for a, b in LIMBS:
        for s in "lr":
            n = np.linalg.norm(J[f"{a}_{s}"] - J[f"{b}_{s}"], axis=1)
            out[f"{a}-{b}_{s}"] = round(float(n.std() / n.mean()), 4)
    return out


def pa_error_cm(J, T):
    """Median and 90th percentile over the scored frames of the mean joint distance after a per-frame similarity."""
    lo, hi = score.FREEZE["ts_frames"]
    w = np.flatnonzero((score.VF >= lo) & (score.VF <= hi))
    A, B = (np.stack([X[k] for k in sorted(X)], 1)[w] for X in (J, T))
    e = []
    for a, b in zip(A, B):
        s, R, t = score.umeyama(a, b)
        e.append(np.linalg.norm(s * a @ R.T + t - b, axis=1).mean() * 100)
    return {"median": round(float(np.median(e)), 2), "p90": round(float(np.percentile(e, 90)), 2)}


def true_up(c, sim, P):
    """Theia's +Z in camera c's axes: R1 = s R2 R^T + t, and R2 is in the rig's reference (camera 19) frame."""
    M = P[c][:, :3]
    K_R = np.linalg.qr(np.linalg.inv(M))  # inv(M) = R^T K^-1 -> Q is R^T up to signs
    Rt = K_R[0] * np.sign(np.diag(K_R[1]))
    up = Rt.T @ (sim[1].T @ np.array([0.0, 0.0, 1.0]))
    return up / np.linalg.norm(up)


def main():
    R1 = theia_ref.load("work/theia.c3d")
    J1 = score.r1_joints(R1, score.FREEZE["c3d_offsets"][0])
    lo, hi = score.FREEZE["fit_frames"]
    w = (score.VF >= lo) & (score.VF <= hi)
    J2 = score.r2_joints("all")
    sim, _, _ = score.fit_r2_to_r1({k: v[w] for k, v in J2.items()}, {k: v[w] for k, v in J1.items()})
    T, Ts = score.series3d(J1), score.smooth(J1)
    fc = int(np.flatnonzero(score.VF == score.FREEZE["foot_contact_video"])[0])
    P, root = rig.load(), lift3d.fetch()
    model = lift3d.load_model(root)
    frozen = json.loads(Path("results/score/score.json").read_text())["cameras"]
    out = {"plan": "PLAN_A3I.md", "cameras": {}}
    for c in score.FREEZE["scoring_cameras"] + score.FREEZE["dev_cameras"]:
        up = true_up(c, sim, P)
        row = {"role": "dev" if c in score.FREEZE["dev_cameras"] else "scored",
               "camera_tilt_deg": round(float(np.degrees(np.arccos(up @ IMAGE_UP))), 1)}
        for arm, raw in (("A3D", a3d_raw(c, model, root)), ("A3I", a3i_raw(c))):
            J = score.smooth(raw)
            for tag, u in ((arm, IMAGE_UP), (f"{arm}_level", up)):
                row[tag] = score.compare(score.measure_series(J, "3d", fc, up=u), T, score.VF, score.M3D)
            row[f"{arm}_pa_cm"] = pa_error_cm(J, Ts)
            row[f"{arm}_bone_cv"] = bone_cv(raw)
        for m in score.M3D:  # the A3D arm here must be the frozen one
            assert row["A3D"][m]["rmse"] == frozen[str(c)]["A3D_vs_R1"]["offset_+1.0"][m]["rmse"], (c, m)
        out["cameras"][str(c)] = row
    s = [str(c) for c in score.FREEZE["scoring_cameras"]]
    out["decisions"] = {}
    for tag in ("", "_level"):
        for m in score.M3D:
            new, old = ([out["cameras"][c][f"{arm}{tag}"][m]["rmse"] for c in s] for arm in ("A3I", "A3D"))
            wins = sum(n < o for n, o in zip(new, old))
            limit = None if m == "stride" else sum(n <= 10 for n in new)
            out["decisions"][f"{m}{tag}"] = {"A3I_lower_on": wins, "better": wins >= 5, "cameras_within_10deg": limit}
    out["decisions"]["bone_gate_passes_on"] = sum(max(out["cameras"][c]["A3I_bone_cv"].values()) <= lift3d.BONE_CV_MAX
                                                  for c in s)
    Path("results/score/a3i.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
