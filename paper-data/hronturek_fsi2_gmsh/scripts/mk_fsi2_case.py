#!/usr/bin/env python3
"""Partitioned Turek-Hron FSI2 case on the Gmsh fluid mesh family used for FSI3.

This is fsi3gmsh/mk_corrected_case.py (the FSI3 generator of the verification
paper) with three changes, all marked FSI2 below:
  material   rho_s 1e4, E 1.4e6 (nu 0.4, so mu_s 0.5e6), as Turek & Hron FSI2
             and the solids4foam TurekHron2006 "Allrun fsi2" / verification fsi2;
  inflow     transitionalParabolicVelocity maxValue 1.5 (mean 1 m/s, Re 100),
             transitionPeriod 2 (0.5(1-cos(pi t/2)) ramp), coupling from t = 2 s;
  time step  --dt1 (default 4e-4) / sqrt(2)^(L-1): twice the FSI3 step for half
             the inflow, so the same convective Courant path as FSI3;
  end time   --end (default 12);
  solid SNES snes_atol 1e-11 added (round-off floor; see below).
Everything else is the FSI3 generator as it was, documented below.
The FSI3 inputs (ht_coupled.py, tutorials, gen/) are read from ../fsi3gmsh.

FSI3 generator description:

Step 1 runs the verification paper's corrected-set-up generator unchanged
(paper-fsi-verification paper-data/hronturek_production_scripts/ht_coupled.py,
636d567c6) on the TurekHron2006 tutorial at 30d6e22f3: central convection,
movingWallPressure on the flag, strict IQN-ILS (1e-5, both residual measures,
no reuse, nOuterCorr 30, steps at the IQN-ILS noise floor accepted), fluid
absolute tolerances 1e-9, PIMPLE 3/3/1, solid PETSc SNES rtol 1e-9 / stol
1e-12, impulsive FSI3 inflow, coupling from t = 2 s, constant time step.

Step 2 replaces only what the Gmsh meshes require (see README.md):
  fluid mesh   Gmsh level L polyMesh (paper-monolithic-fsi e99e2c3,
               simulationData/fsi3-gmsh-meshes; points md5 checked);
  solid mesh   the two-block plate blockMeshDict of the quasi-monolithic
               branch tutorial (blockMeshDict.monolithic) with
               62+368 x 24 cells at L1, scaled by sqrt(2)^(L-1);
  mesh motion  solids4foamSolidModel / meshMotionTotalDisplacement,
               diffusionElastic (mu 1, K 3), inverseDistance 2(plate cylinder),
               D by PETSc SNES (ksp_rtol 1e-2), as in the solver paper;
  time step    2e-4 / sqrt(2)^(L-1) throughout (constant Courant path of the
               solver paper), instead of 5e-4.

Needs the solids4foam build of branch verification/fsi3-gmsh-partitioned
(9e6d1bfb2) and OpenFOAM v2512 in the environment.

    python3 mk_corrected_case.py --level 1 --cores 8 --out cases/g1
"""
from __future__ import annotations

import argparse
import hashlib
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "fsi3gmsh"  # FSI3 inputs
MD5 = {1: "13890c5f7c5b4ca65093bcfd17dedc6d", 2: "a2eac580e785500f8f0e9410155b6a7b",
       3: "8a74309d848141974fec7801fb11a123"}


def sub1(text: str, old: str, new: str, what: str, regex: bool = False) -> str:
    if regex:
        out, n = re.subn(old, new, text, count=1, flags=re.M)
    else:
        n = text.count(old)
        out = text.replace(old, new, 1)
    if n < 1:
        raise SystemExit(f"{what}: pattern not found")
    return out


def edit(path: Path, fn) -> None:
    path.write_text(fn(path.read_text()))


def header(cls: str, obj: str) -> str:
    return ("FoamFile\n{\n    version     2.0;\n    format      ascii;\n"
            f"    class       {cls};\n    object      {obj};\n}}\n\n")


def block(text: str, name: str) -> str:
    i = text.index(name)
    depth, j = 0, text.index("{", i)
    for k in range(j, len(text)):
        if text[k] == "{":
            depth += 1
        elif text[k] == "}":
            depth -= 1
            if depth == 0:
                return "    " + text[i:k + 1]
    raise SystemExit(f"block {name} not closed")


def insert_after_open(text: str, key: str, add: str) -> str:
    m = re.search(rf"(?m)^{re.escape(key)}\s*\n?\s*\{{\s*\n", text)
    if not m:
        raise SystemExit(f"{key} not found")
    return text[:m.end()] + add + text[m.end():]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--level", type=int, choices=(1, 2, 3), required=True)
    ap.add_argument("--cores", type=int, default=1)
    ap.add_argument("--end", type=float, default=12.0)
    ap.add_argument("--dt1", type=float, default=4e-4, help="level-1 time step (FSI2)")
    ap.add_argument("--write-every", type=float, default=0.25)
    ap.add_argument("--tutorial", type=Path, default=HERE / "tutorial_30d6e22f3")
    ap.add_argument("--meshes", type=Path, default=HERE / "gen",
                    help="folder with tL/constant/polyMesh (Gmsh family)")
    ap.add_argument("--branch-tutorial", type=Path, default=HERE / "tutorial_branch",
                    help="TurekHron2006 tutorial of branch verification/fsi3-gmsh-partitioned "
                         "(for the *.monolithic mesh-motion files and the two-block plate)")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()

    s = math.sqrt(2) ** (a.level - 1)
    dt = a.dt1 / s
    case = a.out.resolve()

    # Step 1: corrected set-up (ring+box level 1 mesh, replaced below)
    cmd = [sys.executable, str(HERE / "ht_coupled.py"), "--tutorial", str(a.tutorial),
           "--level", "1", "--solid-level", "2", "--delta-t", f"{dt:.10g}", "--end", f"{a.end:g}",
           "--write-every", f"{a.write_every:g}", "--cores", "1", "--out", str(case)]
    subprocess.run(cmd, check=True)
    for p in case.glob("log.*"):
        p.unlink()
    (case / "coupled_setup.txt").rename(case / "ht_coupled_setup.txt")

    # Step 2a: fluid mesh = Gmsh level L
    src = a.meshes / f"t{a.level}/constant/polyMesh"
    md5 = hashlib.md5((src / "points").read_bytes()).hexdigest()
    if md5 != MD5[a.level]:
        raise SystemExit(f"Gmsh level {a.level} points md5 {md5} != {MD5[a.level]}")
    shutil.rmtree(case / "constant/fluid/polyMesh")
    shutil.copytree(src, case / "constant/fluid/polyMesh")
    (case / "system/fluid/blockMeshDict").unlink()

    # Step 2b: solid mesh = two-block plate, about the fluid spacing along the flag
    bt = a.branch_tutorial
    shutil.copyfile(bt / "system/solid/blockMeshDict.monolithic", case / "system/solid/blockMeshDict")
    n1, n2, ny = (round(v * s) for v in (62, 368, 24))
    edit(case / "system/solid/blockMeshDict",
         lambda t: sub1(sub1(t, r"hex \(0 1 4 5 6 7 10 11\) \(\d+ \d+ 1\)",
                             f"hex (0 1 4 5 6 7 10 11) ({n1} {ny} 1)", "block 1", regex=True),
                        r"hex \(1 2 3 4 7 8 9 10\) \(\d+ \d+ 1\)",
                        f"hex (1 2 3 4 7 8 9 10) ({n2} {ny} 1)", "block 2", regex=True))

    # Step 2c: mesh motion = solid-model total displacement (replaces displacementLaplacian)
    cf = case / "constant/fluid"
    (cf / "dynamicMeshDict").write_text(header("dictionary", "dynamicMeshDict") + (
        "dynamicFvMesh   dynamicMotionSolverFvMesh;\n"
        "motionSolverLibs (solids4FoamModels fvMotionSolvers);\n"
        "motionSolver    solids4foamSolidModel;\n"
        "regionName      fluid;\n"
        "diffusivity     inverseDistance 2(plate cylinder);\n"
        "writeStiffScaleFactor no;\n"))
    (cf / "solidProperties").write_text(header("dictionary", "solidProperties") + (
        "solidModel      meshMotionTotalDisplacement;\nmeshMotionTotalDisplacementCoeffs\n{\n"
        "    restart yes;\n    solutionAlgorithm PETScSNES;\n}\n"))
    (cf / "mechanicalProperties").write_text(header("dictionary", "mechanicalProperties") + (
        "planeStress     no;\nmechanical\n(\n    rubber\n    {\n        type        diffusionElastic;\n"
        "        rho         rho [1 -3 0 0 0 0 0] 1;\n        mu          mu [1 -1 -2 0 0 0 0] 1;\n"
        "        K           K [1 -1 -2 0 0 0 0] 3;\n    }\n);\n"))
    (case / "0/fluid/pointDisplacement").unlink()
    for f in ("D", "pointD", "pointDisplacement"):
        shutil.copyfile(bt / f"0/fluid/{f}.monolithic", case / f"0/fluid/{f}")
    fs = case / "system/fluid/fvSolution"
    dblk = block((bt / "system/fluid/fvSolution.monolithic").read_text(), "D // fluid mesh motion")
    dblk = sub1(dblk, "ksp_type lgmres;", 'ksp_type lgmres;\n            ksp_rtol "1e-2";', "ksp_rtol")
    edit(fs, lambda t: insert_after_open(t, "solvers", dblk + "\n"))
    sc = case / "system/fluid/fvSchemes"

    def schemes(t: str) -> str:
        t = insert_after_open(t, "ddtSchemes", "    d2dt2(D) steadyState;\n")
        t = insert_after_open(t, "gradSchemes", "    grad(D) leastSquaresS4f;\n")
        t = re.sub(r"(laplacianSchemes\s*\{\s*)default none;", r"\1default Gauss linear corrected;", t)
        t = insert_after_open(t, "laplacianSchemes", "    laplacian(interpolate(impK),D) Gauss linear corrected;\n")
        return t + "\nd2dt2Schemes\n{\n    default steadyState;\n}\n"
    edit(sc, schemes)

    # FSI2: material and inflow (before decomposition, which copies 0/)
    def u_fsi2(t: str) -> str:
        t = sub1(t, r"^(\s*maxValue\s+)3;", r"\g<1>1.5;", "maxValue", regex=True)
        return sub1(t, r"^(\s*transitionPeriod\s+)0;", r"\g<1>2;", "transitionPeriod", regex=True)
    edit(case / "0/fluid/U", u_fsi2)

    def m_fsi2(t: str) -> str:
        t = sub1(t, r"^(\s*rho\s+rho \[[^]]*\] )1000;", r"\g<1>10000;", "rho_s", regex=True)
        t = sub1(t, r"^(\s*E\s+E \[[^]]*\] )5.6e6;", r"\g<1>1.4e6;", "E", regex=True)
        if not re.search(r"nu\s+nu \[[^]]*\] 0.4;", t):
            raise SystemExit("solid nu is not 0.4")
        return t
    edit(case / "constant/solid/mechanicalProperties", m_fsi2)
    # FSI2: absolute floor for the solid SNES (first attempt, 26 Nov: L2 aborted at the
    # first coupled step, DIVERGED_FUNCTION_COUNT, with the residual stalled at the
    # round-off floor 3.3e-13 above rtol*initial = 1.5e-13, and the stol test unusable
    # while the solid displacement is ~0). 1e-11 is 20-30x the observed floor
    # (3-6e-13) and acts only on solves already at the noise level.
    edit(case / "system/solid/fvSolution",
         lambda t: sub1(t, 'snes_stol "1e-12";', 'snes_stol "1e-12";\n            snes_atol "1e-11";', "snes_atol"))
    fl = (case / "constant/fluid/transportProperties").read_text()
    if not re.search(r"nu\s+nu \[[^]]*\] 1e-3;", fl) or not re.search(r"rho\s+rho \[[^]]*\] 1000;", fl):
        raise SystemExit("fluid is not nu 1e-3, rho 1000")
    if not re.search(r"(?m)^\s*couplingStartTime\s+2;", (case / "constant/fsiProperties").read_text()):
        raise SystemExit("couplingStartTime is not 2")

    # Meshing, checks, decomposition
    def run(args: list[str], log: str) -> None:
        with (case / log).open("w") as fh:
            if subprocess.run(args, cwd=case, stdout=fh, stderr=subprocess.STDOUT).returncode:
                raise SystemExit(f"{' '.join(args)} failed, see {case / log}")
    run(["blockMesh", "-region", "solid"], "log.blockMesh.solid")
    run(["checkMesh", "-region", "fluid", "-noFunctionObjects"], "log.checkMesh.fluid")
    run(["checkMesh", "-region", "solid", "-noFunctionObjects"], "log.checkMesh.solid")
    for dp in (case / "system/decomposeParDict", case / "system/fluid/decomposeParDict",
               case / "system/solid/decomposeParDict"):
        if dp.is_file():
            t = re.sub(r"(?m)^numberOfSubdomains\s+\d+;", f"numberOfSubdomains {a.cores};", dp.read_text())
            dp.write_text(re.sub(r"(?m)^method\s+\w+;", "method          scotch;", t))
    if a.cores > 1:
        run(["decomposePar", "-region", "fluid"], "log.decomposePar.fluid")
        run(["decomposePar", "-region", "solid"], "log.decomposePar.solid")
    (case / "gmsh_setup.txt").write_text(
        f"FSI2: rho_s 10000, E 1.4e6, nu_s 0.4, inflow maxValue 1.5 ramped over 2 s, solid snes_atol 1e-11\nlevel {a.level}\ndeltaT {dt:.10g}\nendTime {a.end:g}\nsolid {n1}+{n2} x {ny}\nfluid points md5 {md5}\ncores {a.cores}\n")
    print(case, f"ready: L{a.level} dt {dt:.6g} solid {n1}+{n2}x{ny}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
