"""Known-answer and planted-defect tests for src/rig.py, src/sync_check.py and src/throwing_arm.py (offline)."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import rig  # noqa: E402
import sync_check  # noqa: E402
import throwing_arm  # noqa: E402


def look_at(centre, target, f=1300.0, up=(0, 0, 1.0)):
    z = target - centre
    z /= np.linalg.norm(z)
    x = np.cross(up, z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    R = np.stack([x, y, z])
    K = np.array([[f, 0, 640], [0, f, 360], [0, 0, 1.0]])
    return K @ np.hstack([R, (-R @ centre)[:, None]])


def ring(n=8, radius=6.0):
    return {15 + i: look_at(np.array([radius * np.cos(a), radius * np.sin(a), 1.5]), np.zeros(3))
            for i, a in enumerate(np.linspace(0, 2 * np.pi, n, endpoint=False))}


def test_triangulate_exact_and_reference_camera_not_overweighted():
    # like the OBP rig: camera 19 is the reference (R = I, t = 0), the others look at the same spot 6 m away
    target = np.array([0, 0, 6.0])
    P = {15 + i: look_at(target + 6 * np.array([np.sin(a), 0.2, -np.cos(a)]), target, up=(0, -1.0, 0))
         for i, a in enumerate(np.linspace(0, 2 * np.pi, 8, endpoint=False))}
    P[19] = np.array([[1300.0, 0, 640, 0], [0, 1300.0, 360, 0], [0, 0, 1, 0]])
    X = target + np.array([0.3, -0.2, 0.4])
    xs = [rig.project(P[c], X) for c in P]
    assert np.allclose(rig.triangulate(list(P.values()), xs), X, atol=1e-9)
    # one camera's detection off by 10 px: the other cameras' residuals stay small, not that camera's alone
    xs[4] = xs[4] + np.array([10.0, 0])
    Xh = rig.triangulate(list(P.values()), xs)
    res = [np.linalg.norm(rig.project(Pc, Xh) - x) for Pc, x in zip(P.values(), xs)]
    assert res[4] > 5 and max(res[:4] + res[5:]) < 3


def test_best_shift_parabola():
    t = {s: ((s - 1.3) ** 2 + 2, 10) for s in range(-5, 6)}
    i, f = sync_check.best_shift(t)
    assert i == 1 and abs(f - 1.3) < 1e-9


def synthetic_kp(P, n=200, f0=800):
    t = np.arange(n)[:, None]
    J = np.zeros((n, 17, 3))
    for j in range(17):  # each joint on its own fast path
        J[:, j] = np.hstack([0.5 * np.sin(0.08 * t + j), 0.5 * np.cos(0.11 * t + 2 * j), 1 + 0.3 * np.sin(0.05 * t + j)])
    kp = {c: rig.project(P[c], J) for c in P}
    sc = {c: np.ones((n, 17)) for c in P}
    return kp, sc, np.arange(f0, f0 + n)


@pytest.mark.parametrize("cam,shift", [(21, 3), (17, -2), (15, 1)])
def test_planted_lag_is_found(cam, shift):
    P = ring()
    kp, sc, frames = synthetic_kp(P)
    kp, sc = sync_check.plant(kp, sc, cam, shift)
    lags, _ = sync_check.estimate(P, kp, sc, frames, [9, 10], (850, 949), log=lambda *a: None)
    assert lags[cam][0] == shift
    assert all(abs(lags[c][1]) < abs(shift) for c in P if c != cam)


def test_no_plant_no_lag():
    P = ring()
    kp, sc, frames = synthetic_kp(P)
    lags, _ = sync_check.estimate(P, kp, sc, frames, [9, 10], (850, 949), log=lambda *a: None)
    assert all(v[0] == 0 for v in lags.values())


def arm_kp(fast="l", n=300, f0=800):
    kp = np.zeros((n, 17, 2)) + 500.0
    t = np.arange(n)
    j = throwing_arm.WRIST[fast]
    o = throwing_arm.WRIST["r" if fast == "l" else "l"]
    kp[:, j, 0] += 200 * np.sin(0.1 * t)
    kp[:, o, 0] += 40 * np.sin(0.1 * t)
    return kp, np.ones((n, 17)), np.arange(f0, f0 + n)


def test_arm_fastest_wrist_and_mirror_flips():
    kp, sc, fr = arm_kp("l")
    assert throwing_arm.decide(kp, sc, fr)[0] == "l"
    kp2, sc2 = throwing_arm.swap_lr(kp, sc)
    assert throwing_arm.decide(kp2, sc2, fr)[0] == "r"
    assert throwing_arm.decide(*arm_kp("r"))[0] == "r"


def test_arm_undecided_when_close():
    kp, sc, fr = arm_kp("l")
    kp[:, 10] = kp[:, 9] + 1.0  # both wrists equally fast
    assert throwing_arm.decide(kp, sc, fr)[0] == "undecided"


def test_arm_ignores_one_frame_jump():
    kp, sc, fr = arm_kp("r")
    for k in range(110, 200, 12):  # isolated one-frame left-wrist jumps (8 of them) must not make "l" win
        kp[k, 9, 0] += 5000
    assert throwing_arm.decide(kp, sc, fr)[0] == "r"
