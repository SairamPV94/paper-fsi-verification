"""Patch the tutorial's fvSolution.relaxed for an outer-iteration variant.
Usage: python3 patch_fvsolution.py FILE VARIANT   (base30 | it100 | tight100)"""
import re, sys
path, variant = sys.argv[1], sys.argv[2]
text = open(path).read()
if variant == "base30":
    pass
elif variant in ("it100", "tight100"):
    text, n = re.subn(r"nOuterCorrectors\s+30;", "nOuterCorrectors    100;", text)
    assert n == 1
    if variant == "tight100":
        # linear solver tolerances of p|pFinal and U|UFinal (not cellMotionU)
        for key in ('"p|pFinal"', '"U|UFinal"'):
            i = text.index(key)
            j = text.index("}", i)
            block = text[i:j]
            new, n = re.subn(r"tolerance\s+1e-09;", "tolerance       1e-10;", block)
            assert n == 1, key
            text = text[:i] + new + text[j:]
        i = text.index("    residualControl\n")
        j = text.index("\nrelaxationFactors")
        block = text[i:j]
        block, n1 = re.subn(r"tolerance\s+1e-4;", "tolerance   1e-5;", block)
        block, n2 = re.subn(r"tolerance\s+1e-6;", "tolerance   1e-7;", block)
        assert n1 == 1 and n2 == 1
        text = text[:i] + block + text[j:]
else:
    raise SystemExit("unknown variant " + variant)
open(path, "w").write(text)
