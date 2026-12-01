"""Task 8 (post-hoc, after the freeze; frozen code paths, no setting changed): which cameras are closest to the two
common broadcast views, and how well elbow measures around release come out from them.
  centre-field view  = behind the pitcher (azimuth ~180 deg from the throw direction)
  catcher-side 3/4   = in front of the pitcher, about 30-45 deg off the throw line
Geometry from results/score/camera_geometry.json. Window: release 975 +-10 video frames, offset +1.
Our cameras are 4-5 m away at 21-32 deg elevation; broadcast cameras are far away with long lenses, so the
perspective differs. One throw, one athlete.
usage: python tools/broadcast_view.py"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import lift3d  # noqa: E402
import score  # noqa: E402
import theia_ref  # noqa: E402

VIEWS = {"centre_field": 180.0, "catcher_side_three_quarter_arm_side": 37.5,
         "catcher_side_three_quarter_glove_side": -37.5}
WIN = (965, 985)


def angdiff(a, b):
    return abs((a - b + 180) % 360 - 180)


def main():
    geo = json.load(open("results/score/camera_geometry.json"))["cameras"]
    R = theia_ref.load("work/theia.c3d")
    T1 = score.series3d(score.r1_joints(R, 1.0))
    root = lift3d.fetch()
    model = lift3d.load_model(root)
    w = (score.VF >= WIN[0]) & (score.VF <= WIN[1])
    rel = int(np.flatnonzero(score.VF == 975)[0])
    out = {"window_video": WIN, "note": "post-hoc, frozen code; RMSE over the window, value at release 975",
           "views": {}, "cameras": {}}
    for v, az in VIEWS.items():
        ranked = sorted(geo, key=lambda c: angdiff(geo[c]["azimuth_deg_from_throw_dir"], az))
        out["views"][v] = [{"camera": int(c), "off_by_deg": round(angdiff(geo[c]["azimuth_deg_from_throw_dir"], az), 1)}
                           for c in ranked[:2]]
    for c in sorted({d["camera"] for v in out["views"].values() for d in v}):
        S2 = score.a2d(c)
        S3, _, ok = score.a3d(c, model, root)
        row = {"azimuth": geo[str(c)]["azimuth_deg_from_throw_dir"], "role": "dev" if c in (17, 21) else "scored",
               "A3D_gate_e_pass": ok}
        for arm, S, ms in (("A2D", S2, ["elbow_flexion"]), ("A3D", S3, ["elbow_flexion", "layback_proxy"])):
            for m in ms:
                e = S[m][w] - T1[m][w]
                okm = np.isfinite(e)
                row[f"{arm}_{m}"] = {
                    "rmse_window": round(float(np.sqrt(np.mean(e[okm] ** 2))), 1) if okm.any() else None,
                    "n": int(okm.sum()),
                    "at_release_1cam": None if np.isnan(S[m][rel]) else round(float(S[m][rel]), 1),
                    "at_release_theia": None if np.isnan(T1[m][rel]) else round(float(T1[m][rel]), 1)}
        out["cameras"][str(c)] = row
    Path("results/score/broadcast_view.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
