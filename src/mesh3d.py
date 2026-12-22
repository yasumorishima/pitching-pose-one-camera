"""A3I arm (added 2026-12-22, after the frozen study): 3D body straight from the image with InstantHMR.

Model: InstantHMR "medium" with its kinematic fit on 2 crops (its default), arXiv 2611.09195, released 2026-11.
Weights from huggingface.co/momolesang/InstantHMR at HF_REV (sha256 below); SAM License, non-commercial; kept in
work/, never committed. Pre- and post-processing below follow instanthmr/inference.py (Apache-2.0,
github.com/Naturalpad-studio/InstantHMR commit 6b187ea) for its CPU fit graph.
Input: one video frame, the pitcher's box of results/kp2d (same person rule as the other arms), and no calibration
(the model's own default focal length). Output: joints in metres, camera axes (x right, y down, z forward).

usage: python src/mesh3d.py --cameras 17,21      -> results/a3i/cam<c>.npz (numbers only, no pixels)
"""
import argparse
import math
import urllib.request
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from lift3d import sha256

HF_REV = "fcde80ffe1181c946ef99251484c80083e8faede"
FILES = {"instanthmr-medium-fit2.onnx": "47bc5b64616bb5993f579be6f92a8ed37b79ee0b0dcf4848d4922f4be43d33f3",
         "mhr-body.onnx": "eca2224d724f91b9e4f4bd7c86f6eafc74ab59ff0494bfb462e375cd04dac0fb"}
JOINTS = {"shoulder": (5, 6), "elbow": (7, 8), "wrist": (62, 41), "hip": (9, 10), "knee": (11, 12), "ankle": (13, 14)}
KEEP = [i for pair in JOINTS.values() for i in pair]  # l, r for each joint, in the order of JOINTS
TABLE = {n: (2 * i, 2 * i + 1) for i, n in enumerate(JOINTS)}  # columns of the saved arrays
BOX_SCALE, CROP_EXPAND, FOCAL_DIAG = 1 / 0.866, 1.2, 1.05  # InstantHMR's constants


def fetch(dest="work/instanthmr"):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for name, digest in FILES.items():
        p = dest / name
        if not p.exists():
            urllib.request.urlretrieve(f"https://huggingface.co/momolesang/InstantHMR/resolve/{HF_REV}/{name}", p)
        if sha256(p) != digest:
            raise SystemExit(f"{name}: sha256 differs from the pinned value")
    return dest


def crop(rgb, box, scale, focal, size):
    """Square crop (uint8), its camera-aware condition vector and its pixel square."""
    import cv2
    h, w = rgb.shape[:2]
    x1, y1, x2, y2 = box
    cx, cy, s = (x1 + x2) / 2, (y1 + y2) / 2, max(x2 - x1, y2 - y1) * scale
    cond = [math.atan((cx - w / 2) / focal), math.atan((cy - h / 2) / focal), s / focal]
    side = s * CROP_EXPAND
    ix1, iy1 = math.floor(cx - side / 2), math.floor(cy - side / 2)
    ix2, iy2 = math.ceil(cx + side / 2), math.ceil(cy + side / 2)
    sx, sy = (ix2 - ix1) / size, (iy2 - iy1) / size
    m = np.array([[sx, 0, ix1 + 0.5 * sx - 0.5], [0, sy, iy1 + 0.5 * sy - 0.5]])
    img = cv2.warpAffine(rgb, m, (size, size), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    return img, np.float32(cond), np.float32([ix1, iy1, ix2 - ix1, iy2 - iy1])


def run(c):
    import cv2
    import onnxruntime as ort
    cv2.setNumThreads(1)
    o = ort.SessionOptions()
    o.intra_op_num_threads = 1
    root = fetch()
    net, body = (ort.InferenceSession(str(root / f), o, providers=["CPUExecutionProvider"]) for f in FILES)
    meta = net.get_modelmeta().custom_metadata_map
    size, scales = int(meta.get("image_size", 288)), [float(v) for v in meta["crop_scales"].split(",")]
    if meta.get("cliff_focal", "true") != "true" or int(meta["crops"]) != 2:
        raise SystemExit("unexpected model metadata")
    d = np.load(f"results/kp2d/cam{c}.npz")
    want = {int(f): i for i, f in enumerate(d["frames"])}
    J3, J2 = np.full((len(want), len(KEEP), 3), np.nan), np.full((len(want), len(KEEP), 2), np.nan)
    cap = cv2.VideoCapture(f"work/videos/cam{c}.mp4")
    for f in range(max(want) + 1):  # decoded from the start: same 0-based index as detect2d.py
        ok = cap.grab()
        if not ok:
            raise SystemExit(f"camera {c}: video ends at {f}")
        if f not in want:
            continue
        rgb = cv2.cvtColor(cap.retrieve()[1], cv2.COLOR_BGR2RGB)
        h, w = rgb.shape[:2]
        focal, b = FOCAL_DIAG * math.hypot(h, w), d["box"][want[f]].astype(float)
        mid, half = (b[:2] + b[2:]) / 2, (b[2:] - b[:2]) / 2 * BOX_SCALE
        im, cond, sq = zip(*(crop(rgb, np.r_[mid - half, mid + half], s, focal, size) for s in scales))
        p, s, t, k = net.run(["mhr_params", "shape_params", "cam_trans", "joints_2d"], {
            "image": np.stack(im), "cliff_cond": np.stack(cond), "crop_box": np.stack(sq),
            "cam": np.float32([[focal, w / 2, h / 2]])})
        x = body.run(["joints_3d"], {"mhr_params": p, "shape_params": s})[0]
        J3[want[f]], J2[want[f]] = (x[0] + t[0])[KEEP], k[0][KEEP]
    out = Path("results/a3i")
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / f"cam{c}.npz", frames=d["frames"], joints=J3.astype(np.float32),
                        keypoints=J2.astype(np.float32))
    return c


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cameras", required=True)
    a = ap.parse_args()
    fetch()
    with ProcessPoolExecutor(4) as ex:
        for c in ex.map(run, [int(x) for x in a.cameras.split(",")]):
            print("camera", c, "done", flush=True)
