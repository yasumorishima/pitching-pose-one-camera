"""README GIF, skeleton lines only (no video pixels: the athlete's image is not shown).
For cameras 18, 19, 16: the camera's own 2D keypoints (green, throwing arm red) and Theia's 3D joint centres
projected into that camera (grey), with knee / elbow flexion from that camera (A2D) next to Theia (R1, offset +1),
frames 840-1000. Theia is put into the camera with the frozen R2->R1 similarity (inverse) and the OBP calibration.
usage: python tools/make_gif.py [--out results/score/one_camera_skeleton.gif]"""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import rig  # noqa: E402
import score  # noqa: E402
import theia_ref  # noqa: E402

EDGES = [(5, 7), (7, 9), (6, 8), (8, 10), (5, 6), (11, 12), (5, 11), (6, 12), (11, 13), (13, 15), (12, 14), (14, 16)]
ARM = {(5, 7), (7, 9)}  # left = throwing arm
NAMES = {5: "shoulder_l", 6: "shoulder_r", 7: "elbow_l", 8: "elbow_r", 9: "wrist_l", 10: "wrist_r", 11: "hip_l",
         12: "hip_r", 13: "knee_l", 14: "knee_r", 15: "ankle_l", 16: "ankle_r"}
CAMS = {18: "front-right (-70 deg)", 19: "front, arm side (+29 deg)", 16: "behind (-177 deg)"}
S_TILE = 260


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/score/one_camera_skeleton.gif")
    a = ap.parse_args()
    P = rig.load()
    R = theia_ref.load("work/theia.c3d")
    J1 = score.r1_joints(R, 1.0)
    T1 = score.series3d(J1)
    J2 = score.r2_joints("all")
    w = (score.VF >= 800) & (score.VF <= 1099)
    (s, Rm, t), _, _ = score.fit_r2_to_r1({k: v[w] for k, v in J2.items()}, {k: v[w] for k, v in J1.items()})
    J1cam19 = {k: ((v - t) / s) @ Rm for k, v in J1.items()}  # inverse similarity: lab -> camera-19 frame
    S = {c: score.a2d(c) for c in CAMS}
    kp = {c: np.load(f"results/kp2d/cam{c}.npz") for c in CAMS}
    # one fixed crop per camera (from the detections over the shown frames), so the view does not jump
    box = {}
    for c in CAMS:
        d = kp[c]
        m = (d["frames"] >= 840) & (d["frames"] <= 1000)
        k = d["keypoints"][m][:, 5:17].reshape(-1, 2)
        lo, hi = k.min(0) - 30, k.max(0) + 30
        side = max(hi - lo)
        box[c] = ((lo + hi) / 2 - side / 2, side)
    frames = []
    for f in range(840, 1001, 3):
        i = int(np.flatnonzero(score.VF == f)[0])
        tiles = []
        for c, label in CAMS.items():
            o, side = box[c]
            sc = S_TILE / side

            def px(p):
                return tuple(int(v) for v in (np.asarray(p) - o) * sc + [0, 0])
            img = np.full((S_TILE, S_TILE, 3), 24, np.uint8)
            th = {n: rig.project(P[c], J1cam19[n][i]) for n in NAMES.values()}
            for p, q in EDGES:
                cv2.line(img, px(th[NAMES[p]]), px(th[NAMES[q]]), (150, 150, 150), 5)
            d = kp[c]
            k = d["keypoints"][int(np.flatnonzero(d["frames"] == f)[0])]
            for p, q in EDGES:
                cv2.line(img, px(k[p]), px(k[q]), (60, 60, 255) if (p, q) in ARM else (80, 230, 80), 2)
            top = np.zeros((62, S_TILE, 3), np.uint8)
            cv2.putText(top, f"cam {c}: {label}", (6, 16), 0, 0.42, (255, 255, 255), 1)
            for row, m, name in ((1, "knee_flexion", "knee"), (2, "elbow_flexion", "elbow")):
                v2, v1 = S[c][m][i], T1[m][i]
                one = f"{v2:4.0f}" if np.isfinite(v2) else " n/a"
                cv2.putText(top, f"{name}: 1 cam {one} | Theia {v1:4.0f}", (6, 16 + 20 * row), 0, 0.42, (255, 255, 0), 1)
            tiles.append(np.vstack([top, img]))
        bar = np.zeros((40, 3 * S_TILE, 3), np.uint8)
        ev = " (foot contact)" if abs(f - 861) <= 1 else " (release)" if abs(f - 975) <= 1 else ""
        cv2.putText(bar, f"frame {f}{ev}   green = one camera's 2D skeleton (red = throwing arm)   grey = Theia3D",
                    (6, 15), 0, 0.38, (220, 220, 220), 1)
        cv2.putText(bar, "data: The OpenBiomechanics Project / Driveline Baseball, CC BY-NC-SA 4.0",
                    (6, 33), 0, 0.38, (220, 220, 220), 1)
        frames.append(Image.fromarray(cv2.cvtColor(np.vstack([np.hstack(tiles), bar]), cv2.COLOR_BGR2RGB)))
    frames[0].save(a.out, save_all=True, append_images=frames[1:], duration=90, loop=0, optimize=True)
    print(a.out, len(frames), "frames")


if __name__ == "__main__":
    main()
