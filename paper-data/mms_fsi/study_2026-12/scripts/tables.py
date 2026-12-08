#!/usr/bin/env python3
"""Tables of the MMS revision study from collected/errors.csv (and the paper's partitioned_final CSVs).

  tables.py <collected_dir> <paper_partitioned_final_dir> > tables.md
"""
import csv
import math
import os
import sys

C = sys.argv[1]
P = sys.argv[2]
rows = list(csv.DictReader(open(os.path.join(C, "errors.csv"))))
cpl = list(csv.DictReader(open(os.path.join(C, "coupling.csv"))))
Q = ["U_L2", "p_L2", "D_L2", "Us_L2", "intD_L2", "intTrac_L2", "intP_L2", "U_Linf", "p_Linf"]


def get(series, n, dt=None, t="0.4"):
    for r in rows:
        if r["series"] == series and int(r["n"]) == n and r["time"] == t and (dt is None or abs(float(r["dt"]) - dt) < 1e-12):
            return r
    return None


def paper(name, n, t="0.4"):
    f = os.path.join(P, name + "_errors.csv")
    for r in csv.DictReader(open(f)):
        if r["mesh"] == "n%d" % n and abs(float(r["time"]) - float(t)) < 1e-9:
            return r
    return None


def order(a, b, ratio=2.0):
    return math.log(a / b) / math.log(ratio) if a and b and a > 0 and b > 0 else float("nan")


def fmt(x):
    return "%.3e" % x if x is not None else "-"


def series_table(title, series, ns, dt=None, t="0.4", qs=Q):
    print("\n#### %s (t = %s)\n" % (title, t))
    print("| quantity | " + " | ".join("n%d" % n for n in ns) + " | orders |")
    print("|---|" + "---|" * len(ns) + "---|")
    for q in qs:
        v = []
        for n in ns:
            r = get(series, n, dt if dt is None or not callable(dt) else dt(n), t)
            v.append(float(r[q]) if r else None)
        o = ", ".join("%.2f" % order(v[i], v[i + 1]) if v[i] and v[i + 1] else "-" for i in range(len(v) - 1))
        print("| %s | %s | %s |" % (q, " | ".join(fmt(x) for x in v), o))


if __name__ == "__main__":
    NS = [16, 32, 64, 128]
    comb = lambda n: 0.32 / n  # noqa: E731
    # Task 1: all-measure vs paper and either-measure
    for C_, pname in (("A", "aitken_full"), ("R", "robin_full_visc")):
        print("\n### Task 1, %s: change all-measure vs paper (either-measure), t = 0.4\n" % C_)
        print("| quantity | " + " | ".join("n%d paper | n%d all6 | rel. change" % (n, n) for n in NS) + " |")
        print("|---|" + "---|" * (3 * len(NS)) )
        for q in Q:
            cells = []
            for n in NS:
                pr = paper(pname, n)
                ar = get("c-%s-all6" % C_, n, comb(n))
                pv = float(pr[q]) if pr and q in pr else None
                av = float(ar[q]) if ar else None
                rc = "%+.1e" % ((av - pv) / pv) if pv and av else "-"
                cells += [fmt(pv), fmt(av), rc]
            print("| %s | %s |" % (q, " | ".join(cells)))
        for s in ("leg6", "all6"):
            series_table("%s %s combined" % (C_, s), "c-%s-%s" % (C_, s), NS, comb)
        print("\n#### %s tolerance independence: all7 and all7ts vs all6, relative change\n" % C_)
        print("| quantity | n64 all7 | n128 all7 | n128 all7ts | n64→n128 change all6 |")
        print("|---|---|---|---|---|")
        for q in Q:
            a6 = {n: get("c-%s-all6" % C_, n, comb(n)) for n in (64, 128)}
            a7 = {n: get("c-%s-all7" % C_, n, comb(n)) for n in (64, 128)}
            ts = get("c-%s-all7ts" % C_, 128, comb(128))
            def rel(x, y):
                return "%+.1e" % ((float(x[q]) - float(y[q])) / float(y[q])) if x and y else "-"
            lv = rel(a6[128], a6[64])
            print("| %s | %s | %s | %s | %s |" % (q, rel(a7[64], a6[64]), rel(a7[128], a6[128]), rel(ts, a6[128]), lv))
    for C_ in ("A", "R"):
        series_table("flat %s all6" % C_, "cf-%s-all6" % C_, NS, comb)
    # Task 2
    for C_ in ("A", "R"):
        series_table("spatial %s, dt = 1.25e-3" % C_, "s-%s" % C_, NS, 0.00125)
        a, b = get("s-%s" % C_, 128, 0.00125), get("s-%s" % C_, 128, 0.000625)
        if a and b:
            print("\nn128, dt 1.25e-3 -> 6.25e-4, relative change: " +
                  ", ".join("%s %+.1e" % (q, (float(b[q]) - float(a[q])) / float(a[q])) for q in Q))
    # raw errors on fixed meshes vs dt
    for lab, ser in (("A n64", ["t-A", "s-A"]), ("R n64", ["t-R", "s-R"]), ("A n128", ["t-A", "c-A-all6", "s-A"])):
        pass
    # Task 3 and 4: combined tables
    for s in ("c-A-ns", "c-A-sin4", "c-R-sin4", "c-A-ddtc", "c-R-ddtc", "c-A-nO1", "c-A-noFC", "c-A-noSSG"):
        series_table(s + " combined", s, NS, comb)
    series_table("spatial A sin4, dt = 1.25e-3", "s-A-sin4", NS, 0.00125)
    a, b = get("s-A-sin4", 128, 0.00125), get("s-A-sin4", 128, 0.000625)
    if a and b:
        print("\nsin4 n128, dt 1.25e-3 -> 6.25e-4, relative change: " +
              ", ".join("%s %+.1e" % (q, (float(b[q]) - float(a[q])) / float(a[q])) for q in Q))
    print("\n### Coupling statistics\n")
    print("| series | n | dt | mean it | max it | at max | max r1 | max r2 | wall s | ranks |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for r in sorted(cpl, key=lambda r: (r["series"], int(r["n"]), -float(r["dt"]))):
        print("| " + " | ".join(r[k] for k in ("series", "n", "dt", "mean_iterations", "max_iterations",
                                               "steps_at_nOuterCorr", "max_final_residual1", "max_final_residual2",
                                               "wall_s", "ranks")) + " |")
