"""README pictures for the A3I arm (skeleton lines and charts only), from results/score/a3i.json and the joints.

  a3i_vs_a3d.png   per scored camera: elbow, trunk and mean joint error, 2023 lifter vs 2026 image-to-3D model
  a3i_skeleton.gif the 3D body from camera 15 alone next to the 8-camera reference, seen from the side. Camera 15 = the scored
                   camera whose A3I joint error is the median (upper of the two middle ones).
Skeletons are fitted to the reference frame by frame (similarity), as in the joint error.
usage: python tools/make_a3i_figures.py
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import animation, font_manager  # noqa: E402

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / "src")]
import lift3d  # noqa: E402
import measures  # noqa: E402
import score  # noqa: E402
import score_a3i  # noqa: E402
import theia_ref  # noqa: E402

matplotlib.rcdefaults()
matplotlib.use("Agg")
JP = next((f.name for f in font_manager.fontManager.ttflist
           if f.name in ("IPAGothic", "IPAexGothic", "Noto Sans CJK JP")), None)
plt.rcParams.update({"font.size": 12, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#c3c2b7",
                     "text.color": "#0b0b0b", "axes.labelcolor": "#52514e", "xtick.color": "#52514e",
                     "ytick.color": "#52514e", "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb",
                     "savefig.facecolor": "#fcfcfb", **({"font.family": JP} if JP else {})})
OLD, NEW, TRUE, MUTED = "#eb6834", "#2a78d6", "#52514e", "#898781"
CREDIT = "1 球・1 人のみ。データ: OpenBiomechanics Project / Driveline Baseball（CC BY-NC-SA 4.0）"
OUT = Path("results/score")
VIEW = {"15": "右後ろ", "16": "真後ろ", "18": "右前", "19": "左前", "20": "左後ろ", "22": "右横"}


def bars():
    d = json.loads((OUT / "a3i.json").read_text())["cameras"]
    cams = [str(c) for c in score.FREEZE["scoring_cameras"]]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.9), sharey=True)
    for ax, title, unit, get in (
            (axes[0], "ひじの角度のずれ", "度", lambda c, a: d[c][a]["elbow_flexion"]["rmse"]),
            (axes[1], "体の前後の傾きのずれ", "度", lambda c, a: d[c][f"{a}_level"]["trunk_tilt"]["rmse"]),
            (axes[2], "関節の位置のずれ", "cm", lambda c, a: d[c][f"{a}_pa_cm"]["median"])):
        for i, c in enumerate(cams):
            o, n = get(c, "A3D"), get(c, "A3I")
            ax.plot([o, n], [i, i], color="#c3c2b7", lw=2, zorder=1)
            ax.scatter(o, i, s=80, color=OLD, zorder=2)
            ax.scatter(n, i, s=80, color=NEW, zorder=3)
        ax.set_title(title, loc="left", fontsize=14)
        ax.set_xlim(0, None)
        ax.set_xlabel(f"{unit}（小さいほど正確）")
        ax.grid(axis="x", color="#e1e0d9", lw=0.8)
        ax.set_axisbelow(True)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(range(len(cams)), [VIEW[c] for c in cams], color="#0b0b0b")
    axes[0].set_ylim(len(cams) - 0.5, -0.5)
    dot = dict(marker="o", ls="", ms=9)
    fig.legend(handles=[plt.Line2D([], [], color=OLD, label="2023 年の方式（2D の関節 → 3D に変換）", **dot),
                        plt.Line2D([], [], color=NEW, label="2026 年のモデル（画像から直接 3D）", **dot)],
               loc="upper center", ncol=2, frameon=False)
    fig.text(0.01, 0.01, f"縦は投手から見たカメラの位置。体の傾きはカメラの傾きを補正して比較。{CREDIT}", color=MUTED, fontsize=9.5)
    fig.tight_layout(rect=(0, 0.04, 1, 0.92))
    fig.savefig(OUT / "a3i_vs_a3d.png", dpi=130)
    plt.close(fig)


def gif(c=15):
    J1 = score.r1_joints(theia_ref.load("work/theia.c3d"), score.FREEZE["c3d_offsets"][0])
    T = score.smooth(J1)
    fc = int(np.flatnonzero(score.VF == score.FREEZE["foot_contact_video"])[0])
    fwd = measures.throw_direction(T, score.FREEZE["arm"], np.array([0, 0, 1.0]), fc)
    root = lift3d.fetch()
    names = sorted(T)
    B = np.stack([T[k] for k in names], 1)
    panels = [("8 台のカメラ（正解）", TRUE, B)]
    for title, colour, raw in (("2023 年の方式", OLD, score_a3i.a3d_raw(c, lift3d.load_model(root), root)),
                               ("2026 年のモデル", NEW, score_a3i.a3i_raw(c))):
        J = score.smooth(raw)
        A = np.stack([J[k] for k in names], 1)
        for i in range(len(A)):
            s, R, t = score.umeyama(A[i], B[i])
            A[i] = s * A[i] @ R.T + t
        panels.append((title, colour, A))
    ix = {k: i for i, k in enumerate(names)}
    bones = [("shoulder_l", "shoulder_r"), ("hip_l", "hip_r"), ("shoulder_l", "hip_l"), ("shoulder_r", "hip_r")]
    bones += [(f"{a}_{s}", f"{b}_{s}") for a, b in score_a3i.LIMBS for s in "lr"]
    frames = [i for i in range(len(score.VF)) if 820 <= score.VF[i] <= 1020][::5]
    x, z = B @ fwd, B[..., 2]
    x0, x1 = x[frames].min() - 0.25, x[frames].max() + 0.25
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 4.6))
    fig.subplots_adjust(left=0.01, right=0.99, top=0.84, bottom=0.08, wspace=0.02)
    fig.text(0.01, 0.94, "右後ろの 1 台のカメラだけから復元した 3D を、真横から見たところ", fontsize=13.5)
    fig.text(0.01, 0.02, f"太線 = 投げる腕。位置と大きさは正解に合わせて表示。{CREDIT}", color=MUTED, fontsize=8.5)

    def update(i):
        for ax, (title, colour, A) in zip(axes, panels):
            ax.cla()
            ax.axis("off")
            for k, (shown, col, al) in enumerate(((B, TRUE, 0.22), (A, colour, 1))):
                for a, b in bones:
                    arm = {a, b} <= {"shoulder_l", "elbow_l", "wrist_l"}
                    P = shown[i][[ix[a], ix[b]]]
                    ax.plot(P @ fwd, P[:, 2], color=col, alpha=al, lw=5 if arm else 2.5, solid_capstyle="round")
            ax.set(xlim=(x0, x1), ylim=(-0.1, z[frames].max() + 0.1), aspect="equal")
            ax.set_title(title, fontsize=13)

    animation.FuncAnimation(fig, update, frames=frames + [frames[-1]] * 8).save(
        OUT / "a3i_skeleton.gif", writer="pillow", fps=12, dpi=80)


if __name__ == "__main__":
    bars()
    gif()
