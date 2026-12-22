"""Known answers for the A3I additions (no video, weights or C3D needed)."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
import score  # noqa: E402
import score_a3i  # noqa: E402


def rotation(rng):
    q = np.linalg.qr(rng.normal(size=(3, 3)))[0]
    return q * np.sign(np.linalg.det(q))


def test_true_up_recovers_the_vertical_through_any_camera_and_world_rotation():
    rng = np.random.default_rng(1)
    for _ in range(20):
        Rc, Rw = rotation(rng), rotation(rng)
        K = np.array([[900.0, 0, 640], [0, 910, 360], [0, 0, 1]])
        P = {5: K @ np.hstack([Rc, rng.normal(size=(3, 1))])}
        z = np.array([0, 0, 1.0])
        assert score_a3i.true_up(5, (1.7, Rw, None), P) == pytest.approx(Rc @ Rw.T @ z, abs=1e-9)


def test_pa_error_ignores_similarity_and_sees_a_moved_joint():
    rng = np.random.default_rng(2)
    T = {f"{n}_{s}": rng.normal(size=(len(score.VF), 3)) for n in score.NAMES for s in "lr"}
    R = rotation(rng)
    J = {k: 0.3 * v @ R.T + [1, 2, 3] for k, v in T.items()}
    assert score_a3i.pa_error_cm(J, T)["median"] == pytest.approx(0, abs=1e-6)
    J["wrist_l"] = J["wrist_l"] + 0.3
    assert score_a3i.pa_error_cm(J, T)["median"] > 5


def test_bone_cv():
    J = {f"{n}_{s}": np.zeros((4, 3)) for n in score.NAMES for s in "lr"}
    for i, n in enumerate(("elbow", "knee")):
        J[f"{n}_l"], J[f"{n}_r"] = np.tile([1.0, 0, 0], (4, 1)), np.tile([1.0, 0, 0], (4, 1))
    J["elbow_l"][:, 0] = [1, 1, 3, 3]
    cv = score_a3i.bone_cv(J)
    assert cv["shoulder-elbow_l"] == 0.5 and cv["shoulder-elbow_r"] == 0
