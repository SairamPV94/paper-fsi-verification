#!/usr/bin/env python3
"""Order diagnostics for the Kratos blobInTreacle runs: the solid alone and the fluid alone on the mesh
family of blob_case.py (same meshes, elements, law and fluid settings as the coupled runs).

solid: the half cylinder alone, static, total Lagrangian, HyperElasticSimoTaylorNeoHookean3DLaw, one
       hexahedron thick with u_z = 0, a dead load on the arc (reference configuration) applied in
       --steps equal pseudo-time steps, consistent nodal loads from 3-point Gauss on each arc chord.
  --load shear     uniform traction (tau, 0), tau = --magnitude (Pa); a drag-like load, QoI u_x(A)
  --load pressure  normal pressure p0 sin^2(theta), p0 = --magnitude (Pa), theta the angle about the
                   centre (1.5, -0.5) from the floor; zero at the two corners; QoI u_y(A)
  --base clamped   base fixed, as the coupled runs: a clamped-free right-angle corner at each end
  --base roller    base u_y = 0 with u_x = 0 only at the base centre; the mirror image in the floor is
                   a whole disc under a smooth load, so there is no corner singularity
fluid: the fluid alone around the rigid half cylinder (interface no-slip, no mesh motion), inflow
       g = 1, BDF2 (BDF1 first step) with a large time step to the steady state; with dynamic_tau = 0
       the steady state does not depend on dt. QoIs: Fr = -sum REACTION over the interface nodes,
       Ff = traction integral (as MainKratos_blob.py), p(A), u at (1.5, 0.2) m (a node at every level).

Usage (Kratos 10.3.0 environment, blob_case.py and MainKratos_blob.py next to this file):
  python blob_diag.py solid <out> --factor 2 --base clamped --load shear
  python blob_diag.py fluid <out> --factor 2
Writes <out>/history.csv (per step) and <out>/result.json (last step, run info).
"""
import argparse
import json
import math
import os
import platform
import socket
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blob_case as bc  # noqa: E402

GAUSS3 = [(0.5 - math.sqrt(0.15), 5 / 18), (0.5, 8 / 18), (0.5 + math.sqrt(0.15), 5 / 18)]
POINT_B = (1.5, 0.2)
LU = {"solver_type": "LinearSolversApplication.sparse_lu"}


def build(out, factor, solid):
    fnodes, fquads = bc.block_mesh(bc.FLUID_VERTS, bc.FLUID_BLOCKS, bc.FLUID_ARCS, factor)
    fpath = os.path.join(out, bc.FLUID_MDPA + ".mdpa")
    info = bc.write_fluid(fpath, os.path.join(out, "force_faces.json"), fnodes, fquads)
    iface = info.pop("fluid_interface_nodes")
    if solid:
        snodes, squads = bc.block_mesh(bc.SOLID_VERTS, bc.SOLID_BLOCKS, bc.SOLID_ARCS, factor)
        info = bc.write_solid(os.path.join(out, bc.SOLID_MDPA + ".mdpa"), snodes, squads, fnodes, iface)
        os.remove(fpath)
        os.remove(os.path.join(out, "force_faces.json"))
    bc.write_materials(out)
    return info


def solid_parameters(a):
    dt = 1.0 / a.steps
    ns = argparse.Namespace(end_time=1.0 - 0.5 * dt, scheme="bdf2", dt=dt, structure_solver="lu")
    p = bc.structure_parameters(ns, 1)
    s = p["solver_settings"]
    s["solver_type"] = "Static"
    for k in ("time_integration_method", "scheme_type"):
        s.pop(k)
    s["max_iteration"] = 30
    if a.base == "roller":
        p["processes"]["constraints_process_list"][0] = bc.vector_process(
            "Structure.Base", "DISPLACEMENT", [False, True, True], [None, 0.0, 0.0])
    p["output_processes"] = {}
    return p


def fluid_parameters(a):
    ns = argparse.Namespace(end_time=a.end_time, fluid_rel_tol=1e-10, fluid_echo=0, dt=a.dt, dynamic_tau=0.0,
                            fluid_solver="lu", amgcl_tol=1e-10, outlet=a.outlet)
    full = bc.fluid_parameters(ns, 1)
    fs = full["solver_settings"]["fluid_solver_settings"]
    fs["linear_solver_settings"] = LU
    fs["maximum_iterations"] = 30
    procs = full["processes"]["boundary_conditions_process_list"]
    keep = [q for q in procs if q["Parameters"].get("variable_name") != "MESH_DISPLACEMENT"]
    full["processes"]["boundary_conditions_process_list"] = keep
    full["solver_settings"] = fs
    full["output_processes"] = {}
    return full


def node_at(mp, xy, z=0.0):
    n = min(mp.Nodes, key=lambda q: math.dist((q.X0, q.Y0, q.Z0), (xy[0], xy[1], z)))
    if math.dist((n.X0, n.Y0, n.Z0), (xy[0], xy[1], z)) > 1e-9:
        raise RuntimeError(f"no node at {xy}, z = {z}")
    return n


def arc_loads(z0_nodes, load, magnitude):
    """Consistent nodal loads (per unit depth, summed over z = 0 and 1) of the traction on the arc."""
    cx, cy = bc.CENTRE
    nodes = sorted(z0_nodes, key=lambda n: math.atan2(n.Y0 - cy, n.X0 - cx))
    f = {n.Id: [0.0, 0.0] for n in nodes}
    for na, nb in zip(nodes[:-1], nodes[1:]):
        tx, ty = nb.X0 - na.X0, nb.Y0 - na.Y0
        length = math.hypot(tx, ty)
        nx, ny = ty / length, -tx / length          # outward (counter-clockwise traversal)
        for s, w in GAUSS3:
            x, y = na.X0 + s * tx, na.Y0 + s * ty
            if load == "shear":
                t = (magnitude, 0.0)
            else:
                th = math.atan2(y - cy, x - cx)
                p = magnitude * math.sin(th) ** 2
                t = (-p * nx, -p * ny)
            for nid, shape in ((na.Id, 1.0 - s), (nb.Id, s)):
                f[nid][0] += w * length * shape * t[0]
                f[nid][1] += w * length * shape * t[1]
    return f


def run_info(t0):
    import KratosMultiphysics as KM
    return {"python": platform.python_version(), "host": socket.gethostname(),
            "omp_num_threads_env": os.environ.get("OMP_NUM_THREADS"),
            "kratos_threads": KM.ParallelUtilities.GetNumThreads(), "wall_s": round(time.time() - t0, 3)}


def run_solid(a, info):
    import KratosMultiphysics as KM
    import KratosMultiphysics.StructuralMechanicsApplication as SMA
    from KratosMultiphysics.StructuralMechanicsApplication.structural_mechanics_analysis import \
        StructuralMechanicsAnalysis

    class SolidDiag(StructuralMechanicsAnalysis):
        def Initialize(self):
            super().Initialize()
            z0 = self.model["Structure.InterfaceZ0"]
            n2 = info["solid_nodes"] // 2
            mp = self.model["Structure"]
            self.loads = []
            for nid, (fx, fy) in arc_loads(list(z0.Nodes), a.load, a.magnitude).items():
                for m in (nid, n2 + nid):
                    self.loads.append((mp.GetNode(m), 0.5 * fx, 0.5 * fy))
            self.total = [sum(l[1] for l in self.loads), sum(l[2] for l in self.loads)]
            self.node_a = mp.GetNode(info["node_a"])
            self.node_a1 = mp.GetNode(info["node_a_z1"])
            self.centre = [node_at(mp, (bc.CENTRE[0], bc.Y_BOT), z) for z in (0.0, bc.DEPTH)] \
                if a.base == "roller" else []
            self.hist = open("history.csv", "w")
            self.hist.write("time,load_factor,newton_iterations,ux_A,uy_A,dux_A_z1,duy_A_z1\n")

        def ApplyBoundaryConditions(self):
            super().ApplyBoundaryConditions()
            pi = self._GetSolver().GetComputingModelPart().ProcessInfo
            self.lf = round(pi[KM.TIME] / pi[KM.DELTA_TIME]) / a.steps
            for node, fx, fy in self.loads:
                node.SetSolutionStepValue(SMA.POINT_LOAD, KM.Vector([self.lf * fx, self.lf * fy, 0.0]))
            for node in self.centre:
                node.SetSolutionStepValue(KM.DISPLACEMENT_X, 0.0)
                node.Fix(KM.DISPLACEMENT_X)

        def FinalizeSolutionStep(self):
            super().FinalizeSolutionStep()
            pi = self._GetSolver().GetComputingModelPart().ProcessInfo
            u = [self.node_a.GetSolutionStepValue(v) for v in (KM.DISPLACEMENT_X, KM.DISPLACEMENT_Y)]
            u1 = [self.node_a1.GetSolutionStepValue(v) for v in (KM.DISPLACEMENT_X, KM.DISPLACEMENT_Y)]
            self.last = {"time": pi[KM.TIME], "load_factor": self.lf, "newton_iterations": pi[KM.NL_ITERATION_NUMBER],
                         "ux_A": u[0], "uy_A": u[1], "dux_A_z1": u1[0] - u[0], "duy_A_z1": u1[1] - u[1]}
            self.hist.write(",".join(f"{v:.12e}" if isinstance(v, float) else str(v)
                                     for v in self.last.values()) + "\n")
            self.hist.flush()

    with open("ProjectParametersStructure.json") as f:
        params = KM.Parameters(f.read())
    sim = SolidDiag(KM.Model(), params)
    sim.Run()
    sim.hist.close()
    return dict(sim.last, applied_load=sim.total)


def run_fluid(a, info):
    import numpy as np
    import KratosMultiphysics as KM
    from KratosMultiphysics.FluidDynamicsApplication.fluid_dynamics_analysis import FluidDynamicsAnalysis
    from MainKratos_blob import EdgeTraction, set_bdf1

    class FluidDiag(FluidDynamicsAnalysis):
        def Initialize(self):
            super().Initialize()
            mp = self._GetSolver().GetComputingModelPart()
            self.inlet = self.model["FluidModelPart.Inlet"]
            self.iface = self.model["FluidModelPart.FluidInterface"]
            with open("force_faces.json") as f:
                self.edge_int = EdgeTraction(mp, json.load(f)["interface"], bc.MU_F)
            self.node_a = node_at(mp, bc.POINT_A[:2])
            self.node_b = node_at(mp, POINT_B)
            self.step = 0
            self.hist = open("history.csv", "w")
            self.hist.write("time,Frx,Fry,Ffx,Ffy,p_A,ux_B,uy_B,p_B\n")

        def ApplyBoundaryConditions(self):
            super().ApplyBoundaryConditions()
            for node in self.inlet.Nodes:
                y = node.Y0
                node.SetSolutionStepValue(KM.VELOCITY_X, (1.0 + 2.0 * y) * (1.0 - y))
                node.SetSolutionStepValue(KM.VELOCITY_Y, 0.0)
                node.Fix(KM.VELOCITY_X)
                node.Fix(KM.VELOCITY_Y)

        def InitializeSolutionStep(self):
            self.step += 1
            super().InitializeSolutionStep()
            if self.step == 1:
                set_bdf1(self._GetSolver().GetComputingModelPart().ProcessInfo)

        def FinalizeSolutionStep(self):
            super().FinalizeSolutionStep()
            fr = np.zeros(2)
            for node in self.iface.Nodes:
                fr -= np.array([node.GetSolutionStepValue(KM.REACTION_X), node.GetSolutionStepValue(KM.REACTION_Y)])
            ff = self.edge_int.force()
            t = self._GetSolver().GetComputingModelPart().ProcessInfo[KM.TIME]
            self.last = {"time": t, "Frx": fr[0], "Fry": fr[1], "Ffx": ff[0], "Ffy": ff[1],
                         "p_A": self.node_a.GetSolutionStepValue(KM.PRESSURE),
                         "ux_B": self.node_b.GetSolutionStepValue(KM.VELOCITY_X),
                         "uy_B": self.node_b.GetSolutionStepValue(KM.VELOCITY_Y),
                         "p_B": self.node_b.GetSolutionStepValue(KM.PRESSURE)}
            self.hist.write(",".join(f"{float(v):.12e}" for v in self.last.values()) + "\n")
            self.hist.flush()

    with open("ProjectParametersFluid.json") as f:
        params = KM.Parameters(f.read())
    sim = FluidDiag(KM.Model(), params)
    sim.Run()
    sim.hist.close()
    return {k: float(v) for k, v in sim.last.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("solid", "fluid"))
    ap.add_argument("out")
    ap.add_argument("--factor", type=float, default=1.0)
    ap.add_argument("--base", choices=("clamped", "roller"), default="clamped")
    ap.add_argument("--load", choices=("shear", "pressure"), default="shear")
    ap.add_argument("--magnitude", type=float, default=10.0, help="tau or p0 (Pa)")
    ap.add_argument("--steps", type=int, default=10, help="solid: pseudo-time load steps")
    ap.add_argument("--dt", type=float, default=10.0, help="fluid: time step (s)")
    ap.add_argument("--end-time", type=float, default=300.0, help="fluid: end time (s)")
    ap.add_argument("--outlet", choices=("traction", "uy0"), default="traction", help="fluid outlet")
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists, refusing to overwrite")
    os.makedirs(a.out)
    info = build(a.out, a.factor, a.mode == "solid")
    params = solid_parameters(a) if a.mode == "solid" else fluid_parameters(a)
    name = "ProjectParametersStructure.json" if a.mode == "solid" else "ProjectParametersFluid.json"
    with open(os.path.join(a.out, name), "w") as f:
        json.dump(params, f, indent=4)
    case = dict(vars(a), **info, generator="blob_diag.py")
    with open(os.path.join(a.out, "case.json"), "w") as f:
        json.dump(case, f, indent=2)
    os.chdir(a.out)
    t0 = time.time()
    res = run_solid(a, info) if a.mode == "solid" else run_fluid(a, info)
    res.update(run_info(t0))
    with open("result.json", "w") as f:
        json.dump(res, f, indent=2)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
