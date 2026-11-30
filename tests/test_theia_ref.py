"""Known-answer tests for the checks in src/theia_ref.py (offline, synthetic joints)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import theia_ref  # noqa: E402


def body(T=50, up=2, sign=1):
    """Head 1.7 m, pelvis 1.0 m, ankles 0.08 m along `sign * axis up`; right ankle strides 1 m along another axis."""
    J = {}
    side = (up + 1) % 3
    for k, h in [("head", 1.7), ("pelvis", 1.0), ("ankle_left", 0.08), ("ankle_right", 0.08)]:
        J[k] = np.zeros((T, 3))
        J[k][:, up] = sign * h
    J["ankle_right"][:, side] = np.linspace(0, 1.0, T)
    J["ankle_left"][:, side] = np.linspace(0, 0.2, T)
    return J


def test_up_axis_found_for_each_axis_and_sign():
    for up, name in enumerate("XYZ"):
        for sign, s in [(1, "+"), (-1, "-")]:
            ups = theia_ref.up_axis(body(up=up, sign=sign))
            assert max(ups, key=ups.get) == s + name and ups[s + name] == 1.0


def test_lead_foot_is_the_longer_horizontal_path_and_ignores_vertical():
    J = body()
    lead, path = theia_ref.lead_foot(J, 2, 0, 49)
    assert lead == "right" and abs(path["right"] - 1.0) < 1e-9
    J["ankle_left"][:, 2] += np.sin(np.linspace(0, 20, 50))  # vertical bouncing must not count
    assert theia_ref.lead_foot(J, 2, 0, 49)[0] == "right"
