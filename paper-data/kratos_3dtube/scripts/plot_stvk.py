"""St Venant-Kirchhoff wall figure: radial and axial displacement at point A of the Kratos BDF2 level-1 runs
with the small-strain linear-elastic and the StVK wall.

Usage: python plot_stvk.py <out.png> <linear history.csv> <StVK history.csv>
"""
import csv
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, INK2, GRID = "#1f1f1e", "#5f5e5a", "#e4e3df"
BLUE, ORANGE = "#2a78d6", "#eb6834"   # validated slots 1-2


def read_kratos(path):
    rows = list(csv.DictReader(open(path)))
    return ([float(r["time"]) * 1e3 for r in rows], [float(r["ur_z250"]) * 1e3 for r in rows],
            [float(r["uz_z250"]) * 1e3 for r in rows])


def main():
    out, lin, stvk = sys.argv[1:4]
    plt.rcParams.update({"font.size": 9.5, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                         "ytick.color": INK2, "axes.linewidth": 0.6, "font.family": "sans-serif"})
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.5, 4.2), dpi=160)
    fig.patch.set_facecolor("white")
    series = [("Kratos L1, small-strain linear-elastic wall", read_kratos(lin), BLUE, "-", 2.0),
              ("Kratos L1, St Venant-Kirchhoff wall", read_kratos(stvk), ORANGE, (0, (4, 2)), 1.6)]
    for ax in (a1, a2):
        ax.grid(True, color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.set_xlabel("time (ms)")
        ax.set_xlim(0, 20)
    for label, (t, rad, axl), color, ls, lw in series:
        a1.plot(t, rad, color=color, linestyle=ls, linewidth=lw, label=label)
        a2.plot(t, axl, color=color, linestyle=ls, linewidth=lw)
    a1.set_ylabel("radial displacement at A (mm)")
    a2.set_ylabel("axial displacement at A (mm)")
    a1.set_title("Radial displacement, point A (BDF2, level 1, Δt 2.5e-5)", loc="left", color=INK, fontsize=10)
    a2.set_title("Axial displacement, point A", loc="left", color=INK, fontsize=10)
    fig.legend(*a1.get_legend_handles_labels(), loc="lower center", bbox_to_anchor=(0.5, -0.06), ncol=2,
               frameon=False, fontsize=9, labelcolor=INK)
    fig.tight_layout()
    fig.savefig(out, facecolor="white", bbox_inches="tight", pad_inches=0.15)
    print("wrote", out)


if __name__ == "__main__":
    main()
