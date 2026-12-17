import re,sys
c=sys.argv[1]; p=f"{c}/constant/fsiProperties"; s=open(p).read()
s,n1=re.subn(r"(?m)^(\s*outerCorrTolerance\s+)1e-05;", r"\g<1>1e-06;", s)
s,n2=re.subn(r"(?m)^(\s*nOuterCorr\s+)30;", r"\g<1>50;", s)
s,n3=re.subn(r"(?m)^\s*//\s*couplingReuse\s+0;\s*$", "    couplingReuse        5;", s)
assert n1==1 and n2==1 and n3==1, (n1,n2,n3)
open(p,'w').write(s)
open(f"{c}/shared_setup.txt","w").write("shared FSI3 set-up (17 Nov 2026): linearUpwind grad(U); outerCorrTolerance 1e-6; nOuterCorr 50; couplingReuse 5\n")
print("ok",c)
