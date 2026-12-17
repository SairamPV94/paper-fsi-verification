"""Figure rotational_convergence.pdf: reference-error convergence of the radial--torsional ring.

Input : ../rotational_convergence.csv  (max-norm error / max|ref|, window 0-2 s, dt = 2.5 ms; tutorial configuration)
Output: ../../figures/rotational_convergence.pdf
Run   : python3 make_rotational_convergence_figure.py
"""
import csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

here = os.path.dirname(os.path.abspath(__file__))
rows = {(r["family"], r["qoi"]): [float(r[f"Emax_{m}"]) for m in ("M1", "M2", "M3")]
        for r in csv.DictReader(open(os.path.join(here, "..", "rotational_convergence.csv"))) if r["window"] == "0-2"}

h = [4.0, 2.0, 1.0]                      # mesh spacing relative to M3
panels = [("alpha_B", r"rotation $\alpha_B$"),
          ("T_B", r"wall torque $T_B$"),
          ("H_f", r"fluid ang. momentum $H_f$"),
          ("u_B", r"radial displacement $u_B$")]
styles = [("T_n2", "torsion", "#0072B2", "o", "-"),
          ("C_n2", "combined", "#D55E00", "s", "-"),
          ("R_n2", "radial", "#009E73", "^", "--")]

plt.rcParams.update({"font.size": 8, "axes.linewidth": 0.6, "pdf.fonttype": 42})
fig, axs = plt.subplots(1, 4, figsize=(7.2, 2.9), sharey=True)
for ax, (qoi, title) in zip(axs, panels):
    for fam, label, col, mk, ls in styles:
        if (fam, qoi) in rows:
            ax.plot(h, rows[fam, qoi], ls, color=col, lw=1.0, marker=mk, ms=4.5, label=label, zorder=3)
    e0 = 6e-3                            # guides below the data, from a common M1 value
    ax.plot([4, 1], [e0, e0 / 4], "-.", color="0.45", lw=0.9, zorder=1, label="slope 1 (guide)")
    ax.plot([4, 1], [e0, e0 / 16], ":", color="0.45", lw=0.9, zorder=1, label="slope 2 (guide)")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xticks([1, 2, 4]); ax.set_xticklabels(["M3", "M2", "M1"])
    ax.minorticks_off()
    ax.invert_xaxis()
    ax.set_title(title, fontsize=7.5)
    ax.grid(True, which="major", lw=0.3, color="0.85")
axs[0].set_ylabel(r"$\max_t|q-q_\mathrm{ref}|\,/\,\max_t|q_\mathrm{ref}|$")
axs[0].set_ylim(3e-4, 1.2e-1)
h_, l_ = axs[-1].get_legend_handles_labels()
fig.text(0.5, 0.105, "mesh (cell size halves from M1 to M2 and from M2 to M3)", ha="center", fontsize=8)
fig.legend(h_, l_, loc="lower center", ncol=5, fontsize=7, frameon=False)
fig.tight_layout(rect=(0, 0.15, 1, 1))
out = os.path.join(here, "..", "..", "figures", "rotational_convergence.pdf")
fig.savefig(out, metadata={"CreationDate": None, "ModDate": None})
print("wrote", os.path.normpath(out))
