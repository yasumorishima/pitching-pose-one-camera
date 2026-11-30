"""Known-answer and planted-defect tests for src/reference3d.py (offline, synthetic rig)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import reference3d as r3  # noqa: E402
import rig  # noqa: E402
from test_sync_arm import ring  # noqa: E402


def views(P, X):
    return np.array([rig.project(P[c], X) for c in P])


def test_exact_without_noise():
    P = ring()
    X = np.array([0.2, -0.1, 1.1])
    Xh, inl, res = r3.ransac_point(list(P.values()), views(P, X), np.ones(8))
    assert np.allclose(Xh, X, atol=1e-9) and inl.all() and res < 1e-6


def test_two_gross_outliers_are_rejected():
    P = ring()
    X = np.array([0.2, -0.1, 1.1])
    xs = views(P, X)
    xs[2] += [200.0, 0]
    xs[5] += [0, -120.0]
    Xh, inl, _ = r3.ransac_point(list(P.values()), xs, np.ones(8))
    assert np.linalg.norm(Xh - X) < 1e-6
    assert not inl[2] and not inl[5] and inl.sum() == 6


def test_left_right_swap_in_one_camera_is_rejected():
    P = ring()
    L, R = np.array([0.3, 0.2, 1.4]), np.array([-0.3, -0.2, 1.4])
    xs = views(P, L)
    xs[3] = rig.project(P[18], R)  # camera 18 labels the right wrist as left
    Xh, inl, _ = r3.ransac_point(list(P.values()), xs, np.ones(8))
    assert np.linalg.norm(Xh - L) < 1e-6 and not inl[3]


def test_too_few_agreeing_views_gives_nan():
    P = dict(list(ring().items())[:3])
    X = np.array([0.0, 0.0, 1.0])
    xs = views(P, X)
    xs[1] += [300.0, 0]
    xs[2] += [0, 300.0]
    Xh, inl, _ = r3.ransac_point(list(P.values()), xs, np.ones(3))
    assert np.isnan(Xh).all()


def test_reconstruct_score_filter_and_shapes():
    P = ring()
    X = np.array([0.1, 0.1, 1.2])
    kp = {c: np.tile(rig.project(P[c], X), (2, 1, 1)) for c in P}  # (T=2, J=1, 2)
    sc = {c: np.full((2, 1), 0.9) for c in P}
    for c in (15, 16, 17, 18, 19, 20):
        sc[c][1, 0] = 0.1  # frame 1: only two confident views -> below MIN_INLIERS
    Xs, inl, res = r3.reconstruct(P, kp, sc, list(P))
    assert Xs.shape == (2, 1, 3) and inl.shape == (2, 1, 8)
    assert np.allclose(Xs[0, 0], X, atol=1e-9) and np.isnan(Xs[1, 0]).all()
