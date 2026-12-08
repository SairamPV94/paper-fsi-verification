#!/usr/bin/env python3
"""Write a Kratos CoSimulation input set for the blobInTreacle benchmark at any mesh level.

Definition as the solids4foam tutorial tutorials/fluidSolidInteraction/blobInTreacle (1b5ab0963) and the
paper (sec:blob): channel [0, 6.5] x [-0.5, 1] m, elastic half cylinder of radius 0.5 m centred at
(1.5, -0.5) m and fixed at its base; inlet u_x = g(t) (1 + 2y)(1 - y), g = (1 - cos(pi t / 2 s)) / 2 for
t <= 2 s and 1 after; outlet traction free (p = 0); walls and interface no-slip; fluid rho 1, nu 1;
solid rho 1, compressible neo-Hookean (paper Eq. neo-Hookean, Simo-Taylor volumetric term),
lambda 500 Pa, mu 50 Pa, total Lagrangian; top point A = (1.5, 0).

Coupling: KratosCoSimulationApplication, Gauss-Seidel strong (Dirichlet-Neumann), fluid first.
  - Fluid: 2-D ALE, QSVMS on quadrilaterals (Q1/Q1), structural-similarity mesh motion.
  - Solid: 3-D, one hexahedron thick (z in [0, 1] m) with u_z = 0 at every node, total Lagrangian,
    HyperElasticSimoTaylorNeoHookean3DLaw. With u_z = 0 the 3-D law has F_33 = 1 and is the paper's
    plane-strain law exactly (Kratos's plane-strain Simo-Taylor law uses a 2-D isochoric split, which
    is not); the hexahedron with a z-independent field is the plane-strain Q1 quadrilateral.
  - Loads: the 2-D fluid reaction (force per unit depth) with the sign swapped, half on the z = 0 and
    half on the z = 1 interface nodes of the solid (PointLoadCondition3D1N), the consistent nodal
    load of a z-uniform traction on the 1 m deep face.
  - Displacements: the in-plane solid displacement of the z = 0 interface nodes to the fluid mesh.
  The transfers copy values node by node: the solid's interface nodes are numbered in the order of
  the fluid's interface nodes (same in-plane coordinates), at z = 0 and at z = 1; MainKratos_blob.py
  checks the coordinates at start-up.
  - Convergence: RMS of the interface displacement residual (m) below --nl-tol; accelerator
    mvqn (default), iqnils or aitken of the CoSimulationApplication.

Mesh: the block topology, curved edges and gradings of the tutorial's blockMeshDicts, every block
count multiplied by --factor (factor 1 = the tutorial mesh, 480 fluid and 120 solid cells; 0.5 also
works, every count stays an integer). Block
interiors by transfinite (Coons) interpolation; arcs are circles through three points, with nodes
uniform in angle; simpleGrading as in blockMesh (ratio of last to first cell). Fluid and solid nodes
coincide on the interface and A is a solid node at every level.

Usage:
  python blob_case.py <out dir> --factor 1 [--dt 0.01] [--end-time 10] [--scheme bdf2|euler]
                      [--dynamic-tau 0] [--nl-tol 1e-10] [--accelerator mvqn]
"""
import argparse
import json
import math
import os

RHO_F, NU_F = 1.0, 1.0
MU_F = RHO_F * NU_F
RHO_S, LAMBDA_S, MU_S = 1.0, 500.0, 50.0
E_S = MU_S * (3 * LAMBDA_S + 2 * MU_S) / (LAMBDA_S + MU_S)
NU_S = LAMBDA_S / (2 * (LAMBDA_S + MU_S))
DEPTH = 1.0          # solid slab depth (m); forces are per unit depth
RAMP = 2.0
CENTRE, RADIUS = (1.5, -0.5), 0.5
X_IN, X_OUT, Y_BOT, Y_TOP = 0.0, 6.5, -0.5, 1.0
POINT_A = (1.5, 0.0, 0.0)
FLUID_MDPA, SOLID_MDPA = "blob_fluid", "blob_structure"
TOL = 1e-9

# The z = -0.5 layer of system/fluid/blockMeshDict and system/solid/blockMeshDict
FLUID_VERTS = [(2, -0.5), (2.2, -0.5), (6.5, -0.5), (6.5, -0.005025253169), (1.994974747, -0.005025253169),
               (1.853553391, -0.1464466094), (6.5, 1), (1.994974747, 1), (1.5, 1), (1.5, 0.2), (1.5, 0),
               (1, -0.5), (0.8, -0.5), (0, -0.5), (0, -0.005025253169), (1.005025253, -0.005025253169),
               (1.146446609, -0.1464466094), (0, 1), (1.005025253, 1)]
# (v0, v1, v2, v3), (n1, n2), (grading along v0->v1, grading along v0->v3)
FLUID_BLOCKS = [((5, 4, 9, 10), (4, 6), (1, 1)), ((0, 1, 4, 5), (4, 6), (1, 1)),
                ((1, 2, 3, 4), (20, 6), (10, 1)), ((4, 3, 6, 7), (20, 6), (10, 2)),
                ((9, 4, 7, 8), (6, 6), (1, 2)), ((15, 16, 10, 9), (4, 6), (1, 1)),
                ((12, 11, 16, 15), (4, 6), (1, 1)), ((13, 12, 15, 14), (6, 6), (0.5, 1)),
                ((14, 15, 18, 17), (6, 6), (0.5, 2)), ((15, 9, 8, 18), (6, 6), (1, 2))]
FLUID_ARCS = {(0, 5): (1.961939766, -0.3086582838), (5, 10): (1.691341716, -0.03806023374),
              (1, 4): (2.146715673, -0.2321215973), (4, 9): (1.767878403, 0.1467156728),
              (11, 16): (1.038060234, -0.3086582838), (16, 10): (1.308658284, -0.03806023374),
              (12, 15): (0.8532843272, -0.2321215973), (15, 9): (1.232121597, 0.1467156728)}
SOLID_VERTS = [(1, -0.5), (1.1, -0.5), (1.9, -0.5), (2, -0.5), (1.146446609, -0.1464466094), (1.2, -0.2),
               (1.8, -0.2), (1.853553391, -0.1464466094)]
SOLID_BLOCKS = [((0, 1, 5, 4), (2, 6), (1, 1)), ((5, 6, 7, 4), (12, 2), (1, 1)),
                ((6, 2, 3, 7), (6, 2), (1, 1)), ((1, 2, 6, 5), (12, 6), (1, 1))]
SOLID_ARCS = {(0, 4): (1.038060234, -0.3086582838), (7, 3): (1.961939766, -0.3086582838),
              (4, 7): (1.5, 0), (1, 5): (1.130448187, -0.3469266271), (6, 2): (1.869551813, -0.3469266271),
              (5, 6): (1.5, -0.13)}


def fmt(v):
    return f"{v:.17g}"


def graded(n, ratio):
    """n + 1 parameters in [0, 1]; ratio = last cell / first cell (blockMesh simpleGrading)."""
    if abs(ratio - 1.0) < 1e-14 or n == 1:
        sizes = [1.0] * n
    else:
        r = ratio ** (1.0 / (n - 1))
        sizes = [r ** k for k in range(n)]
    total, acc, out = sum(sizes), 0.0, [0.0]
    for s in sizes[:-1]:
        acc += s
        out.append(acc / total)
    out.append(1.0)
    return out


def circle(p, q, r):
    ax, ay = p
    bx, by = q
    cx, cy = r
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    return ux, uy


def edge_points(verts, arcs, a, b, params):
    pa, pb = verts[a], verts[b]
    mid = arcs.get((a, b)) or arcs.get((b, a))
    if mid is None:
        return [(pa[0] + s * (pb[0] - pa[0]), pa[1] + s * (pb[1] - pa[1])) for s in params]
    c = circle(pa, mid, pb)
    if math.dist(c, CENTRE) < 1e-6 and abs(math.dist(pa, CENTRE) - RADIUS) < 1e-6:
        c, rad = CENTRE, RADIUS      # the interface circle exactly
    else:
        rad = 0.5 * (math.dist(c, pa) + math.dist(c, pb))
    ta = math.atan2(pa[1] - c[1], pa[0] - c[0])
    tb = math.atan2(pb[1] - c[1], pb[0] - c[0])
    tm = math.atan2(mid[1] - c[1], mid[0] - c[0])
    d1 = (tb - ta) % (2 * math.pi)
    dm = (tm - ta) % (2 * math.pi)
    dth = d1 if dm < d1 else d1 - 2 * math.pi
    pts = [(c[0] + rad * math.cos(ta + s * dth), c[1] + rad * math.sin(ta + s * dth)) for s in params]
    pts[0], pts[-1] = pa, pb
    return pts


def block_mesh(verts, blocks, arcs, factor):
    """2-D structured blocks -> (nodes {id: (x, y)}, quads [[n0, n1, n2, n3]] counter-clockwise)."""
    nodes, key_to_id, quads = {}, {}, []

    def node_id(p):
        key = (round(p[0] / TOL), round(p[1] / TOL))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                k = (key[0] + dx, key[1] + dy)
                if k in key_to_id:
                    return key_to_id[k]
        nid = len(nodes) + 1
        nodes[nid] = p
        key_to_id[key] = nid
        return nid

    for (v0, v1, v2, v3), (n_1, n_2), (g1, g2) in blocks:
        n1, n2 = round(n_1 * factor), round(n_2 * factor)
        if abs(n1 - n_1 * factor) > 1e-9 or abs(n2 - n_2 * factor) > 1e-9 or min(n1, n2) < 1:
            raise SystemExit(f"factor {factor} gives non-integer block counts")
        s, t = graded(n1, g1), graded(n2, g2)
        bottom, top = edge_points(verts, arcs, v0, v1, s), edge_points(verts, arcs, v3, v2, s)
        left, right = edge_points(verts, arcs, v0, v3, t), edge_points(verts, arcs, v1, v2, t)
        P0, P1, P2, P3 = verts[v0], verts[v1], verts[v2], verts[v3]
        ids = [[0] * (n2 + 1) for _ in range(n1 + 1)]
        for i in range(n1 + 1):
            for j in range(n2 + 1):
                if j == 0:
                    p = bottom[i]
                elif j == n2:
                    p = top[i]
                elif i == 0:
                    p = left[j]
                elif i == n1:
                    p = right[j]
                else:
                    xi, et = s[i], t[j]
                    p = tuple((1 - et) * bottom[i][k] + et * top[i][k] + (1 - xi) * left[j][k] + xi * right[j][k]
                              - ((1 - xi) * (1 - et) * P0[k] + xi * (1 - et) * P1[k] + xi * et * P2[k]
                                 + (1 - xi) * et * P3[k]) for k in range(2))
                ids[i][j] = node_id(p)
        for i in range(n1):
            for j in range(n2):
                q = [ids[i][j], ids[i + 1][j], ids[i + 1][j + 1], ids[i][j + 1]]
                quads.append(q)
    for q in quads:     # counter-clockwise
        if quad_area([nodes[n] for n in q]) < 0:
            q[1], q[3] = q[3], q[1]
    return nodes, quads


def quad_area(p):
    return 0.5 * sum(p[k][0] * p[(k + 1) % 4][1] - p[(k + 1) % 4][0] * p[k][1] for k in range(4))


def boundary_edges(quads):
    """Edges used by one quad: {(a, b): (quad index, local edge k)}, a -> b counter-clockwise."""
    count = {}
    for e, q in enumerate(quads):
        for k in range(4):
            a, b = q[k], q[(k + 1) % 4]
            key = (min(a, b), max(a, b))
            count[key] = None if key in count else (a, b, e, k)
    return [v for v in count.values() if v is not None]


def on_interface(p):
    return abs(math.dist(p, CENTRE) - RADIUS) < 1e-7 and p[1] > Y_BOT - TOL


def classify_fluid(pa, pb):
    if abs(pa[0] - X_IN) < TOL and abs(pb[0] - X_IN) < TOL:
        return "inlet"
    if abs(pa[0] - X_OUT) < TOL and abs(pb[0] - X_OUT) < TOL:
        return "outlet"
    if abs(pa[1] - Y_BOT) < TOL and abs(pb[1] - Y_BOT) < TOL:
        return "bottom"
    if abs(pa[1] - Y_TOP) < TOL and abs(pb[1] - Y_TOP) < TOL:
        return "top"
    if on_interface(pa) and on_interface(pb):
        return "interface"
    raise RuntimeError(f"unclassified fluid boundary edge {pa} {pb}")


def smp(fo, name, nodes, elements=(), conditions=()):
    fo.write(f"Begin SubModelPart {name}\n    Begin SubModelPartNodes\n")
    for n in nodes:
        fo.write(f"        {n}\n")
    fo.write("    End SubModelPartNodes\n    Begin SubModelPartElements\n")
    for e in elements:
        fo.write(f"        {e}\n")
    fo.write("    End SubModelPartElements\n    Begin SubModelPartConditions\n")
    for c in conditions:
        fo.write(f"        {c}\n")
    fo.write("    End SubModelPartConditions\nEnd SubModelPart\n")


def write_nodes(fo, coords):
    fo.write("Begin Nodes\n")
    for n in sorted(coords):
        fo.write(f"    {n} {fmt(coords[n][0])} {fmt(coords[n][1])} {fmt(coords[n][2])}\n")
    fo.write("End Nodes\n\n")


def write_fluid(path, faces_path, nodes2d, quads):
    """2-D fluid: Element2D4N quadrilaterals (counter-clockwise) and LineCondition2D2N on the inlet,
    outlet and interface edges, a -> b with the fluid on the left, so Kratos's normal (t_y, -t_x)
    points out of the fluid."""
    groups = {g: [] for g in ("inlet", "outlet", "bottom", "top", "interface")}
    for a, b, e, k in boundary_edges(quads):
        groups[classify_fluid(nodes2d[a], nodes2d[b])].append((a, b, e, k))
    nodes_of = {g: sorted({n for a, b, _, _ in v for n in (a, b)}) for g, v in groups.items()}
    interface = set(nodes_of["interface"])
    walls = set(nodes_of["bottom"]) | set(nodes_of["top"])
    with open(path, "w") as fo:
        fo.write("Begin ModelPartData\nEnd ModelPartData\n\nBegin Properties 0\nEnd Properties\n\n")
        fo.write("Begin Properties 1\nEnd Properties\n\n")
        write_nodes(fo, {n: (x, y, 0.0) for n, (x, y) in nodes2d.items()})
        fo.write("Begin Elements Element2D4N\n")
        for e, q in enumerate(quads, 1):
            fo.write(f"    {e} 1 " + " ".join(str(n) for n in q) + "\n")
        fo.write("End Elements\n\n")
        cond_ids, cid = {}, 1
        for g in ("inlet", "outlet", "interface"):
            fo.write("Begin Conditions LineCondition2D2N\n")
            cond_ids[g] = []
            for a, b, _, _ in groups[g]:
                fo.write(f"    {cid} 1 {a} {b}\n")
                cond_ids[g].append(cid)
                cid += 1
            fo.write("End Conditions\n\n")
        smp(fo, "Parts_Fluid", sorted(nodes2d), range(1, len(quads) + 1))
        smp(fo, "Inlet", nodes_of["inlet"], conditions=cond_ids["inlet"])
        smp(fo, "Outlet", nodes_of["outlet"], conditions=cond_ids["outlet"])
        smp(fo, "FluidInterface", nodes_of["interface"], conditions=cond_ids["interface"])
        smp(fo, "NoSlip", sorted(n for n in walls if n not in interface))
        fixed = walls | set(nodes_of["inlet"]) | set(nodes_of["outlet"])
        smp(fo, "MeshFixed", sorted(n for n in fixed if n not in interface))
    # Interface edges for the traction integral in MainKratos_blob.py: quad (counter-clockwise) and the
    # local edge index k (quad[k] -> quad[k + 1])
    with open(faces_path, "w") as fo:
        json.dump({"interface": [{"quad": quads[e], "k": k} for a, b, e, k in groups["interface"]]}, fo)
    area = sum(quad_area([nodes2d[n] for n in q]) for q in quads)
    return {"fluid_nodes": len(nodes2d), "fluid_quads": len(quads), "fluid_area": area,
            "boundary_edges": {g: len(v) for g, v in groups.items()},
            "fluid_interface_nodes": nodes_of["interface"],
            "min_edge": min(math.dist(nodes2d[q[k]], nodes2d[q[(k + 1) % 4]]) for q in quads for k in range(4))}


def write_solid(path, nodes2d, quads, fluid_nodes2d, fluid_iface_ids):
    """3-D solid one hexahedron thick. The 2-D nodes are renumbered so that the interface nodes come
    first, in the order of the fluid interface node ids, and take the fluid's coordinates exactly;
    2-D node n becomes n (z = 0) and N + n (z = DEPTH)."""
    fluid_pos = {n: i for i, n in enumerate(fluid_iface_ids)}
    match = {}
    for n, p in nodes2d.items():
        if on_interface(p):
            f = min(fluid_iface_ids, key=lambda m: math.dist(fluid_nodes2d[m], p))
            if math.dist(fluid_nodes2d[f], p) > 1e-9:
                raise RuntimeError(f"solid interface node {p} has no fluid node")
            match[n] = f
    if sorted(match.values()) != sorted(fluid_iface_ids):
        raise RuntimeError("solid and fluid interface nodes do not match one to one")
    iface = sorted(match, key=lambda n: fluid_pos[match[n]])
    rest = [n for n in sorted(nodes2d) if n not in match]
    new_id = {n: i for i, n in enumerate(iface + rest, 1)}
    nodes = {new_id[n]: (fluid_nodes2d[match[n]] if n in match else p) for n, p in nodes2d.items()}
    quads = [[new_id[n] for n in q] for q in quads]
    n2, m = len(nodes), len(iface)
    coords = {}
    for n, (x, y) in nodes.items():
        coords[n] = (x, y, 0.0)
        coords[n2 + n] = (x, y, DEPTH)
    hexes = [q + [n2 + n for n in q] for q in quads]
    z0 = list(range(1, m + 1))
    z1 = [n2 + n for n in z0]
    with open(path, "w") as fo:
        fo.write("Begin ModelPartData\nEnd ModelPartData\n\nBegin Properties 0\nEnd Properties\n\n")
        write_nodes(fo, coords)
        fo.write("Begin Elements TotalLagrangianElement3D8N\n")
        for e, h in enumerate(hexes, 1):
            fo.write(f"    {e} 0 " + " ".join(str(n) for n in h) + "\n")
        fo.write("End Elements\n\n")
        fo.write("Begin Conditions PointLoadCondition3D1N\n")
        for c, n in enumerate(z0 + z1, 1):
            fo.write(f"    {c} 0 {n}\n")
        fo.write("End Conditions\n\n")
        smp(fo, "Parts_Structure", sorted(coords), range(1, len(hexes) + 1))
        smp(fo, "Base", [n for n in sorted(coords) if abs(coords[n][1] - Y_BOT) < TOL])
        smp(fo, "AllNodes", sorted(coords))
        smp(fo, "InterfaceZ0", z0, conditions=range(1, m + 1))
        smp(fo, "InterfaceZ1", z1, conditions=range(m + 1, 2 * m + 1))
    area = sum(quad_area([nodes[n] for n in q]) for q in quads)
    a = [n for n in sorted(coords) if math.dist(coords[n], POINT_A) < 1e-10]
    if len(a) != 1:
        raise RuntimeError("point A is not a solid node")
    return {"solid_nodes": len(coords), "solid_hexes": len(hexes), "solid_area": area,
            "interface_nodes": m, "node_a": a[0], "node_a_z1": n2 + a[0]}


def vector_process(mp, var, constrained, value, module="assign_vector_variable_process",
                   name="AssignVectorVariableProcess"):
    p = {"python_module": module, "kratos_module": "KratosMultiphysics", "process_name": name,
         "Parameters": {"model_part_name": mp, "variable_name": var, "constrained": constrained,
                        "interval": [0.0, "End"]}}
    if value is not None:
        p["Parameters"]["value"] = value
    return p


def vtk(mp, variables, vtk_steps):
    return {"python_module": "vtk_output_process", "kratos_module": "KratosMultiphysics",
            "process_name": "VtkOutputProcess",
            "Parameters": {"model_part_name": mp, "output_control_type": "step", "output_interval": vtk_steps,
                           "file_format": "binary", "output_precision": 8, "output_sub_model_parts": False,
                           "output_path": "vtk_output", "save_output_files_in_folder": True,
                           "nodal_solution_step_data_variables": variables}}


def linear_solver(args, block_size):
    """Fluid (block 3: u_x, u_y, p) and mesh-motion (block 2) linear solver: amgcl (ILU0-smoothed
    aggregation, GMRES; "amgcl_block" with block matrices) or Eigen sparse LU. Plain amgcl stalls at
    factor 8 (relative residual 0.1-0.4 after 1000 iterations); at factor 4 amgcl and LU give the same
    coupled solution to 1e-15."""
    if args.fluid_solver == "lu":
        return {"solver_type": "LinearSolversApplication.sparse_lu"}
    params = {"solver_type": "amgcl", "tolerance": args.amgcl_tol, "max_iteration": 1000}
    if args.fluid_solver == "amgcl_block":
        params.update({"smoother_type": "ilu0", "krylov_type": "gmres", "coarsening_type": "aggregation",
                       "gmres_krylov_space_dimension": 100, "block_size": block_size,
                       "use_block_matrices_if_possible": True})
    return params


def outlet_velocity(args, fl):
    """--outlet uy0: u_y = 0 at the outlet as well as p = 0, the nearest Kratos's QSVMS fluid comes to
    solids4foam's p = 0 with a zero normal gradient of the velocity. The default ("traction") leaves the
    velocity free, so the outlet condition is the natural one, zero viscous traction."""
    if getattr(args, "outlet", "traction") == "traction":
        return []
    return [vector_process(f"{fl}.Outlet", "VELOCITY", [False, True, False], [None, 0.0, None])]


def fluid_parameters(args, vtk_steps):
    fl = "FluidModelPart"
    return {
        "analysis_stage": "KratosMultiphysics.FluidDynamicsApplication.fluid_dynamics_analysis",
        "problem_data": {"problem_name": "blob_fluid", "parallel_type": "OpenMP", "echo_level": 0,
                         "start_time": 0.0, "end_time": args.end_time},
        "solver_settings": {
            "solver_type": "ale_fluid", "echo_level": 0,
            "ale_boundary_parts": ["FluidInterface"],
            "mesh_motion_solver_settings": {
                "solver_type": "structural_similarity", "echo_level": 0,
                "mesh_velocity_calculation": {"time_scheme": "bdf2"},
                "linear_solver_settings": linear_solver(args, 2)},
            "fluid_solver_settings": {
                "solver_type": "Monolithic", "model_part_name": fl, "domain_size": 2,
                "model_import_settings": {"input_type": "mdpa", "input_filename": FLUID_MDPA},
                "material_import_settings": {"materials_filename": "FluidMaterials.json"},
                "echo_level": args.fluid_echo, "compute_reactions": True, "maximum_iterations": 20,
                "relative_velocity_tolerance": args.fluid_rel_tol, "absolute_velocity_tolerance": 1e-12,
                "relative_pressure_tolerance": args.fluid_rel_tol, "absolute_pressure_tolerance": 1e-10,
                "volume_model_part_name": f"{fl}.Parts_Fluid",
                "skin_parts": [f"{fl}.Inlet", f"{fl}.Outlet", f"{fl}.FluidInterface"],
                "no_skin_parts": [f"{fl}.NoSlip", f"{fl}.MeshFixed"],
                "time_scheme": "bdf2",
                "time_stepping": {"automatic_time_step": False, "time_step": args.dt},
                "formulation": {"element_type": "qsvms", "use_orthogonal_subscales": False,
                                "dynamic_tau": args.dynamic_tau, "element_manages_time_integration": False},
                "linear_solver_settings": linear_solver(args, 3)}},
        "processes": {
            "initial_conditions_process_list": [],
            "boundary_conditions_process_list": [
                # The inlet velocity is set every step by MainKratos_blob.py
                {"python_module": "apply_outlet_process", "kratos_module": "KratosMultiphysics.FluidDynamicsApplication",
                 "process_name": "ApplyOutletProcess",
                 "Parameters": {"model_part_name": f"{fl}.Outlet", "variable_name": "PRESSURE",
                                "constrained": True, "value": 0.0, "hydrostatic_outlet": False, "h_top": 0.0}},
                vector_process(f"{fl}.NoSlip", "VELOCITY", [True, True, False], [0.0, 0.0, None]),
                *outlet_velocity(args, fl),
                # Interface: velocity fixed (the ALE solver copies MESH_VELOCITY into it before each fluid
                # solve), mesh displacement fixed (set from the solid by the coupling)
                vector_process(f"{fl}.FluidInterface", "VELOCITY", [True, True, False], [0.0, 0.0, None]),
                vector_process(f"{fl}.FluidInterface", "MESH_DISPLACEMENT", [True, True, True], None,
                               "fix_vector_variable_process", "FixVectorVariableProcess"),
                vector_process(f"{fl}.MeshFixed", "MESH_DISPLACEMENT", [True, True, True], [0.0, 0.0, 0.0])],
            "gravity": [],
            "auxiliar_process_list": []},
        "output_processes": {"vtk_output": [
            vtk(f"{fl}.Parts_Fluid", ["VELOCITY", "PRESSURE", "MESH_DISPLACEMENT", "MESH_VELOCITY", "REACTION"],
                vtk_steps)]}}


def structure_solver(args):
    """Default: none given, so Kratos takes the fastest direct solver (Eigen sparse LU here)."""
    if args.structure_solver == "lu":
        return {}
    return {"linear_solver_settings": {"solver_type": "amgcl", "smoother_type": "ilu0", "krylov_type": "bicgstab",
                                       "coarsening_type": "aggregation", "tolerance": 1e-12, "max_iteration": 1000,
                                       "block_size": 3, "use_block_matrices_if_possible": True}}


def structure_parameters(args, vtk_steps):
    return {
        "analysis_stage": "KratosMultiphysics.StructuralMechanicsApplication.structural_mechanics_analysis",
        "problem_data": {"problem_name": "blob_structure", "parallel_type": "OpenMP", "echo_level": 0,
                         "start_time": 0.0, "end_time": args.end_time},
        "solver_settings": {
            "solver_type": "Dynamic", "model_part_name": "Structure", "domain_size": 3,
            "echo_level": 0, "analysis_type": "non_linear", "time_integration_method": "implicit",
            "scheme_type": "backward_euler" if args.scheme == "euler" else "bdf2",
            "model_import_settings": {"input_type": "mdpa", "input_filename": SOLID_MDPA},
            "material_import_settings": {"materials_filename": "StructuralMaterials.json"},
            "time_stepping": {"time_step": args.dt},
            "convergence_criterion": "residual_criterion",
            "residual_relative_tolerance": 1e-9, "residual_absolute_tolerance": 1e-11,
            "max_iteration": 20, "rotation_dofs": False, **structure_solver(args)},
        "processes": {
            "constraints_process_list": [
                vector_process("Structure.Base", "DISPLACEMENT", [True, True, True], [0.0, 0.0, 0.0]),
                vector_process("Structure.AllNodes", "DISPLACEMENT", [False, False, True], [None, None, 0.0])],
            "loads_process_list": [],
            "list_other_processes": []},
        "output_processes": {"vtk_output": [vtk("Structure.Parts_Structure", ["DISPLACEMENT", "POINT_LOAD"],
                                                vtk_steps)]}}


def cosim_parameters(args):
    accel = {"type": args.accelerator, "solver": "structure", "data_name": "disp"}
    if args.accelerator in ("mvqn", "iqnils"):
        accel["alpha"] = args.alpha
    load_out = [{"data": "load", "to_solver": "structure", "to_solver_data": f"load_{z}",
                 "data_transfer_operator": "copy", "data_transfer_operator_options": ["swap_sign"],
                 "after_data_transfer_operations": [f"half_{z}"]} for z in ("z0", "z1")]
    return {
        "problem_data": {"problem_name": "blob", "parallel_type": "OpenMP", "echo_level": 0,
                         "print_colors": False, "start_time": 0.0, "end_time": args.end_time},
        "solver_settings": {
            "type": "coupled_solvers.gauss_seidel_strong", "echo_level": args.cosim_echo,
            "num_coupling_iterations": args.nl_max_it,
            "convergence_accelerators": [accel],
            "convergence_criteria": [{"type": "relative_norm_previous_residual", "solver": "structure",
                                      "data_name": "disp", "abs_tolerance": args.nl_tol,
                                      "rel_tolerance": 1e-30}],
            "data_transfer_operators": {"copy": {"type": "copy"}},
            "coupling_operations": {f"half_{z}": {"type": "scaling", "solver": "structure",
                                                  "data_name": f"load_{z}", "scaling_factor": 0.5}
                                    for z in ("z0", "z1")},
            "coupling_sequence": [
                {"name": "fluid",
                 "input_data_list": [{"data": "disp", "from_solver": "structure", "from_solver_data": "disp",
                                      "data_transfer_operator": "copy"}],
                 "output_data_list": load_out},
                {"name": "structure", "input_data_list": [], "output_data_list": []}],
            "solvers": {
                "fluid": {
                    "type": "solver_wrappers.kratos.fluid_dynamics_wrapper",
                    "solver_wrapper_settings": {"input_file": "ProjectParametersFluid"},
                    "data": {
                        "disp": {"model_part_name": "FluidModelPart.FluidInterface",
                                 "variable_name": "MESH_DISPLACEMENT", "dimension": 2},
                        "load": {"model_part_name": "FluidModelPart.FluidInterface",
                                 "variable_name": "REACTION", "dimension": 2}}},
                "structure": {
                    "type": "solver_wrappers.kratos.structural_mechanics_wrapper",
                    "solver_wrapper_settings": {"input_file": "ProjectParametersStructure"},
                    "data": {
                        "disp": {"model_part_name": "Structure.InterfaceZ0", "variable_name": "DISPLACEMENT",
                                 "dimension": 2},
                        "load_z0": {"model_part_name": "Structure.InterfaceZ0", "variable_name": "POINT_LOAD",
                                    "dimension": 2},
                        "load_z1": {"model_part_name": "Structure.InterfaceZ1", "variable_name": "POINT_LOAD",
                                    "dimension": 2}}}}}}


def write_materials(out):
    with open(os.path.join(out, "FluidMaterials.json"), "w") as fo:
        json.dump({"properties": [{"model_part_name": "FluidModelPart.Parts_Fluid", "properties_id": 1,
                                   "Material": {"constitutive_law": {"name": "Newtonian2DLaw"},
                                                "Variables": {"DENSITY": RHO_F, "DYNAMIC_VISCOSITY": MU_F},
                                                "Tables": {}}}]}, fo, indent=4)
    # Simo-Taylor neo-Hookean: W = (mu/2)(J^(-2/3) I_1 - 3) + (K/4)(J^2 - 1) - (K/2) ln J with
    # K = E / (3 (1 - 2 nu)) = lambda + 2 mu / 3 and mu = E / (2 (1 + nu)), the paper's law
    with open(os.path.join(out, "StructuralMaterials.json"), "w") as fo:
        json.dump({"properties": [{"model_part_name": "Structure.Parts_Structure", "properties_id": 1,
                                   "Material": {"constitutive_law": {
                                       "name": "ConstitutiveLawsApplication.HyperElasticSimoTaylorNeoHookean3DLaw"},
                                                "Variables": {"DENSITY": RHO_S, "YOUNG_MODULUS": E_S,
                                                              "POISSON_RATIO": NU_S},
                                                "Tables": {}}}]}, fo, indent=4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--factor", type=float, default=1.0, help="block counts x factor; 1 = the tutorial mesh")
    ap.add_argument("--dt", type=float, default=0.01)
    ap.add_argument("--end-time", type=float, default=10.0)
    ap.add_argument("--scheme", choices=("euler", "bdf2"), default="bdf2")
    ap.add_argument("--dynamic-tau", type=float, default=0.0,
                    help="0: the stabilisation parameter does not depend on dt")
    ap.add_argument("--nl-tol", type=float, default=1e-10, help="RMS interface displacement residual (m)")
    ap.add_argument("--nl-max-it", type=int, default=50)
    ap.add_argument("--accelerator", choices=("mvqn", "iqnils", "aitken"), default="mvqn")
    ap.add_argument("--alpha", type=float, default=0.125, help="first relaxation factor of mvqn/iqnils")
    ap.add_argument("--fluid-rel-tol", type=float, default=1e-8)
    ap.add_argument("--structure-solver", choices=("lu", "amgcl"), default="lu")
    ap.add_argument("--fluid-solver", choices=("amgcl", "amgcl_block", "lu"), default="amgcl",
                    help="linear solver of the fluid and the mesh motion")
    ap.add_argument("--amgcl-tol", type=float, default=1e-10)
    ap.add_argument("--fluid-echo", type=int, default=0)
    ap.add_argument("--cosim-echo", type=int, default=1)
    ap.add_argument("--vtk-every", type=float, default=1.0)
    ap.add_argument("--outlet", choices=("traction", "uy0"), default="traction",
                    help="traction: p = 0, velocity free; uy0: p = 0 and u_y = 0")
    args = ap.parse_args()
    if os.path.exists(args.out):
        raise SystemExit(f"{args.out} exists, refusing to overwrite")
    fnodes, fquads = block_mesh(FLUID_VERTS, FLUID_BLOCKS, FLUID_ARCS, args.factor)
    snodes, squads = block_mesh(SOLID_VERTS, SOLID_BLOCKS, SOLID_ARCS, args.factor)
    os.makedirs(args.out)
    finfo = write_fluid(os.path.join(args.out, FLUID_MDPA + ".mdpa"), os.path.join(args.out, "force_faces.json"),
                        fnodes, fquads)
    sinfo = write_solid(os.path.join(args.out, SOLID_MDPA + ".mdpa"), snodes, squads, fnodes,
                        finfo.pop("fluid_interface_nodes"))
    vtk_steps = max(1, round(args.vtk_every / args.dt))
    for name, params in (("ProjectParameters.json", cosim_parameters(args)),
                         ("ProjectParametersFluid.json", fluid_parameters(args, vtk_steps)),
                         ("ProjectParametersStructure.json", structure_parameters(args, vtk_steps))):
        with open(os.path.join(args.out, name), "w") as fo:
            json.dump(params, fo, indent=4)
    write_materials(args.out)
    case = dict(vars(args), **finfo, **sinfo, generator="blob_case.py", ramp_s=RAMP, point_a=POINT_A,
                depth=DEPTH, mu=MU_F, E_s=E_S, nu_s=NU_S)
    with open(os.path.join(args.out, "case.json"), "w") as fo:
        json.dump(case, fo, indent=2)
    print(json.dumps(case))


if __name__ == "__main__":
    main()
