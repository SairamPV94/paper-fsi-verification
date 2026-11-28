#!/usr/bin/env python3
"""Switch the fluid plate conditions of processor*/<t>/fluid/{p,U} to Robin.

Binary field files: only the text 'type' keyword of the plate patch changes,
as in the TurekHron2006 verification script (set_robin_conditions)."""
import re, sys
from pathlib import Path
case, t = Path(sys.argv[1]), sys.argv[2]
n = 0
for proc in sorted(case.glob("processor*")):
    for field, cond in (("p", b"elasticWallPressure"), ("U", b"elasticWallVelocity")):
        path = proc / t / "fluid" / field
        data = path.read_bytes()
        new, count = re.subn(rb"(\n\s*plate\s*\{\s*type\s+)\w+;", rb"\g<1>" + cond + b";", data)
        if count != 1:
            sys.exit(f"plate entry not found exactly once in {path} ({count})")
        path.write_bytes(new)
        n += 1
print(f"switched {n} files at t = {t}")
