#!/usr/bin/env python3
"""Merge an uninterrupted run (t = 0 to its end) with its extension restarted from checkpoint T0
into one case directory for ht_coupled_analysis.py and the other package scripts.

History files (tip displacement, forces, forcesPlate) and fsiResiduals.dat: rows of the original
with t <= T0, then every row of the extension (t > T0). The extension thus replaces the original's
steps after T0 (L2: 11.7516-12 s). Logs are linked: the original log, then the extension log,
which ht_coupled_analysis.py reads in that order (a later step value overrides).

    python3 merge_t16.py ORIGINAL EXTENSION T0 OUT
"""
import os
import sys
from pathlib import Path

orig, ext, t0, out = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
T0 = float(t0)
HIST = ("solidPointDisplacement_pointDisp.dat", "fluid/forces/{}/force.dat",
        "fluid/forcesPlate/{}/force.dat")


def split(lines, keep):
    """header/comment lines and the data rows with keep(t) true"""
    head, data = [], []
    for ln in lines:
        s = ln.split()
        try:
            t = float(s[0])
        except (ValueError, IndexError):
            head.append(ln)
            continue
        if keep(t):
            data.append(ln)
    return head, data


for h in HIST:
    if h.startswith("fluid"):
        a, b, o = h.format("0"), h.format(t0), h.format("0")
    else:
        a, b, o = "0/" + h, t0 + "/" + h, "0/" + h
    ha, da = split((orig / "postProcessing" / a).read_text().splitlines(), lambda t: t <= T0 + 1e-9)
    _, db = split((ext / "postProcessing" / b).read_text().splitlines(), lambda t: t > T0 + 1e-9)
    p = out / "postProcessing" / o
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(ha + da + db) + "\n")
    print(f"{o}: {len(da)} rows to {T0} + {len(db)} rows of the extension")
ha, da = split((orig / "postProcessing/fsiResiduals.dat").read_text().splitlines(), lambda t: t <= T0 + 1e-9)
_, db = split((ext / "postProcessing/fsiResiduals.dat").read_text().splitlines(), lambda t: t > T0 + 1e-9)
(out / "postProcessing/fsiResiduals.dat").write_text("\n".join(ha[:1] + da + db) + "\n")
print(f"fsiResiduals.dat: {len(da)} + {len(db)} rows")
for lg in sorted(orig.glob("log.solids4Foam*")) + sorted(ext.glob("log.solids4Foam.from*")):
    dst = out / (lg.name if lg.parent == orig else lg.name)
    if dst.is_symlink():
        dst.unlink()
    os.symlink(lg.resolve(), dst)
    print("log", dst.name, "->", lg)
