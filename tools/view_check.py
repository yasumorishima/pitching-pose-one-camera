"""Task 1 (b): is a joint's different image height in two cameras explained by viewpoint?
Triangulates the joint from the OTHER cameras' detections (no reference data) and reprojects it into the two.
usage: python tools/view_check.py [--frame 950] [--cams 17,19]"""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np
import rig, sync_check

JOINTS = {"left_shoulder": 5, "left_elbow": 7, "left_wrist": 9}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", type=int, default=950)
    ap.add_argument("--cams", default="17,19")
    a = ap.parse_args()
    pair = [int(c) for c in a.cams.split(",")]
    P = rig.load()
    kp, sc, frames = sync_check.load_kp()
    i = int(np.flatnonzero(frames == a.frame)[0])
    others = [c for c in rig.CAMERAS if c not in pair]
    out = {"frame": a.frame, "triangulated_from": others, "joints": {}}
    for name, j in JOINTS.items():
        X = rig.triangulate([P[c] for c in others], [kp[c][i, j] for c in others], [sc[c][i, j] for c in others])
        res = [float(np.linalg.norm(rig.project(P[c], X) - kp[c][i, j])) for c in others]
        row = {"median_residual_px_other_cams": round(float(np.median(res)), 1)}
        for c in pair:
            p = rig.project(P[c], X)
            row[f"cam{c}"] = {"reprojected": [round(float(v), 1) for v in p],
                              "detected": [round(float(v), 1) for v in kp[c][i, j]],
                              "error_px": round(float(np.linalg.norm(p - kp[c][i, j])), 1)}
        out["joints"][name] = row
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
