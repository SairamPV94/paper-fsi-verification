#!/usr/bin/env python3
"""Write a Kratos input set for the blobInTreacle benchmark at any mesh level.

Definition as the solids4foam tutorial tutorials/fluidSolidInteraction/blobInTreacle (1b5ab0963) and the
paper (sec:blob): channel [0, 6.5] x [-0.5, 1] m, elastic half cylinder of radius 0.5 m centred at
(1.5, -0.5) m and fixed at its base; inlet u_x = g(t) (1 + 2y)(1 - y), g = (1 - cos(pi t / 2 s)) / 2 for
t <= 2 s and 1 after; outlet traction free (p = 0); walls and interface no-slip; fluid rho 1, nu 1;
solid rho 1, compressible neo-Hookean (paper Eq. neo-Hookean, Simo-Taylor volumetric term),
lambda 500 Pa, mu 50 Pa, total Lagrangian; top point A = (1.5, 0).

Kratos's FSI solver needs the fluid and the solid in the same dimension, and its plane-strain
Simo-Taylor law uses a 2-D isochoric split, which is not the paper's law. The case is therefore a 3-D
slab, one hexahedron thick (z in [0, 1] m), with v_z = 0, u_z = 0 and mesh u_z = 0 at every node:
the slab is symmetric about its mid-plane, so the solution is the same at z = 0 and z = 1 and equals
the 2-D (plane-strain) solution of the discretisation, with F_33 = 1 in the solid, where
HyperElasticSimoTaylorNeoHookean3DLaw is the paper's law. The depth of 1 m gives forces per unit
depth and leaves the fluid element size (minimum face-centre distance) to the in-plane cell.

Mesh: the block topology, curved edges and gradings of the tutorial's blockMeshDicts, every block
count multiplied by --factor (factor 1 = the tutorial mesh, 480 fluid and 120 solid cells). Block
interiors by transfinite (Coons) interpolation; arcs are circles through three points, with nodes
uniform in angle; simpleGrading as in blockMesh (ratio of last to first cell). Fluid and solid nodes
coincide on the interface and A is a solid node at every level.

Usage:
  python blob_case.py <out dir> --factor 1 [--dt 0.01] [--end-time 10] [--scheme bdf2|euler]
                      [--dynamic-tau 0] [--nl-tol 1e-10] [--accelerator MVQN]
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
DEPTH = 1.0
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
    if abs(ratio - 1.0) < 1e-14:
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

    for (v0, v1, v2, v3), (n1, n2), (g1, g2) in blocks:
        n1, n2 = n1 * factor, n2 * factor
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


def extrude(nodes2d, quads, node_offset):
    """2-D node n -> 3-D nodes offset + n (z = 0) and offset + N + n (z = DEPTH)."""
    n2 = len(nodes2d)
    coords = {}
    for n, (x, y) in nodes2d.items():
        coords[node_offset + n] = (x, y, 0.0)
        coords[node_offset + n2 + n] = (x, y, DEPTH)
    hexes = [[node_offset + q[k] for k in range(4)] + [node_offset + n2 + q[k] for k in range(4)] for q in quads]
    return coords, hexes, n2


def skin_triangles(edges, node_offset, n2):
    """Each boundary edge a -> b (counter-clockwise in the region, so the region is on its left and
    the outward normal is (t_y, -t_x)) -> two triangles of the quad (a0, b0, b1, a1), oriented with
    their normal out of the region."""
    tris = []
    for a, b in edges:
        a0, b0, a1, b1 = node_offset + a, node_offset + b, node_offset + n2 + a, node_offset + n2 + b
        tris += [[a0, a1, b1], [a0, b1, b0]]
    return tris


def write_nodes(fo, coords):
    fo.write("Begin Nodes\n")
    for n in sorted(coords):
        fo.write(f"    {n} {fmt(coords[n][0])} {fmt(coords[n][1])} {fmt(coords[n][2])}\n")
    fo.write("End Nodes\n\n")


def write_conditions(fo, name, tris, first_id):
    fo.write(f"Begin Conditions {name}\n")
    for c, t in enumerate(tris, first_id):
        fo.write(f"    {c} 0 {t[0]} {t[1]} {t[2]}\n")
    fo.write("End Conditions\n\n")
    return list(range(first_id, first_id + len(tris)))


def write_fluid(path, faces_path, nodes2d, quads):
    coords, hexes, n2 = extrude(nodes2d, quads, 0)
    groups = {g: [] for g in ("inlet", "outlet", "bottom", "top", "interface")}
    for a, b, e, k in boundary_edges(quads):
        groups[classify_fluid(nodes2d[a], nodes2d[b])].append((a, b, e, k))
    nodes_of = {g: sorted({n + off for a, b, _, _ in v for n in (a, b) for off in (0, n2)})
                for g, v in groups.items()}
    interface = set(nodes_of["interface"])
    walls = set(nodes_of["bottom"]) | set(nodes_of["top"])
    with open(path, "w") as fo:
        fo.write("Begin ModelPartData\nEnd ModelPartData\n\nBegin Properties 0\nEnd Properties\n\n")
        fo.write("Begin Properties 1\nEnd Properties\n\n")
        write_nodes(fo, coords)
        fo.write("Begin Elements Element3D8N\n")
        for e, h in enumerate(hexes, 1):
            fo.write(f"    {e} 1 " + " ".join(str(n) for n in h) + "\n")
        fo.write("End Elements\n\n")
        cond_ids, cid = {}, 1
        for g in ("inlet", "outlet", "interface"):
            tris = skin_triangles([(a, b) for a, b, _, _ in groups[g]], 0, n2)
            cond_ids[g] = write_conditions(fo, "SurfaceCondition3D3N", tris, cid)
            cid += len(tris)
        smp(fo, "Parts_Fluid", sorted(coords), range(1, len(hexes) + 1))
        smp(fo, "Inlet", nodes_of["inlet"], conditions=cond_ids["inlet"])
        smp(fo, "Outlet", nodes_of["outlet"], conditions=cond_ids["outlet"])
        smp(fo, "FluidInterface", nodes_of["interface"], conditions=cond_ids["interface"])
        smp(fo, "NoSlip", sorted(n for n in walls if n not in interface))
        smp(fo, "AllNodes", sorted(coords))
        fixed = walls | set(nodes_of["inlet"]) | set(nodes_of["outlet"])
        smp(fo, "MeshFixed", sorted(n for n in fixed if n not in interface))
    # Interface edges for the traction integral in MainKratos_blob.py: 2-D (z = 0) edge a -> b, its quad
    # (counter-clockwise, 3-D ids of the z = 0 layer) and the local edge index k (quad[k] -> quad[k + 1])
    with open(faces_path, "w") as fo:
        json.dump({"interface": [{"quad": quads[e], "k": k} for a, b, e, k in groups["interface"]]}, fo)
    area = sum(quad_area([nodes2d[n] for n in q]) for q in quads)
    return {"fluid_nodes": len(coords), "fluid_hexes": len(hexes), "fluid_area": area,
            "boundary_edges": {g: len(v) for g, v in groups.items()},
            "min_edge": min(math.dist(nodes2d[q[k]], nodes2d[q[(k + 1) % 4]]) for q in quads for k in range(4))}


def write_solid(path, nodes2d, quads, node_offset, elem_offset, fluid_nodes2d):
    # Interface nodes: the fluid's coordinates exactly
    fluid_iface = [p for p in fluid_nodes2d.values() if on_interface(p)]
    for n, p in nodes2d.items():
        if on_interface(p):
            q = min(fluid_iface, key=lambda f: math.dist(f, p))
            if math.dist(q, p) > 1e-9:
                raise RuntimeError(f"solid interface node {p} has no fluid node")
            nodes2d[n] = q
    coords, hexes, n2 = extrude(nodes2d, quads, node_offset)
    edges = [(a, b) for a, b, _, _ in boundary_edges(quads)
             if on_interface(nodes2d[a]) and on_interface(nodes2d[b])]
    tris = skin_triangles(edges, node_offset, n2)
    with open(path, "w") as fo:
        fo.write("Begin ModelPartData\nEnd ModelPartData\n\nBegin Properties 0\nEnd Properties\n\n")
        write_nodes(fo, coords)
        fo.write("Begin Elements TotalLagrangianElement3D8N\n")
        eids = []
        for e, h in enumerate(hexes, elem_offset + 1):
            eids.append(e)
            fo.write(f"    {e} 0 " + " ".join(str(n) for n in h) + "\n")
        fo.write("End Elements\n\n")
        cids = write_conditions(fo, "SurfaceCondition3D3N", tris, 1)
        smp(fo, "Parts_Structure", sorted(coords), eids)
        smp(fo, "Base", [n for n in sorted(coords) if abs(coords[n][1] - Y_BOT) < TOL])
        smp(fo, "AllNodes", sorted(coords))
        smp(fo, "StructureInterface", sorted({n for t in tris for n in t}), conditions=cids)
    area = sum(quad_area([nodes2d[n] for n in q]) for q in quads)
    a = [n for n in sorted(coords) if math.dist(coords[n], POINT_A) < 1e-10]
    if len(a) != 1:
        raise RuntimeError("point A is not a solid node")
    return {"solid_nodes": len(coords), "solid_hexes": len(hexes), "solid_area": area,
            "interface_edges": len(edges), "node_a": a[0]}


def vector_process(mp, var, constrained, value):
    return {"python_module": "assign_vector_variable_process", "kratos_module": "KratosMultiphysics",
            "process_name": "AssignVectorVariableProcess",
            "Parameters": {"model_part_name": mp, "variable_name": var, "constrained": constrained,
                           "value": value, "interval": [0.0, "End"]}}


def parameters(args, vtk_steps):
    # The FSI solver requires the mesh-velocity scheme name to equal the fluid's ("bdf2",
    # BDF2TurbulentScheme); for --scheme euler MainKratos_blob.py sets BDF1 coefficients in the fluid
    # every step and a BDF1 mesh-velocity helper (as the tube and beam runs)
    solid_scheme = "backward_euler" if args.scheme == "euler" else "bdf2"
    fluid = "FluidModelPart"
    accel = {"solver_type": args.accelerator}
    if args.accelerator == "Relaxation":
        accel.update({"acceleration_type": "Aitken", "w_0": 0.5})
    return {
        "analysis_stage": "KratosMultiphysics.FSIApplication.fsi_analysis",
        "problem_data": {"problem_name": "blob", "parallel_type": "OpenMP", "echo_level": 0,
                         "start_time": 0.0, "end_time": args.end_time},
        "solver_settings": {
            "solver_type": "partitioned", "coupling_scheme": "dirichlet_neumann", "echo_level": 1,
            "structure_solver_settings": {
                "solver_type": "Dynamic", "model_part_name": "Structure", "domain_size": 3,
                "echo_level": 0, "analysis_type": "non_linear", "time_integration_method": "implicit",
                "scheme_type": solid_scheme,
                "model_import_settings": {"input_type": "mdpa", "input_filename": SOLID_MDPA},
                "material_import_settings": {"materials_filename": "StructuralMaterials.json"},
                "time_stepping": {"time_step": args.dt},
                "convergence_criterion": "residual_criterion",
                "residual_relative_tolerance": 1e-9, "residual_absolute_tolerance": 1e-11,
                "max_iteration": 20, "rotation_dofs": False},
            "fluid_solver_settings": {
                "solver_type": "Monolithic", "model_part_name": fluid, "domain_size": 3,
                "model_import_settings": {"input_type": "mdpa", "input_filename": FLUID_MDPA},
                "material_import_settings": {"materials_filename": "FluidMaterials.json"},
                "echo_level": args.fluid_echo, "compute_reactions": True, "maximum_iterations": 20,
                "relative_velocity_tolerance": args.fluid_rel_tol, "absolute_velocity_tolerance": 1e-12,
                "relative_pressure_tolerance": args.fluid_rel_tol, "absolute_pressure_tolerance": 1e-10,
                "volume_model_part_name": f"{fluid}.Parts_Fluid",
                "skin_parts": [f"{fluid}.Inlet", f"{fluid}.Outlet", f"{fluid}.FluidInterface"],
                "no_skin_parts": [f"{fluid}.NoSlip", f"{fluid}.AllNodes", f"{fluid}.MeshFixed"],
                "time_scheme": "bdf2",
                "time_stepping": {"automatic_time_step": False, "time_step": args.dt},
                "formulation": {"element_type": "qsvms", "use_orthogonal_subscales": False,
                                "dynamic_tau": args.dynamic_tau, "element_manages_time_integration": False},
                "linear_solver_settings": {"solver_type": "amgcl", "tolerance": args.amgcl_tol,
                                           "max_iteration": 1000}},
            "mesh_solver_settings": {
                "echo_level": 0, "domain_size": 3, "model_part_name": fluid,
                "solver_type": "structural_similarity",
                "mesh_velocity_calculation": {"time_scheme": "bdf2"}},
            "coupling_settings": {
                "nl_tol": args.nl_tol, "nl_max_it": args.nl_max_it, "solve_mesh_at_each_iteration": True,
                "coupling_strategy_settings": accel,
                "structure_interfaces_list": ["Structure.StructureInterface"],
                "fluid_interfaces_list": [f"{fluid}.FluidInterface"],
                "mapper_settings": [{"mapper_face": "unique",
                                     "fluid_interface_submodelpart_name": f"{fluid}.FluidInterface",
                                     "structure_interface_submodelpart_name": "Structure.StructureInterface"}]}},
        "processes": {
            "structure_constraints_process_list": [
                vector_process("Structure.Base", "DISPLACEMENT", [True, True, True], [0.0, 0.0, 0.0]),
                vector_process("Structure.AllNodes", "DISPLACEMENT", [False, False, True], [None, None, 0.0])],
            "structure_loads_process_list": [],
            "fluid_initial_conditions_process_list": [],
            "fluid_boundary_conditions_process_list": [
                # The inlet velocity is set every step by MainKratos_blob.py
                {"python_module": "apply_outlet_process", "kratos_module": "KratosMultiphysics.FluidDynamicsApplication",
                 "process_name": "ApplyOutletProcess",
                 "Parameters": {"model_part_name": f"{fluid}.Outlet", "variable_name": "PRESSURE",
                                "constrained": True, "value": 0.0, "hydrostatic_outlet": False, "h_top": 0.0}},
                vector_process(f"{fluid}.NoSlip", "VELOCITY", [True, True, True], [0.0, 0.0, 0.0]),
                vector_process(f"{fluid}.AllNodes", "VELOCITY", [False, False, True], [None, None, 0.0]),
                vector_process(f"{fluid}.MeshFixed", "MESH_DISPLACEMENT", [True, True, True], [0.0, 0.0, 0.0]),
                vector_process(f"{fluid}.AllNodes", "MESH_DISPLACEMENT", [False, False, True], [None, None, 0.0])],
            "fluid_gravity": [],
            "fluid_auxiliar_process_list": []},
        "output_processes": {"vtk_output": [
            {"python_module": "vtk_output_process", "kratos_module": "KratosMultiphysics",
             "process_name": "VtkOutputProcess",
             "Parameters": {"model_part_name": mp, "output_control_type": "step", "output_interval": vtk_steps,
                            "file_format": "binary", "output_precision": 8, "output_sub_model_parts": False,
                            "output_path": "vtk_output", "save_output_files_in_folder": True,
                            "nodal_solution_step_data_variables": vars_}}
            for mp, vars_ in (("Structure.Parts_Structure", ["DISPLACEMENT"]),
                              (f"{fluid}.Parts_Fluid", ["VELOCITY", "PRESSURE", "MESH_DISPLACEMENT", "REACTION"]))]}}


def write_materials(out):
    with open(os.path.join(out, "FluidMaterials.json"), "w") as fo:
        json.dump({"properties": [{"model_part_name": "FluidModelPart.Parts_Fluid", "properties_id": 1,
                                   "Material": {"constitutive_law": {"name": "Newtonian3DLaw"},
                                                "Variables": {"DENSITY": RHO_F, "DYNAMIC_VISCOSITY": MU_F},
                                                "Tables": {}}}]}, fo, indent=4)
    # Simo-Taylor neo-Hookean: W = (mu/2)(J^(-2/3) I_1 - 3) + (K/4)(J^2 - 1) - (K/2) ln J with
    # K = E / (3 (1 - 2 nu)) = lambda + 2 mu / 3 and mu = E / (2 (1 + nu)), the paper's law
    with open(os.path.join(out, "StructuralMaterials.json"), "w") as fo:
        json.dump({"properties": [{"model_part_name": "Structure.Parts_Structure", "properties_id": 2,
                                   "Material": {"constitutive_law": {
                                       "name": "ConstitutiveLawsApplication.HyperElasticSimoTaylorNeoHookean3DLaw"},
                                                "Variables": {"DENSITY": RHO_S, "YOUNG_MODULUS": E_S,
                                                              "POISSON_RATIO": NU_S},
                                                "Tables": {}}}]}, fo, indent=4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--factor", type=int, default=1, help="block counts x factor; 1 = the tutorial mesh")
    ap.add_argument("--dt", type=float, default=0.01)
    ap.add_argument("--end-time", type=float, default=10.0)
    ap.add_argument("--scheme", choices=("euler", "bdf2"), default="bdf2")
    ap.add_argument("--dynamic-tau", type=float, default=0.0,
                    help="0: the stabilisation parameter does not depend on dt")
    ap.add_argument("--nl-tol", type=float, default=1e-10, help="RMS interface displacement residual (m)")
    ap.add_argument("--nl-max-it", type=int, default=50)
    ap.add_argument("--accelerator", choices=("MVQN", "MVQN_recursive", "IBQN_MVQN", "Relaxation"), default="MVQN")
    ap.add_argument("--fluid-rel-tol", type=float, default=1e-8)
    ap.add_argument("--amgcl-tol", type=float, default=1e-10)
    ap.add_argument("--fluid-echo", type=int, default=0)
    ap.add_argument("--vtk-every", type=float, default=1.0)
    args = ap.parse_args()
    if os.path.exists(args.out):
        raise SystemExit(f"{args.out} exists, refusing to overwrite")
    fnodes, fquads = block_mesh(FLUID_VERTS, FLUID_BLOCKS, FLUID_ARCS, args.factor)
    snodes, squads = block_mesh(SOLID_VERTS, SOLID_BLOCKS, SOLID_ARCS, args.factor)
    os.makedirs(args.out)
    finfo = write_fluid(os.path.join(args.out, FLUID_MDPA + ".mdpa"), os.path.join(args.out, "force_faces.json"),
                        fnodes, fquads)
    sinfo = write_solid(os.path.join(args.out, SOLID_MDPA + ".mdpa"), snodes, squads,
                        node_offset=finfo["fluid_nodes"], elem_offset=finfo["fluid_hexes"], fluid_nodes2d=fnodes)
    vtk_steps = max(1, round(args.vtk_every / args.dt))
    with open(os.path.join(args.out, "ProjectParameters.json"), "w") as fo:
        json.dump(parameters(args, vtk_steps), fo, indent=4)
    write_materials(args.out)
    case = dict(vars(args), **finfo, **sinfo, generator="blob_case.py", ramp_s=RAMP, point_a=POINT_A,
                depth=DEPTH, mu=MU_F, E_s=E_S, nu_s=NU_S)
    with open(os.path.join(args.out, "case.json"), "w") as fo:
        json.dump(case, fo, indent=2)
    print(json.dumps(case))


if __name__ == "__main__":
    main()
