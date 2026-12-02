"""Per-step PIMPLE outer-loop statistics from a solids4Foam log.
Usage: python3 parse_log.py LOG OUT_CSV
For each fluid solve: number of outer iterations, whether residualControl was
met ("PIMPLE: converged"), and the measures pimpleControl checks (the initial
residual of the last Ux, Uy and p solve of an outer iteration) for the last
non-final outer iteration and for the final one."""
import csv, re, sys
re_time = re.compile(r"^Time = ([-+0-9.eE]+)$")
re_coup = re.compile(r"^Time = ([-+0-9.eE]+), iteration: (\d+)$")
re_solve = re.compile(r"Solving for (Ux|Uy|p), Initial residual = ([-+0-9.eE]+)")
re_conv = re.compile(r"^PIMPLE: converged in (\d+) iterations")
re_nconv = re.compile(r"^PIMPLE: not converged within (\d+) iterations")

steps = []
step = None
fluid = None     # current fluid solve
iters = []       # list of dicts of last residual per field, one per outer it

def close_fluid(status, n):
    global fluid, iters
    last = iters[-1] if iters else {}
    prev = iters[-2] if len(iters) > 1 else {}
    step["solves"].append({
        "outer": len(iters), "met": status, "limit_n": n,
        "U_chk": max(prev.get("Ux", float("nan")), prev.get("Uy", float("nan"))),
        "p_chk": prev.get("p", float("nan")),
        "U_fin": max(last.get("Ux", float("nan")), last.get("Uy", float("nan"))),
        "p_fin": last.get("p", float("nan")),
    })
    fluid = None
    iters = []

with open(sys.argv[1], errors="replace") as f:
    for line in f:
        line = line.rstrip("\n")
        m = re_time.match(line)
        if m:
            step = {"t": float(m.group(1)), "coupling": 0, "solves": []}
            steps.append(step)
            continue
        m = re_coup.match(line)
        if m and step is not None:
            step["coupling"] = int(m.group(2))
            continue
        if line.startswith("Evolving fluid model"):
            fluid = True
            iters = []
            continue
        if fluid is None:
            continue
        if line.startswith("PIMPLE: iteration"):
            iters.append({})
            continue
        m = re_solve.search(line)
        if m and iters:
            iters[-1][m.group(1)] = float(m.group(2))
            continue
        m = re_conv.match(line)
        if m:
            close_fluid(1, int(m.group(1)))
            continue
        m = re_nconv.match(line)
        if m:
            close_fluid(0, int(m.group(1)))
            continue

cols = ["time", "coupling_its", "fluid_solves", "fluid_solves_unconverged",
        "max_outer", "last_outer", "last_met", "last_U_checked",
        "last_p_checked", "last_U_final", "last_p_final",
        "max_U_checked_unconverged", "max_p_checked_unconverged"]
with open(sys.argv[2], "w", newline="") as out:
    w = csv.writer(out)
    w.writerow(cols)
    for s in steps:
        sv = s["solves"]
        if not sv:
            continue
        last = sv[-1]
        unc = [x for x in sv if not x["met"]]
        w.writerow([
            s["t"], s["coupling"], len(sv), len(unc),
            max(x["outer"] for x in sv), last["outer"], last["met"],
            "%.3e" % last["U_chk"], "%.3e" % last["p_chk"],
            "%.3e" % last["U_fin"], "%.3e" % last["p_fin"],
            "%.3e" % max([x["U_chk"] for x in unc], default=0.0),
            "%.3e" % max([x["p_chk"] for x in unc], default=0.0),
        ])
