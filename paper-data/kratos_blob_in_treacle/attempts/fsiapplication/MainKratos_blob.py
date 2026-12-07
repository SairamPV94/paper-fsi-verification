"""Run the Kratos blobInTreacle case written by blob_case.py and record a per-step history.

Built on MainKratos_beam.py. For the blob:
  - inlet: u_x = g(t) (1 + 2y)(1 - y), g = (1 - cos(pi t / 2 s)) / 2 for t < 2 s and 1 after, set and
    fixed on the inlet nodes every step;
  - scheme "bdf2" (default): BDF1 in the fluid and the mesh velocity in the first step, BDF2 after;
    "euler": BDF1 coefficients in the fluid every step, BDF1 mesh velocity, backward Euler in the solid;
  - force on the half cylinder per unit depth (the slab is 1 m deep), two ways:
      Fr = -sum of the fluid REACTION over the interface nodes (the load the FSI coupling gives the
           solid; at the two nodes on the floor it also holds the share of the floor next to them);
      Ff = int (p n - mu (grad u + grad u^T) n) ds over the interface edges of the z = 0 layer, from the
           Q1 fields of each edge's fluid quadrilateral, n out of the fluid (cross-check);
  - u_x, u_y at the top point A = (1.5, 0, 0), a solid node, and the difference to its partner at
    z = 1 (zero for a plane-strain solution);
  - history.csv and run_info.json as for the beam.

Usage: python MainKratos_blob.py [ProjectParameters.json] [--end-time T]
"""
import importlib
import json
import math
import os
import platform
import socket
import sys
import time

import numpy as np
import KratosMultiphysics as KM


def load_parameters(argv):
    path, end_time, args = "ProjectParameters.json", None, list(argv)
    if "--end-time" in args:
        i = args.index("--end-time")
        end_time = float(args[i + 1])
        del args[i:i + 2]
    if args:
        path = args[0]
    with open(path) as f:
        parameters = KM.Parameters(f.read())
    if end_time is not None:
        parameters["problem_data"]["end_time"].SetDouble(end_time)
    return path, parameters


def stage_class(parameters):
    module_name = parameters["analysis_stage"].GetString()
    class_name = "".join(x.title() for x in module_name.split(".")[-1].split("_"))
    return getattr(importlib.import_module(module_name), class_name)


def set_bdf1(process_info):
    dt = process_info[KM.DELTA_TIME]
    process_info[KM.BDF_COEFFICIENTS] = KM.Vector([1.0 / dt, -1.0 / dt, 0.0])


def ramp(t, t_ramp):
    return 0.5 * (1.0 - math.cos(math.pi * t / t_ramp)) if t < t_ramp else 1.0


XI = np.array([[-1.0, -1.0], [1.0, -1.0], [1.0, 1.0], [-1.0, 1.0]])


class EdgeTraction:
    """int (p n - mu (grad u + grad u^T) n) ds over interface edges, 2 Gauss points per edge, from the
    Q1 velocity and pressure of the edge's quadrilateral (current configuration)."""

    def __init__(self, fluid_mp, edges, mu):
        self.mu = mu
        quads = np.array([e["quad"] for e in edges], dtype=int)
        ks = np.array([e["k"] for e in edges], dtype=int)
        ids = sorted(set(quads.ravel()))
        pos = {n: i for i, n in enumerate(ids)}
        self.nodes = [fluid_mp.GetNode(n) for n in ids]
        self.q = np.vectorize(pos.get)(quads)                        # (M, 4)
        g = 1.0 / math.sqrt(3.0)
        a, b = XI[ks], XI[(ks + 1) % 4]                              # (M, 2) corner local coordinates
        self.gp = np.stack([0.5 * (1 - s) * a + 0.5 * (1 + s) * b for s in (-g, g)], axis=1)  # (M, 2, 2)
        self.k = ks

    def force(self):
        X = np.array([[n.X, n.Y] for n in self.nodes])
        U = np.array([[n.GetSolutionStepValue(KM.VELOCITY_X), n.GetSolutionStepValue(KM.VELOCITY_Y)]
                      for n in self.nodes])
        P = np.array([n.GetSolutionStepValue(KM.PRESSURE) for n in self.nodes])
        xq, uq, pq = X[self.q], U[self.q], P[self.q]                 # (M, 4, 2), (M, 4, 2), (M, 4)
        m = np.arange(len(self.k))
        t = xq[m, (self.k + 1) % 4] - xq[m, self.k]                  # edge vector, fluid on its left
        length = np.linalg.norm(t, axis=1)
        n = np.stack([t[:, 1], -t[:, 0]], axis=1) / length[:, None]  # out of the fluid
        total = np.zeros(2)
        for gp in range(2):
            xi, eta = self.gp[:, gp, 0], self.gp[:, gp, 1]
            N = 0.25 * (1 + xi[:, None] * XI[None, :, 0]) * (1 + eta[:, None] * XI[None, :, 1])      # (M, 4)
            dxi = 0.25 * XI[None, :, 0] * (1 + eta[:, None] * XI[None, :, 1])
            deta = 0.25 * XI[None, :, 1] * (1 + xi[:, None] * XI[None, :, 0])
            dN = np.stack([dxi, deta], axis=2)                       # (M, 4, 2) d/dxi, d/deta
            J = np.einsum("mia,mib->mab", xq, dN)                    # J_ab = dx_a / dxi_b
            Jinv = np.linalg.inv(J)
            dNdx = np.einsum("mib,mba->mia", dN, Jinv)               # dN_i/dx_a
            G = np.einsum("mia,mib->mab", uq, dNdx)                  # du_a/dx_b
            S = self.mu * (G + np.transpose(G, (0, 2, 1)))
            p = (N * pq).sum(axis=1)
            w = 0.5 * length                                         # weight 1 x |dx/ds|
            total += ((p[:, None] * n - np.einsum("mab,mb->ma", S, n)) * w[:, None]).sum(axis=0)
        return total


def create_stage(cls, model, parameters, case):

    class RecordedBlobAnalysis(cls):

        def Initialize(self):
            super().Initialize()
            solver = self._GetSolver()
            if case["scheme"] == "euler":
                scheme_name = type(solver.fluid_solver._GetScheme()).__name__
                if scheme_name != "BDF2TurbulentScheme":
                    raise RuntimeError(f"expected BDF2TurbulentScheme in the fluid, found {scheme_name}")
                if not hasattr(solver.mesh_solver, "time_int_helper"):
                    raise RuntimeError("mesh solver has no time_int_helper to replace")
                solver.mesh_solver.time_int_helper = KM.TimeDiscretization.BDF1()

            structure = self.model.GetModelPart("Structure")
            a = case["point_a"]
            self.node_a = structure.GetNode(case["node_a"])
            if math.dist((self.node_a.X0, self.node_a.Y0, self.node_a.Z0), a) > 1e-10:
                raise RuntimeError(f"node {case['node_a']} is not at A = {a}")
            self.node_a1 = min(structure.Nodes, key=lambda n: (n.X0 - a[0])**2 + (n.Y0 - a[1])**2
                               + (n.Z0 - a[2] - case["depth"])**2)

            fluid = self.model.GetModelPart("FluidModelPart")
            self.inlet = self.model.GetModelPart("FluidModelPart.Inlet")
            self.interface = self.model.GetModelPart("FluidModelPart.FluidInterface")
            with open("force_faces.json") as f:
                ff = json.load(f)
            self.edge_int = EdgeTraction(fluid, ff["interface"], case["mu"])

            self.step_rec = {}
            check = solver._CheckFSIConvergence
            def recorded_check(nl_it, residual_norm):
                ok = check(nl_it, residual_norm)
                self.step_rec["checked_it"] = nl_it
                return ok
            solver._CheckFSIConvergence = recorded_check
            interface = solver._GetFSICouplingInterfaceStructure()
            compute = interface.ComputeResidualVector
            def recorded_compute(*a, **k):
                norm = compute(*a, **k)
                self.step_rec["solves"] = self.step_rec.get("solves", 0) + 1
                self.step_rec["last_norm"] = norm
                return norm
            interface.ComputeResidualVector = recorded_compute
            solve = solver.SolveSolutionStep
            def recorded_solve():
                ok = solve()
                self.step_rec["converged"] = bool(ok)
                return ok
            solver.SolveSolutionStep = recorded_solve
            self.n_dofs = solver._GetPartitionedFSIUtilities().GetInterfaceResidualSize(
                solver._GetStructureInterfaceSubmodelPart())

            self.history = open("history.csv", "w")
            cols = ["time", "coupling_solves", "converged", "rms_residual_at_acceptance", "wall_step_s", "g",
                    "ux_A", "uy_A", "dux_A_z1", "duy_A_z1", "Frx", "Fry", "Frz", "Ffx", "Ffy"]
            self.history.write(",".join(cols) + "\n")
            self.t_wall0 = time.time()
            self.t_step0 = self.t_wall0
            sys.stdout.flush()

        def ApplyBoundaryConditions(self):
            super().ApplyBoundaryConditions()
            self.g_now = ramp(self.time, case["ramp_s"])
            for node in self.inlet.Nodes:
                y = node.Y0
                node.SetSolutionStepValue(KM.VELOCITY_X, self.g_now * (1.0 + 2.0 * y) * (1.0 - y))
                node.SetSolutionStepValue(KM.VELOCITY_Y, 0.0)
                node.SetSolutionStepValue(KM.VELOCITY_Z, 0.0)
                node.Fix(KM.VELOCITY_X)
                node.Fix(KM.VELOCITY_Y)
                node.Fix(KM.VELOCITY_Z)

        def InitializeSolutionStep(self):
            self.step_rec = {}
            self.t_step0 = time.time()
            self.step_index = getattr(self, "step_index", 0) + 1
            mesh = self._GetSolver().mesh_solver
            first_bdf1 = case["scheme"] == "bdf2" and self.step_index == 1
            if case["scheme"] == "bdf2":
                mesh.time_int_helper = KM.TimeDiscretization.BDF1() if first_bdf1 else KM.TimeDiscretization.BDF2()
            super().InitializeSolutionStep()
            if case["scheme"] == "euler" or first_bdf1:
                set_bdf1(self.model.GetModelPart("FluidModelPart").ProcessInfo)

        def FinalizeSolutionStep(self):
            super().FinalizeSolutionStep()
            r = self.step_rec
            rms = r.get("last_norm", float("nan")) / math.sqrt(self.n_dofs)
            fr = np.zeros(3)
            for node in self.interface.Nodes:
                fr -= np.array([node.GetSolutionStepValue(KM.REACTION_X), node.GetSolutionStepValue(KM.REACTION_Y),
                                node.GetSolutionStepValue(KM.REACTION_Z)])
            ff = self.edge_int.force()
            u = [self.node_a.GetSolutionStepValue(v) for v in (KM.DISPLACEMENT_X, KM.DISPLACEMENT_Y)]
            u1 = [self.node_a1.GetSolutionStepValue(v) for v in (KM.DISPLACEMENT_X, KM.DISPLACEMENT_Y)]
            vals = [f"{self.time:.10g}", str(r.get("solves", 0)), str(int(r.get("converged", False))),
                    f"{rms:.6e}", f"{time.time() - self.t_step0:.4f}", f"{self.g_now:.10g}"]
            vals += [f"{v:.12e}" for v in u + [u1[0] - u[0], u1[1] - u[1]] + list(fr) + list(ff)]
            self.history.write(",".join(vals) + "\n")
            self.history.flush()
            sys.stdout.flush()

        def Finalize(self):
            super().Finalize()
            self.history.close()
            self.wall_total = time.time() - self.t_wall0

    return RecordedBlobAnalysis(model, parameters)


def kratos_version():
    for getter in (lambda: KM.Kernel.Version(), lambda: KM.KratosGlobals.Kernel.Version()):
        try:
            return getter()
        except Exception:
            pass
    return "unknown"


if __name__ == "__main__":
    params_path, parameters = load_parameters(sys.argv[1:])
    with open(os.path.join(os.path.dirname(os.path.abspath(params_path)), "case.json")) as f:
        case = json.load(f)
    model = KM.Model()
    simulation = create_stage(stage_class(parameters), model, parameters, case)
    t0 = time.time()
    simulation.Run()
    info = {
        "kratos_version": kratos_version(), "python": platform.python_version(),
        "host": socket.gethostname(),
        "cpu": next((l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo")
                     if l.startswith("model name")), "unknown"),
        "omp_num_threads_env": os.environ.get("OMP_NUM_THREADS"),
        "kratos_threads": KM.ParallelUtilities.GetNumThreads(),
        "parameters_file": params_path, "scheme": case["scheme"],
        "end_time": parameters["problem_data"]["end_time"].GetDouble(),
        "wall_total_s": round(time.time() - t0, 3),
        "wall_solution_loop_s": round(getattr(simulation, "wall_total", float("nan")), 3),
    }
    with open("run_info.json", "w") as f:
        json.dump(info, f, indent=2)
    print(json.dumps(info, indent=2))
