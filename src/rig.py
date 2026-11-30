"""Camera rig: OBP provisional calibration of the eight OptiTrack cameras, projection and DLT triangulation.

Files come from https://github.com/drivelineresearch/openbiomechanics at a pinned commit
(computer_vision/calibration/results) and are checked by sha256. They are downloaded into `work/calibration`
and never committed. Convention (from the rig file): X_i = R_i19 @ X_19 + t_i19, millimetres, camera-19 frame.
Intrinsics: zero distortion for cameras 15-22 (model "zero_square").
No Theia3D value is read here.
"""
import csv
import hashlib
import json
import urllib.request
from pathlib import Path

import numpy as np

OBP_COMMIT = "331af0d196437cfc28c011a859a45543291099b5"
BASE = f"https://raw.githubusercontent.com/drivelineresearch/openbiomechanics/{OBP_COMMIT}/computer_vision/calibration/results/"
FILES = {
    "intrinsics_summary.csv": "93dd294b29ba58d227d581cb1951ad27924cb2179d173ccf7f6accc469eb171c",
    "optitrack_rig_provisional.json": "b463bd47e8c02344ff4fd1e0354788b78f0207a6bf80103bca7865a842ed75b5",
}
CAMERAS = list(range(15, 23))


def fetch(dest="work/calibration"):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for name, sha in FILES.items():
        p = dest / name
        if not p.exists():
            urllib.request.urlretrieve(BASE + name, p)
        got = hashlib.sha256(p.read_bytes()).hexdigest()
        if got != sha:
            raise SystemExit(f"{name}: sha256 {got} != pinned {sha}")
    return dest


def load(dest="work/calibration"):
    """Returns {camera: 3x4 projection matrix P = K [R | t]} (pixels, metres; the file's t is in mm)."""
    dest = fetch(dest)
    K = {}
    with open(dest / "intrinsics_summary.csv") as f:
        for row in csv.DictReader(f):
            if row["camera"].startswith("optitrack_"):
                c = int(row["camera"].split("_")[1])
                if any(float(x) != 0.0 for x in json.loads(row["distortion"])):
                    raise SystemExit(f"camera {c}: non-zero distortion not handled")
                K[c] = np.array([[float(row["fx_px"]), 0, float(row["cx_px"])],
                                 [0, float(row["fy_px"]), float(row["cy_px"])],
                                 [0, 0, 1.0]])
    rig = json.loads((dest / "optitrack_rig_provisional.json").read_text())
    P = {}
    for c in CAMERAS:
        pose = rig["camera_poses"][str(c)]
        R = np.array(pose["reference_to_camera_rotation_matrix"], float)
        t = np.array(pose["reference_to_camera_translation_mm"], float) / 1000.0
        P[c] = K[c] @ np.hstack([R, t[:, None]])
    return P


def project(P, X):
    """P: 3x4, X: (..., 3) -> (..., 2) pixels."""
    Xh = np.concatenate([X, np.ones(X.shape[:-1] + (1,))], axis=-1)
    x = Xh @ P.T
    return x[..., :2] / x[..., 2:3]


def triangulate(Ps, xs, w=None, iters=3):
    """Weighted DLT of one point, then `iters` rounds dividing each camera's rows by its projective depth so
    the residual approximates pixel error (plain DLT over-weights cameras whose rows carry no translation,
    e.g. the reference camera). Ps: list of 3x4 (pixels, metres), xs: (n, 2), w: (n,) or None. Needs n >= 2."""
    xs = np.asarray(xs, float)
    w = np.ones(len(xs)) if w is None else np.asarray(w, float)
    depth = np.ones(len(xs))
    for _ in range(iters + 1):
        A = []
        for P, (u, v), wi, d in zip(Ps, xs, w, depth):
            A.append(wi * (u * P[2] - P[0]) / d)
            A.append(wi * (v * P[2] - P[1]) / d)
        _, _, vt = np.linalg.svd(np.array(A))
        Xh = vt[-1] / vt[-1][3]
        depth = np.array([abs(P[2] @ Xh) for P in Ps])
    return Xh[:3]
