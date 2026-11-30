"""Shared FSI3 set-up, convection part (17 Nov 2026): div(phi,U) Gauss linear -> Gauss linearUpwind grad(U).
The coupling part is apply_shared_fsi.py."""
import sys
c=sys.argv[1]; p=f"{c}/system/fluid/fvSchemes"; s=open(p).read()
assert s.count("div(phi,U) Gauss linear;")==1
open(p,'w').write(s.replace("div(phi,U) Gauss linear;","div(phi,U) Gauss linearUpwind grad(U);")); print("ok",c)
