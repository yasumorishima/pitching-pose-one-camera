"""Known-answer tests for the pure functions of src/lift3d.py (no torch, no weights)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import lift3d  # noqa: E402


def test_coco_to_h36m_matches_mmpose_rule():
    kp = np.arange(17 * 2, dtype=float).reshape(1, 17, 2)
    sc = np.linspace(0.1, 0.9, 17)[None]
    y = lift3d.coco_to_h36m(kp, sc)
    assert np.allclose(y[0, 0, :2], (kp[0, 11] + kp[0, 12]) / 2)
    assert np.allclose(y[0, 8, :2], (kp[0, 5] + kp[0, 6]) / 2)
    assert np.allclose(y[0, 7, :2], (y[0, 0, :2] + y[0, 8, :2]) / 2)
    assert np.allclose(y[0, 10, :2], (kp[0, 1] + kp[0, 2]) / 2)
    assert np.allclose(y[0, 13, :2], kp[0, 9]) and np.allclose(y[0, 16, :2], kp[0, 10])  # wrists, L and R
    assert np.allclose(y[0, 3, :2], kp[0, 16]) and np.allclose(y[0, 6, :2], kp[0, 15])  # ankles, R and L
    assert np.isclose(y[0, 13, 2], sc[0, 9])


def test_normalise_maps_clip_box_to_unit_square():
    m = np.zeros((2, 17, 3))
    m[..., 2] = 1
    m[..., :2] = [100, 200]
    m[1, 1, :2] = [300, 300]  # box 200 wide, 100 high: longer side -> [-1, 1], the other centred
    x = lift3d.normalise(m)
    assert np.allclose(x[0, 0, :2], [-1, -0.5]) and np.allclose(x[1, 1, :2], [1, 0.5])


def test_bone_cv_zero_for_rigid_and_positive_when_a_bone_changes():
    rng = np.random.default_rng(1)
    X = np.repeat(rng.normal(size=(1, 17, 3)), 20, axis=0)
    assert max(lift3d.bone_cv(X).values()) < 1e-12
    Y = X.copy()
    Y[::2, 13] = Y[::2, 12] + 1.5 * (Y[::2, 13] - Y[::2, 12])
    assert np.isclose(lift3d.bone_cv(Y)["forearm_left"], lift3d.bone_cv(10 * Y)["forearm_left"])  # scale-free
    assert np.isclose(lift3d.bone_cv(Y)["forearm_left"], 0.25 / 1.25)  # lengths L and 1.5 L: std 0.25 L, mean 1.25 L
    X[::2, 13] = X[::2, 12] + 1.5 * (X[::2, 13] - X[::2, 12])  # left forearm 1.5x on every other frame
    cv = lift3d.bone_cv(X)
    assert cv["forearm_left"] > lift3d.BONE_CV_MAX and cv["thigh_left"] < 1e-12
