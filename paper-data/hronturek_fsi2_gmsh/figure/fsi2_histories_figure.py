#!/usr/bin/env python3
"""Turek-Hron FSI2, Gmsh family: tip displacement and force histories (L1-L3).

Reads the CSV files written by extract_histories.py and draws, at the full
text width of the paper,

  (a) u_y(t), (b) u_x(t), (c) lift, (d) drag over the five-period QoI window,
  (e), (f) zooms of one u_y maximum and one lift maximum,
  (g) the per-period lift amplitude from t = 7.5 s to the end of the runs,

with the Featflow level-4 table (dt = 0.0005 s) as horizontal lines at
mean +/- amplitude.

Each level is shifted in time so that its last upward u_y crossing before
t = 16 s (the end of its QoI window) is at t' = 0.

    python3 fsi2_histories_figure.py --data-dir data \
        --out ../../../figures/fsi2_gmsh_histories.pdf [--png preview.png]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402

HERE = Path(__file__).resolve().parent
DEFAULT_STYLE = HERE.parents[1] / "figstyle" / "paper.mplstyle"
sys.path.insert(0, str(HERE.parents[1] / "figstyle"))
import figstyle  # noqa: E402  (paper widths and fonts)

# Featflow FSI2 table, level 4, dt = 0.0005 s: (mean, amplitude), mm and N/m
REF = {"uy": (1.30, 81.6), "ux": (-14.85, 12.70), "lift": (0.61, 237.8), "drag": (215.06, 77.65)}
LEVELS = ("L1", "L2", "L3")
STYLE = {"L1": dict(color="#0072B2", ls=(0, (5, 1.5)), lw=0.9),
         "L2": dict(color="#D55E00", ls=(0, (5, 1.2, 1, 1.2)), lw=0.9),
         "L3": dict(color="#000000", ls="-", lw=0.9)}
MARK = {"L1": "o", "L2": "s", "L3": "^"}
REF_STYLE = dict(color="0.35", ls=(0, (1, 1.2)), lw=0.8, zorder=0)
LABEL = {"uy": r"$u_y$ (mm)", "ux": r"$u_x$ (mm)", "lift": r"Lift (N/m)", "drag": r"Drag (N/m)"}
SCALE = {"uy": 1e3, "ux": 1e3, "lift": 1.0, "drag": 1.0}
COL = {"ux": 1, "uy": 2, "drag": 3, "lift": 4}


def use_style(path: Path) -> None:
    figstyle.use()            # registers CMU Serif from the local TeX installation
    plt.style.use(str(path))
    names = {f.name for f in font_manager.fontManager.ttflist}
    if not names & {"Computer Modern Roman", "CMU Serif"}:
        plt.rcParams["font.serif"] = ["cmr10"] + plt.rcParams["font.serif"]
        plt.rcParams["axes.formatter.use_mathtext"] = True


def crossings(t: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Upward crossings of the mean (as ht_coupled_analysis.py)."""
    mean = y.mean()
    band = 0.25 * (y.max() - y.min())
    out, armed = [], y[0] < mean - band
    for k in range(1, len(y)):
        if y[k] < mean - band:
            armed = True
        elif armed and y[k] >= mean:
            a, b = y[k - 1] - mean, y[k] - mean
            out.append(t[k - 1] + a / (a - b) * (t[k] - t[k - 1]))
            armed = False
    return np.array(out)


def load(data_dir: Path) -> dict:
    out = {}
    for lev in LEVELS:
        d = np.loadtxt(data_dir / f"fsi2_gmsh_{lev}_histories.csv", delimiter=",", skiprows=1)
        cr = crossings(d[:, 0], d[:, 2])
        bounds = cr[-6:]                      # five full periods: the QoI window
        h = {"t": d[:, 0] - bounds[-1], "bounds": bounds - bounds[-1], "t0": bounds[-1],
             "cr": cr, "tabs": d[:, 0], **{q: d[:, c] * SCALE[q] for q, c in COL.items()}}
        # per-period lift amplitude over all full periods of the file
        amp = []
        for a, b in zip(cr[:-1], cr[1:]):
            m = (d[:, 0] >= a) & (d[:, 0] <= b)
            amp.append((a, 0.5 * (h["lift"][m].max() - h["lift"][m].min())))
        h["lift_amp"] = np.array(amp)
        out[lev] = h
    return out


def ref_lines(ax, q: str, which=("max", "min")) -> None:
    mean, amp = REF[q]
    if "max" in which:
        ax.axhline(mean + amp, **REF_STYLE)
    if "min" in which:
        ax.axhline(mean - amp, **REF_STYLE)


def panel_label(ax, s: str) -> None:
    ax.text(0.015, 0.97, s, transform=ax.transAxes, ha="left", va="top",
            bbox=dict(facecolor="white", edgecolor="none", pad=0.6))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-dir", type=Path, default=HERE / "data")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--png", type=Path, help="optional PNG preview")
    ap.add_argument("--style", type=Path, default=DEFAULT_STYLE)
    a = ap.parse_args()
    use_style(a.style)
    h = load(a.data_dir)
    h3 = h["L3"]
    for lev in LEVELS:
        print(f"{lev}: shift t0 = {h[lev]['t0']:.4f} s, window {h[lev]['bounds'][0]:.4f}-0 s")

    fig = plt.figure(figsize=(figstyle.TEXTWIDTH, 5.0))
    gs = fig.add_gridspec(3, 6, height_ratios=[1, 1, 1.05], hspace=0.42, wspace=1.6,
                          left=0.09, right=0.99, top=0.95, bottom=0.08)
    main_axes = {"uy": fig.add_subplot(gs[0, :3]), "ux": fig.add_subplot(gs[0, 3:]),
                 "lift": fig.add_subplot(gs[1, :3]), "drag": fig.add_subplot(gs[1, 3:])}
    t_lo = h3["bounds"][0]
    for (q, ax), lab in zip(main_axes.items(), "abcd"):
        ref_lines(ax, q)
        for lev in LEVELS:
            m = h[lev]["t"] >= t_lo - 0.02
            ax.plot(h[lev]["t"][m], h[lev][q][m], label=lev, **STYLE[lev])
        ax.set_xlim(t_lo, 0.0)
        ax.set_ylabel(LABEL[q])
        panel_label(ax, f"({lab})")
        if q in ("lift", "drag"):
            ax.set_xlabel(r"$t - t_0$ (s)")
    main_axes["uy"].set_ylim(-100, 125)
    main_axes["ux"].set_ylim(-33, 6)
    main_axes["lift"].set_ylim(-300, 380)
    main_axes["drag"].set_ylim(120, 330)

    # zooms around the extremum of the last period of the window
    zooms = [("uy", "max", "(e)"), ("lift", "max", "(f)")]
    zoom_axes = [fig.add_subplot(gs[2, 2 * k:2 * k + 2]) for k in range(2)]
    period = -h3["bounds"][-2]
    for (q, kind, lab), ax in zip(zooms, zoom_axes):
        half = {"uy": 0.03, "lift": 0.012}[q]
        m3 = (h3["t"] >= -period + half) & (h3["t"] <= -half)
        k3 = np.argmax(h3[q][m3])
        tc = h3["t"][m3][k3]
        ref_lines(ax, q, which=(kind,))
        ys = []
        for lev in LEVELS:
            m = np.abs(h[lev]["t"] - tc) <= half
            ax.plot(h[lev]["t"][m], h[lev][q][m], **STYLE[lev])
            ys.append(h[lev][q][m])
        ys = np.concatenate(ys)
        refv = REF[q][0] + REF[q][1]
        lo, hi = min(refv, ys.max()), max(refv, ys.max())
        pad = 0.35 * (hi - lo)
        ax.set_ylim(lo - 2.2 * pad, hi + 0.6 * pad)
        ax.set_xlim(tc - half, tc + half)
        ax.set_xlabel(r"$t - t_0$ (s)")
        ax.set_ylabel(LABEL[q])
        ax.locator_params(axis="x", nbins=3)
        panel_label(ax, lab)
        main_axes[q].axvspan(tc - half, tc + half, color="0.85", lw=0, zorder=-1)

    # per-period lift amplitude: saturation and the slow modulation after it
    ax = fig.add_subplot(gs[2, 4:])
    for lev in LEVELS:
        la = h[lev]["lift_amp"]
        ax.plot(la[:, 0], la[:, 1], marker=MARK[lev], ms=2.6, **STYLE[lev])
    w0, w1 = h3["t0"] + h3["bounds"][0], h3["t0"]
    ax.axvspan(w0, w1, color="0.9", lw=0, zorder=-1)
    ax.axhline(REF["lift"][1], **REF_STYLE)
    ax.set_xlabel(r"start of period (s)")
    ax.set_ylabel(r"Lift amplitude (N/m)")
    ax.set_ylim(234, 258)
    ax.set_xlim(7.35, max(h[lev]["lift_amp"][-1, 0] for lev in LEVELS) + 0.35)
    ax.set_xticks([8, 10, 12, 14])
    panel_label(ax, "(g)")

    handles = [plt.Line2D([], [], label=lev, **STYLE[lev]) for lev in LEVELS]
    handles += [plt.Line2D([], [], label="Featflow, level 4", **REF_STYLE)]
    fig.legend(handles=handles, loc="upper center", ncol=4, bbox_to_anchor=(0.54, 1.005),
               handlelength=2.6, columnspacing=1.2)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.out)
    if a.png:
        fig.savefig(a.png, dpi=200)
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
