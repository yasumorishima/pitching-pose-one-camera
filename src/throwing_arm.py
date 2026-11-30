"""Task 1 / plan gate (c): throwing arm = the wrist that moves fastest in the image.

Statistic (declared 2026-11-30 after a first look at raw maxima, which were spoiled by single-frame jumps):
per camera, wrist keypoints with score >= SCORE_MIN, positions median-filtered over 3 consecutive frames (removes a
one-frame jump; a median of speeds would not, since one bad frame makes two large speeds), frame-to-frame speed
in px/frame, 95th percentile over frames 900-999 (chosen around OBP's release 950; the declared release 975 is inside it). Decision per camera: the side whose value is
at least RATIO_MIN times the other; otherwise "undecided". The arm is declared from the development cameras
17 and 21 only and must agree on both; the other six are listed for information (2D only, no reference read).
A mirrored video swaps the detector's left/right labels, so swapping the labels must flip the answer
(tests/test_sync_arm.py).

usage: python src/throwing_arm.py [--out results/throwing_arm.json]
"""
import argparse
import json
from pathlib import Path

import numpy as np

SCORE_MIN = 0.5
WINDOW = (900, 999)
RATIO_MIN = 1.5
WRIST = {"l": 9, "r": 10}  # COCO-17
DEV_CAMERAS = (17, 21)


def wrist_speed(kp, sc, frames, j, window=WINDOW):
    p = kp[:, j].astype(float).copy()
    p[sc[:, j] < SCORE_MIN] = np.nan
    p3 = np.array([np.median(p[max(0, i - 1):i + 2], axis=0) for i in range(len(p))])
    v3 = np.linalg.norm(np.diff(p3, axis=0), axis=1)  # v3[i]: frame i -> i + 1
    keep = (frames[:-1] >= window[0]) & (frames[:-1] <= window[1]) & np.isfinite(v3)
    return float(np.percentile(v3[keep], 95))


def decide(kp, sc, frames):
    s = {side: wrist_speed(kp, sc, frames, j) for side, j in WRIST.items()}
    if s["l"] >= RATIO_MIN * s["r"]:
        side = "l"
    elif s["r"] >= RATIO_MIN * s["l"]:
        side = "r"
    else:
        side = "undecided"
    return side, s


def swap_lr(kp, sc):
    """COCO left/right label swap (what mirroring the image does to the detector's labels)."""
    perm = [0, 2, 1, 4, 3, 6, 5, 8, 7, 10, 9, 12, 11, 14, 13, 16, 15]
    return kp[:, perm], sc[:, perm]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kp", default="results/kp2d")
    ap.add_argument("--out", default="results/throwing_arm.json")
    a = ap.parse_args()
    res = {}
    for c in range(15, 23):
        d = np.load(Path(a.kp) / f"cam{c}.npz")
        side, s = decide(d["keypoints"], d["scores"], d["frames"])
        res[f"cam{c}"] = {"side": side, "p95_px_per_frame": {k: round(v, 2) for k, v in s.items()}}
        print(c, side, res[f"cam{c}"]["p95_px_per_frame"])
    dev = {res[f"cam{c}"]["side"] for c in DEV_CAMERAS}
    arm = dev.pop() if len(dev) == 1 and "undecided" not in dev else "undecided"
    out = {"declared_from": list(DEV_CAMERAS), "throwing_arm": arm, "score_min": SCORE_MIN, "window": list(WINDOW),
           "ratio_min": RATIO_MIN, "cameras": res}
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n")
    print("throwing arm (cameras 17 and 21):", arm)


if __name__ == "__main__":
    main()
