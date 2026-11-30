"""Known-answer tests for src/score.py (offline, synthetic data)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import score  # noqa: E402


def test_filter_passes_slow_kills_fast_zero_phase_and_keeps_nans():
    t = np.arange(720) / 360.0
    slow, fast = np.sin(2 * np.pi * 2 * t), np.sin(2 * np.pi * 100 * t)
    y = score.filtfilt(slow + fast + 5, 20, 360)
    core = slice(100, 620)
    assert np.max(np.abs(y[core] - (slow + 5)[core])) < 0.02  # 2 Hz kept, no phase lag, DC kept; 100 Hz gone
    x = slow.copy()
    x[300:310] = np.nan
    z = score.filtfilt(x, 20, 360)
    assert np.isnan(z[300:310]).all() and np.isfinite(z[:300]).all()


def test_butter2_dc_gain_one_and_cutoff_gain_half_power():
    b, a = score.butter2(20, 360)
    assert np.isclose(b.sum() / a.sum(), 1.0)
    w = np.exp(-1j * 2 * np.pi * 20 / 360 * np.arange(3))
    assert np.isclose(abs((b @ w) / (a @ w)), 1 / np.sqrt(2))


def test_umeyama_recovers_similarity():
    rng = np.random.default_rng(0)
    A = rng.normal(size=(50, 3))
    q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
    R = q * np.sign(np.linalg.det(q))
    B = 1.7 * A @ R.T + [1, 2, 3]
    s, R2, t = score.umeyama(A, B)
    assert np.isclose(s, 1.7) and np.allclose(R2, R) and np.allclose(t, [1, 2, 3])
    _, Rm, _ = score.umeyama(A, A * [1, 1, -1])  # a mirror image: the fit must stay a proper rotation
    assert np.isclose(np.linalg.det(Rm), 1.0)


def skeleton(T=40):
    """A left-handed thrower-like skeleton in a +Z-up frame, arm swinging; lead (right) ankle ahead along +X."""
    th = np.linspace(0, 2.5, T)
    J = {"hip_l": np.tile([0, 0.12, 1.0], (T, 1)), "hip_r": np.tile([0, -0.12, 1.0], (T, 1)),
         "knee_l": np.tile([-0.2, 0.15, 0.55], (T, 1)), "knee_r": np.tile([0.45, -0.15, 0.55], (T, 1)),
         "ankle_l": np.tile([-0.45, 0.15, 0.1], (T, 1)), "ankle_r": np.tile([0.7, -0.15, 0.1], (T, 1)),
         "shoulder_l": np.tile([0.1, 0.2, 1.5], (T, 1)), "shoulder_r": np.tile([0.1, -0.2, 1.5], (T, 1)),
         "elbow_r": np.tile([0.1, -0.45, 1.3], (T, 1)), "wrist_r": np.tile([0.2, -0.5, 1.05], (T, 1))}
    J["elbow_l"] = J["shoulder_l"] + np.stack([0.3 * np.cos(th), 0.1 + 0 * th, 0.3 * np.sin(th)], 1)
    J["wrist_l"] = J["elbow_l"] + np.stack([0.25 * np.cos(2 * th), 0.05 + 0 * th, 0.25 * np.sin(2 * th)], 1)
    return {k: v.astype(float) for k, v in J.items()}


def test_3d_measures_invariant_under_the_r2_similarity_fit():
    J = skeleton()
    up = np.array([0.0, 0.0, 1.0])
    ref = score.measure_series(J, "3d", 5, up=up)
    q, _ = np.linalg.qr(np.random.default_rng(3).normal(size=(3, 3)))
    R = q * np.sign(np.linalg.det(q))
    moved = {k: 0.001 * v @ R.T + [5.0, -2, 1] for k, v in J.items()}  # like R2 in another frame and unit
    sim, med, n = score.fit_r2_to_r1(moved, J)
    assert med < 1e-9
    assert all(np.allclose(v, J[k]) for k, v in score.apply_sim(moved, *sim).items())  # back in R1's frame and unit
    back = score.measure_series(score.apply_sim(moved, *sim), "3d", 5, up=up)
    for k in ref:
        assert np.allclose(np.nan_to_num(back[k]), np.nan_to_num(ref[k]), atol=1e-6), k


def test_compare_zero_for_identical_and_event_errors():
    frames = np.arange(700, 1198)
    S = {"x": np.linspace(0, 10, len(frames))}
    T = {"x": S["x"] + 2.0}
    assert score.compare(S, S, frames, ["x"])["x"]["rmse"] == 0
    r = score.compare(S, T, frames, ["x"])["x"]
    assert r["rmse"] == 2.0 and r["release_error"] == -2.0 and r["n"] == 300
    T["x"][frames == 977] += 10  # two frames after release
    r = score.compare(S, T, frames, ["x"])["x"]
    assert r["release_max_abs_error_pm2"] == 12.0 and r["release_error"] == -2.0
    assert score.compare(S, T, frames, ["x"])["x"]["fc_max_abs_error_pm2"] == 2.0


def test_r1_fractional_offset_and_coco_score_mask():
    T = 10
    R = {"head": np.zeros((T, 3))}
    for n in score.NAMES:
        for side in ("left", "right"):
            R[f"{n}_{side}"] = np.arange(T)[:, None] * np.ones(3)
    J = score.joints_from_r1(R, np.array([2.0, 2.5]))
    assert np.allclose(J["elbow_l"][:, 0], [2.0, 2.5])
    kp = np.ones((2, 17, 2))
    sc = np.full((2, 17), 0.9)
    sc[1, 9] = 0.2
    Jc = score.joints_from_coco(kp, sc, 0.3)
    assert np.isnan(Jc["wrist_l"][1]).all() and np.isfinite(Jc["wrist_r"][1]).all()
