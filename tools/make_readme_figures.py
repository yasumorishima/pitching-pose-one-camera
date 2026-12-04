"""Figures for the README's plain-language part, drawn only from the frozen results (nothing is re-scored):
results/score/score.json (A2D vs R1, C3D offset +1.0, RMSE over frames 800-1099 = the README table) and
results/score/camera_geometry.json.

  results/score/camera_map.png    top view: where each camera stood, coloured by its knee error
  results/score/error_bars.png    knee / elbow / trunk error of each scored camera alone, with the 8-camera floor

usage: python tools/make_readme_figures.py
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402

R = Path("results/score")
JP = next((f.name for f in font_manager.fontManager.ttflist if "IPAGothic" in f.name or "Noto Sans CJK JP" in f.name), None)
if JP:
    plt.rcParams["font.family"] = JP
CREDIT = "データ: OpenBiomechanics Project / Driveline Baseball (CC BY-NC-SA 4.0)　1 人・1 球の事例"


def load():
    s = json.loads((R / "score.json").read_text())
    g = json.loads((R / "camera_geometry.json").read_text())["cameras"]
    err = {c: {m: v["A2D_vs_R1"]["offset_+1.0"][m]["rmse"] for m in ("knee_flexion", "elbow_flexion", "trunk_tilt")}
           for c, v in s["cameras"].items() if v["role"] == "scored"}
    floor = {m: s["floor_r2_vs_r1"]["offset_+1.0"][m]["rmse"] for m in ("knee_flexion", "elbow_flexion", "trunk_tilt")}
    return s, g, err, floor


def colour(knee):
    return "#2f9e44" if knee < 8 else ("#f59f00" if knee < 20 else "#e03131")


def camera_map(g, err):
    fig, ax = plt.subplots(figsize=(7.2, 7.4), dpi=100)
    ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-2.3, 2.3); ax.set_ylim(-2.2, 2.2)
    ax.add_patch(plt.Circle((0, 0), 0.3, color="#e9ecef"))
    ax.text(0, 0, "投手\n(左投げ)", ha="center", va="center", fontsize=11)
    ax.annotate("", xy=(0, 0.95), xytext=(0, 0.35), arrowprops=dict(arrowstyle="->", color="#868e96", lw=1.6))
    ax.text(0.07, 0.68, "投げる方向", color="#868e96", fontsize=9)
    ax.text(-0.36, 0.0, "← 投げる腕の側", color="#868e96", fontsize=9, va="center", ha="right")
    ax.text(0.36, 0.0, "グラブの側 →", color="#868e96", fontsize=9, va="center", ha="left")
    for c, v in g.items():
        a = np.deg2rad(v["azimuth_deg_from_throw_dir"])
        x, y = -np.sin(a) * 1.25, np.cos(a) * 1.25  # +90 = pitcher's left = left of the page when he faces up
        if c in err:
            col = colour(err[c]["knee_flexion"])
            txt = f"カメラ {c}\nひざ {err[c]['knee_flexion']:.0f}° / ひじ {err[c]['elbow_flexion']:.0f}°"
        else:
            col, txt = "#adb5bd", f"カメラ {c}\n(開発用・採点なし)"
        ax.add_patch(plt.Rectangle((x - 0.12, y - 0.08), 0.24, 0.16, color=col))
        ax.text(x, y, c, color="white", ha="center", va="center", fontsize=9, fontweight="bold")
        tx, ty = x * 1.42, y * 1.42 + (0.1 if y > 0.3 else (-0.1 if y < -0.3 else 0))
        ax.text(tx, ty, txt, ha="center", va="center", fontsize=8.5)
    ax.set_title("8 台のカメラの位置（上から見た図）と、1 台だけで測ったときの誤差", fontsize=12)
    fig.text(0.5, 0.06, "色 = ひざの角度の誤差　緑 8° 未満　橙 8〜20°　赤 20° 以上（Theia3D との差、フレーム 800〜1099 の RMSE）",
             ha="center", fontsize=8.5)
    fig.text(0.5, 0.03, CREDIT, ha="center", fontsize=7.5, color="#868e96")
    fig.savefig(R / "camera_map.png", bbox_inches="tight")
    plt.close(fig)


def error_bars(err, floor):
    cams = sorted(err, key=lambda c: err[c]["knee_flexion"])
    ms = [("knee_flexion", "ひざ", "#4dabf7"), ("elbow_flexion", "ひじ", "#ff8787"), ("trunk_tilt", "体の傾き", "#ffd43b")]
    fig, ax = plt.subplots(figsize=(8.4, 4.2), dpi=100)
    w = 0.26
    x = np.arange(len(cams))
    for k, (m, name, col) in enumerate(ms):
        v = [err[c][m] for c in cams]
        ax.bar(x + (k - 1) * w, v, w, color=col, label=name)
    for k, (m, name, col) in enumerate(ms):
        ax.plot([-0.5, len(cams) - 0.5], [floor[m]] * 2, color=col, lw=1, ls=":")
    ax.text(len(cams) - 0.45, max(floor.values()) + 1, "点線 = 8 台全部を使ったとき\n（2〜4°）", fontsize=8, va="bottom")
    ax.set_xticks(x, [f"カメラ {c}" for c in cams])
    ax.set_ylabel("誤差 (°)")
    ax.legend(frameon=False, ncol=3, loc="upper left")
    ax.set_title("カメラ 1 台だけで測った角度の誤差（小さいほど良い）", fontsize=12)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.text(0.5, -0.03, CREDIT + "　2D の画像上の角度、Theia3D との差（RMSE）", ha="center", fontsize=7.5, color="#868e96")
    fig.savefig(R / "error_bars.png", bbox_inches="tight")
    plt.close(fig)


def main():
    _, g, err, floor = load()
    camera_map(g, err)
    error_bars(err, floor)
    print({c: {k: round(v, 1) for k, v in e.items()} for c, e in err.items()}, {k: round(v, 1) for k, v in floor.items()})


if __name__ == "__main__":
    main()
