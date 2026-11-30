"""A3D arm: lift one camera's 2D keypoints (results/kp2d) to 3D with MotionBERT-Lite (in-the-wild checkpoint).

Model (chosen 2026-11-30, PLAN.md "Models"): MotionBERT, checkpoint pose3d/FT_MB_lite_MB_ft_h36m_global_lite
(the one MotionBERT's docs/inference.md names for in-the-wild video), from huggingface.co/walterzhu/MotionBERT at
revision HF_REV. Code licence Apache-2.0 (GitHub LICENSE and the Hugging Face repo's LICENSE); the weights are
trained on Human3.6M (research-only data) -> research-use weights, never committed (work/motionbert, sha256 below).
An image-based alternative (RTMW3D-L) was not chosen: it would not lift the *same* keypoints the A2D arm uses.

Input, as MotionBERT's infer_wild.py does it: H36M-17 joints with confidence, normalised with the bounding box of
the whole clip to [-1, 1] (crop_scale with scale 1), flip test-time augmentation (config flip: True), one clip
(<= 243 frames). COCO -> H36M as MMPose does it (mmpose/apis/inference_3d.py, commit 759b39c): pelvis = mid hips,
thorax = mid shoulders, spine = mid pelvis-thorax, head = mid eyes, nose = nose; confidences averaged the same way.
Frame rate: every STRIDE-th video frame of WINDOW (360 / 7 = 51.4 fps, "~50 fps" in PLAN.md); the output is
linearly interpolated back to every video frame. Output units: the model's normalised units (scale-free).
Gate (e): coefficient of variation of each limb bone length over the lifted (not interpolated) frames must be
<= BONE_CV_MAX for every bone. Declared before the first run.

usage: python src/lift3d.py --cameras 17,21 [--plant shuffle]
Only the development cameras (17, 21) may be lifted before the freeze (CLAUDE.md discipline 1).
"""
import argparse
import hashlib
import json
import sys
import urllib.request
from functools import partial
from pathlib import Path

import numpy as np

HF_REV = "370a9196aa3c89198b134c82476143b01c0fb32c"
HF_BASE = f"https://huggingface.co/walterzhu/MotionBERT/resolve/{HF_REV}/"
FILES = {
    "checkpoint/pose3d/FT_MB_lite_MB_ft_h36m_global_lite/best_epoch.bin":
        "9811155371db4ca5d20f31a36a232d41012e12e1333882888a564d741861148f",
    "lib/model/DSTformer.py": "0896b29872b10f55be8902ceceacb9febe7876fa2065d5f9dd670fbb902f2f47",
    "lib/model/drop.py": "44b1af7912ae46c62c5b74712dae31697afc697e788c8dd9c5050602a2397173",
    "lib/utils/utils_data.py": "57924f2418efb58e02623cce0c9f9f2ad7420075eb87927ed9876400d1729e28",
}
CONFIG = dict(dim_feat=256, dim_rep=512, depth=5, num_heads=8, mlp_ratio=4, maxlen=243, num_joints=17)  # MB_ft_h36m_global_lite.yaml
WINDOW = (700, 1199)
STRIDE = 7
BONE_CV_MAX = 0.10
DEV_CAMERAS = (17, 21)
# H36M-17 order: 0 pelvis, 1 r_hip, 2 r_knee, 3 r_ankle, 4 l_hip, 5 l_knee, 6 l_ankle, 7 spine, 8 thorax, 9 nose,
# 10 head, 11 l_shoulder, 12 l_elbow, 13 l_wrist, 14 r_shoulder, 15 r_elbow, 16 r_wrist
H36M_FROM_COCO = {1: 12, 2: 14, 3: 16, 4: 11, 5: 13, 6: 15, 9: 0, 11: 5, 12: 7, 13: 9, 14: 6, 15: 8, 16: 10}
JOINTS = {"hip_right": 1, "knee_right": 2, "ankle_right": 3, "hip_left": 4, "knee_left": 5, "ankle_left": 6,
          "shoulder_left": 11, "elbow_left": 12, "wrist_left": 13, "shoulder_right": 14, "elbow_right": 15,
          "wrist_right": 16}
BONES = {"upper_arm_left": (11, 12), "forearm_left": (12, 13), "upper_arm_right": (14, 15), "forearm_right": (15, 16),
         "thigh_left": (4, 5), "shank_left": (5, 6), "thigh_right": (1, 2), "shank_right": (2, 3)}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def fetch(dest="work/motionbert"):
    dest = Path(dest)
    for rel, digest in FILES.items():
        p = dest / rel
        if not p.exists():
            p.parent.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(HF_BASE + rel, p)
        if sha256(p) != digest:
            raise SystemExit(f"{rel}: sha256 differs from the pinned value")
    for d in ("lib", "lib/model", "lib/utils"):
        (dest / d / "__init__.py").touch()
    return dest


def coco_to_h36m(kp, sc):
    """kp (T, 17, 2) COCO pixels, sc (T, 17) -> (T, 17, 3) H36M with confidence (MMPose's rule)."""
    x = np.concatenate([kp, sc[..., None]], axis=-1)
    y = np.zeros_like(x)
    y[:, 0] = (x[:, 11] + x[:, 12]) / 2
    y[:, 8] = (x[:, 5] + x[:, 6]) / 2
    y[:, 7] = (y[:, 0] + y[:, 8]) / 2
    y[:, 10] = (x[:, 1] + x[:, 2]) / 2
    for h, c in H36M_FROM_COCO.items():
        y[:, h] = x[:, c]
    return y


def normalise(m):
    """MotionBERT crop_scale with scale_range [1, 1]: whole-clip box -> [-1, 1] (deterministic)."""
    xy = m[..., :2][m[..., 2] != 0]
    lo, hi = xy.min(0), xy.max(0)
    s = max(hi - lo)
    out = m.copy()
    out[..., :2] = ((m[..., :2] - (lo + hi - s) / 2) / s - 0.5) * 2
    out[..., :2] = np.clip(out[..., :2], -1, 1)
    return out


def bone_cv(X):
    """X (T, 17, 3) -> {bone: std/mean of its length over T}."""
    out = {}
    for name, (a, b) in BONES.items():
        L = np.linalg.norm(X[:, a] - X[:, b], axis=-1)
        out[name] = float(L.std() / L.mean())
    return out


def load_model(root):
    import torch
    from torch import nn
    sys.path.insert(0, str(root))
    from lib.model.DSTformer import DSTformer  # noqa: E402
    m = DSTformer(dim_in=3, dim_out=3, norm_layer=partial(nn.LayerNorm, eps=1e-6), **CONFIG)
    ck = torch.load(root / list(FILES)[0], map_location="cpu", weights_only=False)
    state = {k.replace("module.", "", 1): v for k, v in ck["model_pos"].items()}
    m.load_state_dict(state, strict=True)
    return m.eval()


def lift(model, root, x):
    import torch
    from lib.utils.utils_data import flip_data  # noqa: E402
    with torch.no_grad():
        t = torch.from_numpy(x[None].astype(np.float32))
        y = (model(t) + flip_data(model(flip_data(t)))) / 2.0
        y[:, 0, 0, 2] = 0  # as infer_wild.py (rootrel False)
    return y[0].numpy()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cameras", default="17,21")
    ap.add_argument("--plant", choices=["shuffle"], default=None,
                    help="shuffle: feed the frames in random order (a lifter output that must fail the bone gate)")
    ap.add_argument("--out", default="results/a3d")
    a = ap.parse_args()
    cams = [int(c) for c in a.cameras.split(",")]
    if any(c not in DEV_CAMERAS for c in cams):
        raise SystemExit("only the development cameras 17 and 21 may be lifted before the freeze")
    root = fetch()
    model = load_model(root)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    report = {"model": "MotionBERT-Lite FT_MB_lite_MB_ft_h36m_global_lite", "hf_revision": HF_REV,
              "weights_sha256": FILES[list(FILES)[0]], "window": WINDOW, "stride": STRIDE,
              "input_fps": round(360 / STRIDE, 2), "bone_cv_max": BONE_CV_MAX, "plant": a.plant, "cameras": {}}
    for c in cams:
        d = np.load(f"results/kp2d/cam{c}.npz")
        frames = d["frames"]
        sel = np.flatnonzero((frames >= WINDOW[0]) & (frames <= WINDOW[1]))[::STRIDE]
        x = normalise(coco_to_h36m(d["keypoints"][sel].astype(float), d["scores"][sel].astype(float)))
        if a.plant == "shuffle":
            x = x[np.random.default_rng(0).permutation(len(x))]
        y = lift(model, root, x)
        cv = bone_cv(y)
        ok = all(v <= BONE_CV_MAX for v in cv.values())
        report["cameras"][str(c)] = {"lifted_frames": len(sel), "first": int(frames[sel[0]]),
                                     "last": int(frames[sel[-1]]),
                                     "bone_cv": {k: round(v, 4) for k, v in cv.items()}, "gate_e_pass": ok}
        print(c, report["cameras"][str(c)], flush=True)
        if not a.plant:
            vf = np.arange(frames[sel[0]], frames[sel[-1]] + 1)
            full = np.stack([[np.interp(vf, frames[sel], y[:, j, k]) for k in range(3)] for j in range(17)])
            np.savez_compressed(out / f"cam{c}.npz", lifted=y.astype(np.float32), lifted_frames=frames[sel],
                                X=full.transpose(2, 0, 1).astype(np.float32), frames=vf)
    name = "summary.json" if not a.plant else f"plant_{a.plant}.json"
    (out / name).write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    main()
