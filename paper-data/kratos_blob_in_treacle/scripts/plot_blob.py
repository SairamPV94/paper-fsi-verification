#!/usr/bin/env python3
"""Figures for the Kratos blobInTreacle runs (need matplotlib).

histories.png: u_x(A), u_y(A) and the interface force Fr against time for the five mesh levels, Δt 0.01 s.
levels.png:    u_x(A) and the vertical force against the mesh factor at t = 1 s and at the steady state
               (Fr from the reactions, Ff from the direct traction integral), and the change of u_x(A)
               and Fr_y between successive time steps at factor 4.

Usage (from this folder): python scripts/plot_blob.py --runs runs --out figures
"""
import argparse
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, INK2, GRID = "#1f1f1e", "#5f5e5a", "#e4e3df"
BLUE, ORANGE = "#2a78d6", "#eb6834"
RAMP = ["#9ec2ee", "#6aa2e3", "#2a78d6", "#1f5aa3", "#143c6e"]   # one hue, light (coarse) to dark (fine)
MESH = [(0.5, "f0.5_dt0.01_bdf2"), (1, "f1_dt0.01_bdf2"), (2, "f2_dt0.01_bdf2"), (4, "f4_dt0.01_bdf2"),
        (8, "f8_dt0.01_bdf2")]
DT = [(0.02, "f4_dt0.02_bdf2_t2"), (0.01, "f4_dt0.01_bdf2"), (0.005, "f4_dt0.005_bdf2_t2"),
      (0.0025, "f4_dt0.0025_bdf2_t2")]


def history(run):
    rows = list(csv.DictReader(open(os.path.join(run, "history.csv"))))
    return {k: [float(r[k]) for r in rows] for k in rows[0]}


def at(h, t):
    i = min(range(len(h["time"])), key=lambda j: abs(h["time"][j] - t))
    return {k: v[i] for k, v in h.items()}


def style(ax, xlabel):
    ax.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.set_xlabel(xlabel)


def title(ax, text):
    ax.set_title(text, loc="left", color=INK, fontsize=10)


def histories_figure(runs, out):
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 6.8), dpi=160)
    panels = [("ux_A", "u_x(A) (m)", "u_x(A)"), ("uy_A", "u_y(A) (m)", "u_y(A)"),
              ("Frx", "Fr_x (N/m)", "Fr_x, horizontal force on the solid"),
              ("Fry", "Fr_y (N/m)", "Fr_y, vertical force on the solid")]
    for (f, run), color in zip(MESH, RAMP):
        h = history(os.path.join(runs, run))
        for ax, (k, _, _) in zip(axes.flat, panels):
            ax.plot(h["time"], h[k], color=color, linewidth=1.8, label=f"factor {f:g}")
    for ax, (_, ylabel, name) in zip(axes.flat, panels):
        style(ax, "time (s)")
        ax.set_xlim(0, 10)
        ax.set_ylabel(ylabel)
        title(ax, name)
    axes[0, 0].legend(loc="lower right", frameon=False, fontsize=8.5, labelcolor=INK)
    fig.tight_layout()
    fig.savefig(out, facecolor="white", bbox_inches="tight", pad_inches=0.15)
    print("wrote", out)


def levels_figure(runs, out):
    fig, axes = plt.subplots(2, 3, figsize=(13, 7.0), dpi=160)
    hs = [history(os.path.join(runs, run)) for _, run in MESH]
    fs = [f for f, _ in MESH]
    for j, (t, name) in enumerate(((1.0, "t = 1 s"), (10.0, "steady state"))):
        a_u, a_f = axes[0, j], axes[1, j]
        a_u.plot(fs, [at(h, t)["ux_A"] for h in hs], color=BLUE, linewidth=2.0, marker="s", markersize=6,
                 label="u_x(A)")
        a_f.plot(fs, [at(h, t)["Fry"] for h in hs], color=BLUE, linewidth=2.0, marker="s", markersize=6,
                 label="Fr_y (interface reactions)")
        a_f.plot(fs, [at(h, t)["Ffy"] for h in hs], color=ORANGE, linewidth=2.0, linestyle=(0, (4, 2)),
                 marker="D", markersize=5.5, label="Ff_y (direct traction integral)")
        for ax in (a_u, a_f):
            style(ax, "mesh factor (cells per direction relative to factor 1)")
            ax.set_xscale("log", base=2)
            ax.set_xticks(fs)
            ax.set_xticklabels([f"{f:g}" for f in fs])
        a_u.set_ylabel("u_x(A) (m)")
        a_f.set_ylabel("vertical force on the solid (N/m)")
        title(a_u, f"u_x(A), {name}, Δt 0.01 s")
        title(a_f, f"vertical force, {name}, Δt 0.01 s")
    axes[1, 0].legend(loc="lower right", frameon=False, fontsize=8.5, labelcolor=INK)
    hd = [history(os.path.join(runs, run)) for _, run in DT]
    dts = [d for d, _ in DT]
    for ax, k, label in ((axes[0, 2], "ux_A", "u_x(A)"), (axes[1, 2], "Fry", "Fr_y")):
        for t, color, marker in ((1.0, BLUE, "s"), (2.0, ORANGE, "D")):
            ch = [abs(at(hd[i], t)[k] - at(hd[i + 1], t)[k]) for i in range(len(hd) - 1)]
            ax.plot(dts[:-1], ch, color=color, linewidth=2.0, marker=marker, markersize=5.5, label=f"t = {t:g} s")
        ref = [abs(at(hd[1], 1.0)[k] - at(hd[2], 1.0)[k]) * (d / dts[1]) ** 2 for d in dts[:-1]]
        ax.plot(dts[:-1], ref, color=INK2, linewidth=1.0, linestyle=(0, (1.5, 2)), label="slope 2")
        style(ax, "Δt (s)")
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks(dts[:-1])
        ax.set_xticklabels([f"{d:g}" for d in dts[:-1]])
        ax.set_ylabel(f"|{label}(Δt) − {label}(Δt/2)|")
        title(ax, f"{label}, change on halving Δt, factor 4")
        ax.legend(loc="lower right", frameon=False, fontsize=8.5, labelcolor=INK)
    fig.tight_layout()
    fig.savefig(out, facecolor="white", bbox_inches="tight", pad_inches=0.15)
    print("wrote", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default="runs")
    ap.add_argument("--out", default="figures")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    plt.rcParams.update({"font.size": 9.5, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                         "ytick.color": INK2, "axes.linewidth": 0.6, "font.family": "sans-serif"})
    histories_figure(a.runs, os.path.join(a.out, "histories.png"))
    levels_figure(a.runs, os.path.join(a.out, "levels.png"))


if __name__ == "__main__":
    main()
