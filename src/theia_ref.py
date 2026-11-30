"""R1 = Theia3D joint centres (segment origins) of the same trial, in Theia's lab frame (metres).

Reads only positions (data["rotations"][:3, 3]); no angle or measure is computed here. Segment -> COCO joint as in
OBP computer_vision/splat/obp_splat/theia.py (commit 331af0d): shoulder *_uarm, elbow *_larm, wrist *_hand,
hip *_thigh, knee *_shank, ankle *_foot. Extras: head, toes, pelvis, torso.
Checks written to results/r1/r1_checks.json:
  - which lab axis is "up": for each axis and sign, share of frames where head > pelvis > both ankles;
  - lead foot = the ankle with the longer horizontal path from video 700 to release, vs the declared one (right,
    because the throwing arm is left: results/throwing_arm.json). Over the whole window 700-1199 the rule picks the
    wrong foot (left 2.83 m vs right 1.25 m: the back foot swings through after release), so it stops at release;
  - foot contact = measures.foot_contact on the lead ankle height over the whole C3D (mm, tol 20 mm as declared in
    measures.py; the leg-lift peak is before video 700), with release = video index RELEASE_VIDEO (PLAN.md) mapped
    to the C3D by OFFSET (C3D index = video index + offset).
Joint arrays go to work/r1_joints.npz (not committed: they are close to the source data).

usage: python src/theia_ref.py [--c3d work/theia.c3d]
"""
import argparse
import json
from pathlib import Path

import ezc3d
import numpy as np

import measures

SEGMENTS = {"shoulder_left": "l_uarm", "shoulder_right": "r_uarm", "elbow_left": "l_larm", "elbow_right": "r_larm",
            "wrist_left": "l_hand", "wrist_right": "r_hand", "hip_left": "l_thigh", "hip_right": "r_thigh",
            "knee_left": "l_shank", "knee_right": "r_shank", "ankle_left": "l_foot", "ankle_right": "r_foot",
            "head": "head", "toes_left": "l_toes", "toes_right": "r_toes", "pelvis": "pelvis", "torso": "torso"}
RELEASE_VIDEO = 975
OFFSETS = (1, 0)  # primary +1 (PLAN.md), 0 as sensitivity
WINDOW_VIDEO = (700, 1199)  # same frames as results/kp2d
DECLARED_LEAD = "right"


def load(path):
    c = ezc3d.c3d(str(path))
    labels = [s.replace("_4X4", "") for s in c["parameters"]["ROTATION"]["LABELS"]["value"]]
    rot = c["data"]["rotations"]
    return {k: rot[:3, 3, labels.index(v), :].T / 1000.0 for k, v in SEGMENTS.items()}


def up_axis(J):
    """Share of frames with head > pelvis > max(ankles) along each signed lab axis."""
    out = {}
    for a, name in enumerate("XYZ"):
        for sgn in (1, -1):
            h, p = sgn * J["head"][:, a], sgn * J["pelvis"][:, a]
            f = np.maximum(sgn * J["ankle_left"][:, a], sgn * J["ankle_right"][:, a])
            out[("+" if sgn > 0 else "-") + name] = round(float(np.mean((h > p) & (p > f))), 4)
    return out


def lead_foot(J, up, lo, hi):
    """The ankle whose horizontal path length over [lo, hi] is longer."""
    horiz = [i for i in range(3) if i != up]
    d = {s: float(np.sum(np.linalg.norm(np.diff(J[f"ankle_{s}"][lo:hi + 1][:, horiz], axis=0), axis=1)))
         for s in ("left", "right")}
    return max(d, key=d.get), {k: round(v, 3) for k, v in d.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--c3d", default="work/theia.c3d")
    ap.add_argument("--out", default="results/r1")
    a = ap.parse_args()
    J = load(a.c3d)
    T = len(J["head"])
    ups = up_axis(J)
    best = max(ups, key=ups.get)
    if best != "+Z":
        raise SystemExit(f"up axis is {best}, not +Z: {ups}")
    lead, path = lead_foot(J, 2, WINDOW_VIDEO[0] + OFFSETS[0], RELEASE_VIDEO + OFFSETS[0])
    if lead != DECLARED_LEAD:
        raise SystemExit(f"lead foot from data is {lead}, declared {DECLARED_LEAD}: {path}")
    h_mm = J[f"ankle_{lead}"][:, 2] * 1000.0
    fc = {}
    for off in OFFSETS:
        rel = RELEASE_VIDEO + off
        k = measures.foot_contact(h_mm, rel)
        fc[f"offset_{off:+d}"] = {"release_c3d_index": rel, "foot_contact_c3d_index": k,
                                  "foot_contact_video_index": k - off,
                                  "leg_lift_peak_video_index": int(np.argmax(h_mm[:rel])) - off}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    report = {"frames": T, "units": "m, Theia lab frame", "up_axis_share": ups, "up": best,
              "lead_foot": lead, "ankle_horizontal_path_m_700_to_release": path,
              "release_video_index": RELEASE_VIDEO, "foot_contact": fc,
              "foot_contact_rule": "measures.foot_contact(lead ankle height mm, release), tol 20 mm, whole C3D"}
    (out / "r1_checks.json").write_text(json.dumps(report, indent=1) + "\n")
    Path("work").mkdir(exist_ok=True)
    np.savez_compressed("work/r1_joints.npz", **J)
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
