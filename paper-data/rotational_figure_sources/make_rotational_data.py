"""Derived data of the radial--torsional ring (rotational_*.csv) from the run directories of the tutorial.

Runs  : solids4foam tutorial radialTorsionalRing (PR #637, commit c54acb87c), OpenFOAM-v2512, cell leastSquares
        gradients, newMovingWallVelocity with its default continuity-based wall-normal gradient, dt = 2.5 ms:
        verification/Allverify torsion radial combined M1 M2 M3, and dt2_combined_M2 (the same case at dt/2).
Usage : python3 make_rotational_data.py VERIFICATION_DIR     (the tutorial's verification/, with work/ inside;
        its scripts/analyse_case.py reads the diagnostics; nothing is written there)
Output: ../rotational_{convergence,mixed_terms,normal_stress,timestep,acceptance_counts}.csv

Errors are max_t|q - q_ref| / max_t|q_ref| over the window, t > 2 dt. The rotational_earlier_*.csv files are not
written here: they belong to an earlier solids4foam version with a zero wall-normal velocity gradient.
"""
import csv, math, os, re, sys
sys.dont_write_bytecode = True
import numpy as np

here = os.path.dirname(os.path.abspath(__file__))
ver = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(ver, "scripts"))
import analyse_case as AC  # noqa: E402

MESH = ("M1", "M2", "M3")
MEMBERS = {"C_n2": "combined", "T_n2": "torsion", "R_n2": "radial"}     # n2: two non-orthogonal correctors
ROT = ["alpha_B", "T_B", "sig_rt", "T_A", "H_s", "H_f", "w_wall"]
RAD = ["P_wall", "KE_s", "u_B", "bdot", "Q", "sig_rr", "p_b", "sig_nv"]
WINDOWS = {"0-2": 2.0, "0-1.8": 1.8}
work = lambda c: os.path.join(ver, "work", c)  # noqa: E731
L = {(c, m): AC.load(work(f"{c}_{m}")) for c in MEMBERS.values() for m in MESH}
half = AC.load(work("dt2_combined_M2"))


def write(name, header, rows):
    with open(os.path.join(here, "..", f"rotational_{name}.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def sel(t, end):
    return (t > 2 * (t[1] - t[0]) + 1e-9) & (t <= end + 1e-9)


def peak(x):
    return float(np.max(np.abs(x)))


def order(a, b):
    return f"{math.log2(a / b):.2f}"


# convergence against the reference and of the meshes with each other (p_self)
rows = []
for fam, c in MEMBERS.items():
    for wn, end in WINDOWS.items():
        for q in (RAD if c == "radial" else ROT + RAD):
            s = sel(L[c, "M1"][0], end)
            R = [peak(L[c, m][2][q][s]) for m in MESH]
            E = [peak(L[c, m][1][q][s] - L[c, m][2][q][s]) / r for m, r in zip(MESH, R)]
            d = [peak(L[c, a][1][q][s] - L[c, b][1][q][s]) for a, b in (("M1", "M2"), ("M2", "M3"))]
            rows.append([fam, wn, q, f"{R[2]:.6g}"] + [f"{e:.4e}" for e in E] + [order(*E[:2]), order(*E[1:]), order(*d)])
write("convergence", "family,window,qoi,peak_ref_M3,Emax_M1,Emax_M2,Emax_M3,p12_max,p23_max,p_self_max".split(","), rows)

# mixed terms: combined - torsion, and the three-way term combined - radial - torsion
rows = []
for wn, end in WINDOWS.items():
    for term, q, sub in (("d_alpha", "alpha_B", ["torsion"]), ("d_T", "T_B", ["torsion"]), ("d_srt", "sig_rt", ["torsion"]),
                         ("d_Hf", "H_f", ["torsion"]), ("d3_u", "u_B", ["torsion", "radial"]),
                         ("d3_srr", "sig_rr", ["torsion", "radial"])):
        S, E = [], []
        for m in MESH:
            s = sel(L["combined", m][0], end)
            f = lambda i: L["combined", m][i][q][s] - sum(L[c, m][i][q][s] for c in sub)  # noqa: E731
            S.append(peak(f(2)))
            E.append(peak(f(1) - f(2)))
        for m, a, b in zip(MESH, S, E):
            comb = peak(L["combined", m][2][q][sel(L["combined", m][0], end)])
            rows.append([wn, term, m, f"{a:.3e}", f"{a / comb:.3f}", f"{b:.3e}", f"{b / a:.3e}", order(*E[:2]), order(*E[1:])])
write("mixed_terms", "window,term,mesh,signal,signal_over_combined,error,err_over_sig,p12,p23".split(","), rows)

# normal stress: transmitted viscous fraction (median of sig_nv/ref where |ref| > 0.2 max|ref|) and L2-in-time errors (Pa)
rows = []
for c in MEMBERS.values():
    for m in MESH:
        t, n, r, _ = L[c, m]
        s = sel(t, 2.0)
        big = np.abs(r["sig_nv"]) > 0.2 * peak(r["sig_nv"])
        e = {q: (n[q] - r[q])[s] for q in ("p_b", "sig_nv", "sig_rr")}
        rows.append([c, m, f"{np.median(n['sig_nv'][big] / r['sig_nv'][big]):.3f}"]
                    + [f"{np.sqrt(np.mean(x * x)):.3g}" for x in e.values()] + [f"{peak(x):.3g}" for x in e.values()]
                    + [f"{np.corrcoef(e['p_b'], e['sig_nv'])[0, 1]:.2f}"])
write("normal_stress", ("member,mesh,sig_nv_fraction_median,L2_p_b_Pa,L2_sig_nv_Pa,L2_sig_rr_Pa,"
                        "max_p_b_Pa,max_sig_nv_Pa,max_sig_rr_Pa,corr_p_b_sig_nv").split(","), rows)

# time step: combined M2 at dt and dt/2, each against the reference, and their difference at the common times
rows = []
t, n, r, _ = L["combined", "M2"]
th, nh, rh, _ = half
ix = np.array([np.argmin(np.abs(th - x)) for x in t])
assert peak(th[ix] - t) < 1e-9
for q in ROT + RAD:
    s, sh = sel(t, 2.0), sel(th, 2.0)
    R = peak(r[q][s])
    rows.append([q, f"{peak((n[q] - r[q])[s]) / R:.4e}", f"{peak((nh[q] - rh[q])[sh]) / R:.4e}",
                 f"{peak((nh[q][ix] - n[q])[s]) / R:.2e}"])
write("timestep", "qoi,E_dt,E_dt_half,max_difference_over_peak".split(","), rows)

# coupling acceptance: criterion met by the last FSI iteration of each step; pressure solves stopped by maxIter
rows = []
NUM = re.compile(r": ([-+0-9.eE]+)$")
for c in [f"{c}_{m}" for c in ("torsion", "combined", "radial") for m in MESH] + ["dt2_combined_M2"]:
    absTol = float(re.search(r"outerCorrAbsoluteTolerance\s+([^;\s]+);",
                             open(os.path.join(work(c), "constant", "fsiProperties")).read()).group(1))
    steps, capped, t = {}, [], None
    for line in open(os.path.join(work(c), "log.solids4Foam"), errors="replace"):
        if line.startswith("Time = "):
            t = float(line.split()[2].rstrip(","))
        elif line.startswith("FSI relative residual1"):
            steps.setdefault(t, [0, 0, 0])[0] = float(NUM.search(line.rstrip()).group(1))
        elif line.startswith("FSI residual2"):
            steps[t][1] = float(NUM.search(line.rstrip()).group(1))
        elif line.startswith("FSI absolute residual"):
            steps[t][2] = float(NUM.search(line.rstrip()).group(1))
        elif "Solving for p," in line and line.rstrip().endswith("Iterations 1000"):
            capped.append((t, float(line.split("Final residual = ")[1].split(",")[0])))
    k = dict(both=0, r1_only=0, r2_only=0, absolute=0)
    strict = 0
    for r1, r2, ab in steps.values():
        a, b = r1 <= 1e-6, r2 <= 1e-6
        assert a or b or ab < absTol
        k["both" if a and b else "r1_only" if a else "r2_only" if b else "absolute"] += 1
        strict += not (a and b) and not ab < absTol
    N = len(steps)
    late = [x for x in capped if x[0] > 0.05]
    rows.append([c, N, *k.values(), f"{100 - 100 * k['both'] / N:.2f}", f"{100 * strict / N:.2f}",
                 f"{100 * (k['r1_only'] + k['r2_only']) / N:.1f}", len(capped) - len(late), len(late),
                 len({x[0] for x in late}), f"{max((x[1] for x in late), default=0):.1e}"])
write("acceptance_counts", ("run,steps,both,r1_only,r2_only,absolute,A_fail_both_measures_test_pct,B_strict_mode_reject_pct,"
                            "single_measure_share_pct,p_solves_at_maxIter_startup,p_solves_at_maxIter_later,"
                            "steps_with_later_maxIter,max_final_residual_later").split(","), rows)
