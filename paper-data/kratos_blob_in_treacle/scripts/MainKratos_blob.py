"""Run the Kratos CoSimulation blobInTreacle case written by blob_case.py and record a per-step history.

Run in the case directory: python MainKratos_blob.py [ProjectParameters.json] [--end-time T]

On top of the CoSimulationAnalysis:
  - inlet: u_x = g(t) (1 + 2y)(1 - y), g = (1 - cos(pi t / 2 s)) / 2 for t < 2 s and 1 after, set and
    fixed on the inlet nodes of the fluid every step;
  - scheme "bdf2" (default): BDF1 in the fluid and the mesh velocity in the first step, BDF2 after (as
    the Mok, tube and beam runs); "euler": BDF1 in the fluid and the mesh velocity every step;
  - start-up checks: the copied interface data line up node by node (same in-plane coordinates);
  - history.csv per step:
      coupling_iterations, converged, rms_residual_at_acceptance (RMS of the interface displacement
      residual of the last iteration, m);
      ux_A, uy_A at the top point A = (1.5, 0, 0) (a solid node at z = 0) and dux_A_z1, duy_A_z1, the
      difference of its partner at z = 1 (zero for a plane-strain solution);
      Frx, Fry = -sum of the fluid REACTION over the interface nodes (force on the solid per unit
      depth; at the two nodes on the floor it also holds the share of the floor next to them);
      Fsx, Fsy = sum of POINT_LOAD over the solid's interface nodes at z = 0 and 1 (the load applied);
      Ffx, Ffy = int (p n - mu (grad u + grad u^T) n) ds over the interface edges, from the Q1 fields of
      each edge's fluid quadrilateral, n out of the fluid (cross-check);
  - run_info.json.
"""
import json
import math
import os
import platform
import socket
import sys
import time

import numpy as np
import KratosMultiphysics as KM
import KratosMultiphysics.CoSimulationApplication as KMC
from KratosMultiphysics.CoSimulationApplication.co_simulation_analysis import CoSimulationAnalysis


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


def check_aligned(name_a, data_a, name_b, data_b):
    nodes_a = list(data_a.GetModelPart().Nodes)
    nodes_b = list(data_b.GetModelPart().Nodes)
    if len(nodes_a) != len(nodes_b):
        raise RuntimeError(f"{name_a} has {len(nodes_a)} nodes, {name_b} has {len(nodes_b)}")
    gap = max(math.hypot(a.X0 - b.X0, a.Y0 - b.Y0) for a, b in zip(nodes_a, nodes_b))
    if gap > 1e-12:
        raise RuntimeError(f"{name_a} and {name_b} are not aligned node by node (gap {gap:.3e} m)")
    return len(nodes_a)


class RecordedBlobCoSim(CoSimulationAnalysis):

    def __init__(self, parameters, case):
        self.case = case
        super().__init__(parameters)

    def Initialize(self):
        case = self.case
        coupled = self._GetSolver()
        self.fluid_stage = coupled._GetSolver("fluid")._analysis_stage
        self.structure_stage = coupled._GetSolver("structure")._analysis_stage
        self.step_index = 0
        self._patch_fluid_stage()

        super().Initialize()

        fluid_w, structure_w = coupled._GetSolver("fluid"), coupled._GetSolver("structure")
        self.n_iface = check_aligned("fluid disp", fluid_w.GetInterfaceData("disp"),
                                     "structure disp", structure_w.GetInterfaceData("disp"))
        for z in ("load_z0", "load_z1"):
            check_aligned("fluid load", fluid_w.GetInterfaceData("load"), f"structure {z}",
                          structure_w.GetInterfaceData(z))

        structure = structure_w.model.GetModelPart("Structure")
        a = case["point_a"]
        self.node_a = structure.GetNode(case["node_a"])
        self.node_a1 = structure.GetNode(case["node_a_z1"])
        if math.dist((self.node_a.X0, self.node_a.Y0, self.node_a.Z0), a) > 1e-10:
            raise RuntimeError(f"node {case['node_a']} is not at A = {a}")
        if math.dist((self.node_a1.X0, self.node_a1.Y0, self.node_a1.Z0), (a[0], a[1], a[2] + case["depth"])) > 1e-10:
            raise RuntimeError(f"node {case['node_a_z1']} is not A's partner at z = {case['depth']}")
        self.s_iface = [structure_w.model.GetModelPart(f"Structure.InterfaceZ{z}") for z in (0, 1)]

        fluid = fluid_w.model.GetModelPart("FluidModelPart")
        self.fluid_mp = fluid
        self.inlet = fluid.GetSubModelPart("Inlet")
        self.f_iface = fluid.GetSubModelPart("FluidInterface")
        with open("force_faces.json") as f:
            self.edge_int = EdgeTraction(fluid, json.load(f)["interface"], case["mu"])

        # Record the coupling: the last residual seen by the convergence criterion, and convergence
        self.rec = {}
        crit = coupled.convergence_criteria_list[0]
        is_converged = crit.IsConverged
        def recorded_is_converged():
            r = crit.interface_data.GetData() - crit.input_data
            self.rec["rms"] = float(np.linalg.norm(r) / math.sqrt(r.size))
            return is_converged()
        crit.IsConverged = recorded_is_converged
        solve = coupled.SolveSolutionStep
        def recorded_solve():
            ok = solve()
            self.rec["converged"] = bool(ok)
            self.rec["iterations"] = coupled.process_info[KMC.COUPLING_ITERATION_NUMBER]
            return ok
        coupled.SolveSolutionStep = recorded_solve

        self.history = open("history.csv", "w")
        cols = ["time", "coupling_iterations", "converged", "rms_residual_at_acceptance", "wall_step_s", "g",
                "ux_A", "uy_A", "dux_A_z1", "duy_A_z1", "Frx", "Fry", "Fsx", "Fsy", "Ffx", "Ffy"]
        self.history.write(",".join(cols) + "\n")
        self.t_wall0 = time.time()
        self.t_step0 = self.t_wall0
        sys.stdout.flush()

    def _patch_fluid_stage(self):
        stage, case, outer = self.fluid_stage, self.case, self

        apply_bc = stage.ApplyBoundaryConditions
        def apply_boundary_conditions():
            apply_bc()
            mp = stage._GetSolver().GetComputingModelPart()
            outer.g_now = ramp(mp.ProcessInfo[KM.TIME], case["ramp_s"])
            for node in outer.inlet.Nodes:
                y = node.Y0
                node.SetSolutionStepValue(KM.VELOCITY_X, outer.g_now * (1.0 + 2.0 * y) * (1.0 - y))
                node.SetSolutionStepValue(KM.VELOCITY_Y, 0.0)
                node.Fix(KM.VELOCITY_X)
                node.Fix(KM.VELOCITY_Y)
        stage.ApplyBoundaryConditions = apply_boundary_conditions

        initialize_step = stage.InitializeSolutionStep
        def initialize_solution_step():
            mesh = stage._GetSolver().GetMeshMotionSolver()
            bdf1 = case["scheme"] == "euler" or outer.step_index == 1
            mesh.time_int_helper = KM.TimeDiscretization.BDF1() if bdf1 else KM.TimeDiscretization.BDF2()
            initialize_step()
            if bdf1:
                set_bdf1(stage._GetSolver().GetComputingModelPart().ProcessInfo)
        stage.InitializeSolutionStep = initialize_solution_step

    def InitializeSolutionStep(self):
        self.rec = {}
        self.t_step0 = time.time()
        self.step_index += 1
        super().InitializeSolutionStep()

    def FinalizeSolutionStep(self):
        super().FinalizeSolutionStep()
        r = self.rec
        fr = np.zeros(2)
        for node in self.f_iface.Nodes:
            fr -= np.array([node.GetSolutionStepValue(KM.REACTION_X), node.GetSolutionStepValue(KM.REACTION_Y)])
        fs = np.zeros(2)
        for mp in self.s_iface:
            for node in mp.Nodes:
                load = node.GetSolutionStepValue(KM.StructuralMechanicsApplication.POINT_LOAD)
                fs += np.array([load[0], load[1]])
        ff = self.edge_int.force()
        u = [self.node_a.GetSolutionStepValue(v) for v in (KM.DISPLACEMENT_X, KM.DISPLACEMENT_Y)]
        u1 = [self.node_a1.GetSolutionStepValue(v) for v in (KM.DISPLACEMENT_X, KM.DISPLACEMENT_Y)]
        vals = [f"{self.time:.10g}", str(r.get("iterations", 0)), str(int(r.get("converged", False))),
                f"{r.get('rms', float('nan')):.6e}", f"{time.time() - self.t_step0:.4f}", f"{self.g_now:.10g}"]
        vals += [f"{v:.12e}" for v in u + [u1[0] - u[0], u1[1] - u[1]] + list(fr) + list(fs) + list(ff)]
        self.history.write(",".join(vals) + "\n")
        self.history.flush()
        sys.stdout.flush()

    def Finalize(self):
        super().Finalize()
        self.history.close()
        self.wall_total = time.time() - self.t_wall0


def kratos_version():
    for getter in (lambda: KM.Kernel.Version(), lambda: KM.KratosGlobals.Kernel.Version()):
        try:
            return getter()
        except Exception:
            pass
    return "unknown"


if __name__ == "__main__":
    import KratosMultiphysics.StructuralMechanicsApplication  # noqa: F401 (POINT_LOAD)
    params_path, parameters = load_parameters(sys.argv[1:])
    with open(os.path.join(os.path.dirname(os.path.abspath(params_path)), "case.json")) as f:
        case = json.load(f)
    simulation = RecordedBlobCoSim(parameters, case)
    t0 = time.time()
    simulation.Run()
    info = {
        "kratos_version": kratos_version(), "python": platform.python_version(),
        "host": socket.gethostname(),
        "cpu": next((l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo")
                     if l.startswith("model name")), "unknown"),
        "omp_num_threads_env": os.environ.get("OMP_NUM_THREADS"),
        "kratos_threads": KM.ParallelUtilities.GetNumThreads(),
        "parameters_file": params_path, "scheme": case["scheme"], "accelerator": case["accelerator"],
        "end_time": parameters["problem_data"]["end_time"].GetDouble(),
        "wall_total_s": round(time.time() - t0, 3),
        "wall_solution_loop_s": round(getattr(simulation, "wall_total", float("nan")), 3),
    }
    with open("run_info.json", "w") as f:
        json.dump(info, f, indent=2)
    print(json.dumps(info, indent=2))
