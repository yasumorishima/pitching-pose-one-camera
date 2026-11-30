"""README GIF: cameras 18, 19, 16 with the 2D skeleton, and knee / elbow flexion from that camera (A2D) next to
Theia (R1, offset +1), frames 840-1000. Uses the frozen code paths (src/score.py); reads work/ videos and C3D.
usage: python tools/make_gif.py [--out results/score/one_camera.gif]"""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import score  # noqa: E402
import theia_ref  # noqa: E402

EDGES = [(5, 7), (7, 9), (6, 8), (8, 10), (5, 6), (11, 12), (5, 11), (6, 12), (11, 13), (13, 15), (12, 14), (14, 16)]
CAMS = {18: "front-right (-70 deg)", 19: "front, arm side (+29 deg)", 16: "behind (-177 deg)"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/score/one_camera.gif")
    a = ap.parse_args()
    R = theia_ref.load("work/theia.c3d")
    T1 = score.series3d(score.r1_joints(R, 1.0))
    S = {c: score.a2d(c) for c in CAMS}
    kp = {c: np.load(f"results/kp2d/cam{c}.npz") for c in CAMS}
    caps = {c: cv2.VideoCapture(f"work/videos/cam{c}.mp4") for c in CAMS}
    frames = []
    for f in range(840, 1001, 4):
        i = int(np.flatnonzero(score.VF == f)[0])
        tiles = []
        for c, label in CAMS.items():
            caps[c].set(cv2.CAP_PROP_POS_FRAMES, f)
            ok, img = caps[c].read()
            d = kp[c]
            k = d["keypoints"][int(np.flatnonzero(d["frames"] == f)[0])]
            for p, q in EDGES:
                col = (60, 60, 255) if p in (5, 7, 9) and q in (7, 9) else (80, 255, 80)
                cv2.line(img, tuple(map(int, k[p])), tuple(map(int, k[q])), col, 3)
            cx, cy = np.nanmean(k[[11, 12]], 0)
            x0 = int(np.clip(cx - 260, 0, 1280 - 520))
            y0 = int(np.clip(cy - 300, 0, 720 - 520))
            t = cv2.resize(img[y0:y0 + 520, x0:x0 + 520], (260, 260))
            cv2.rectangle(t, (0, 0), (260, 60), (0, 0, 0), -1)
            cv2.putText(t, f"cam {c}: {label}", (6, 16), 0, 0.4, (255, 255, 255), 1)
            for row, m, name in ((1, "knee_flexion", "knee"), (2, "elbow_flexion", "elbow")):
                v2, v1 = S[c][m][i], T1[m][i]
                txt = f"{name}: 1 cam {v2:5.0f}  | Theia {v1:5.0f}" if np.isfinite(v2) else f"{name}: 1 cam   n/a | Theia {v1:5.0f}"
                cv2.putText(t, txt, (6, 16 + 20 * row), 0, 0.4, (255, 255, 0), 1)
            tiles.append(t)
        bar = np.zeros((24, 780, 3), np.uint8)
        ev = " (foot contact)" if abs(f - 861) <= 1 else " (release)" if abs(f - 975) <= 1 else ""
        cv2.putText(bar, f"video frame {f}{ev}   red = throwing (left) arm   data: OpenBiomechanics / Driveline, CC BY-NC-SA 4.0",
                    (6, 16), 0, 0.36, (220, 220, 220), 1)
        frames.append(Image.fromarray(cv2.cvtColor(np.vstack([np.hstack(tiles), bar]), cv2.COLOR_BGR2RGB)).quantize(colors=96, dither=Image.Dither.NONE))
    frames[0].save(a.out, save_all=True, append_images=frames[1:], duration=110, loop=0, optimize=True)
    print(a.out, len(frames), "frames")


if __name__ == "__main__":
    main()
