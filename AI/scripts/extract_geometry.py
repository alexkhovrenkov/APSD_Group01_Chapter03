#!/usr/bin/env python3
"""Mode II step 1: read and validate the APSD-STEPPE STL and export facet-level data.

The original mesh is opened read-only; it is never repaired, rescaled or
rewritten. Outputs (all deterministic for a given STL):

  AI/geometry_payload/mesh_validation.json   validation + global measurements
  AI/geometry_payload/facets.csv             one row per facet (stable ID = file order)
  AI/geometry_payload/vertices.csv           welded vertex table (exact float32 matches)

Usage:
  python AI/scripts/extract_geometry.py [--stl Mesh/validated.stl] [--out AI/geometry_payload]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom_core as gc  # noqa: E402
import project as pj  # noqa: E402

SCRIPT_VERSION = "1.0.0"

# Dimensions read from the drawings (human-readable sources, NOT from the STL).
DRAWING_REFERENCE = {
    "source_team_drawing": "CAD/STEPPE_drawing.pdf",
    "source_reference_drawing": "Exercise book Ch.3 'Source materials and reference drawings' (not in repo)",
    "overall_axial_length_mm": 50.0,
    "flange_outer_arc_radius_mm": 25.0,
    "flange_height_team_drawing_mm": 75.00,
    "flange_height_reference_drawing_mm": 75.83,
    "stem_diameter_mm": 19.9,
}


def units_verification(b_size, mesh_report_row):
    size_sorted = sorted(float(x) for x in b_size)
    expected = sorted([DRAWING_REFERENCE["overall_axial_length_mm"],
                       2 * DRAWING_REFERENCE["flange_outer_arc_radius_mm"],
                       DRAWING_REFERENCE["flange_height_team_drawing_mm"]])
    ratio = [s / e for s, e in zip(size_sorted, expected)]
    consistent_mm = all(abs(r - 1) < 0.02 for r in ratio)
    return {
        "assumed_unit": "mm",
        "stl_encodes_units": False,
        "status": "CONSISTENT_WITH_MM" if consistent_mm else "INCONSISTENT - HUMAN CHECK REQUIRED",
        "evidence": [
            {"source": "bounding box vs drawing dimensions (50 axial, 2xR25 = 50, 75.00 height)",
             "sorted_bbox_mm": [round(s, 4) for s in size_sorted],
             "sorted_drawing_mm": expected, "ratios": [round(r, 5) for r in ratio],
             "note": "an inch export would give ratios ~0.039 or ~25.4, m would give ~0.001/1000"},
            {"source": "Mesh/mesh_report.csv", "units_column": (mesh_report_row or {}).get("units")},
            {"source": "Slicing/profile.csv (Positioning/Scale)",
             "note": "team recorded 'Scale 100 %, verified 50.0 x 50.0 x 75.0 mm; 46.69 cm3'"},
            {"source": "Slicing/screenshots/H1/H1_1_prepare.png",
             "note": "Slicer Lab shows Size 75.0 x 50.0 x 50.0 mm, Volume 46.69 cm3 at Scale 100 %"},
        ],
        "known_inconsistencies": [
            "CAD/STEPPE_drawing.pdf title block reads 'DIMENSIONS ARE IN INCHES' (Onshape template text) "
            "while all dimension values are millimetre-scale; CAD/assembly_3parts.pdf states millimetres.",
            "Flange height: team drawing and STL = 75.00 mm, instructor reference drawing = 75.83 mm "
            "(Part A dimensional question; not modified here).",
        ],
    }


def compare_with_mesh_report(meas, row):
    if not row:
        return {"status": "NOT AVAILABLE"}
    checks = []

    def chk(name, ours, theirs, tol):
        try:
            t = float(theirs)
        except (TypeError, ValueError):
            t = str(theirs).strip().lower() == "true" if isinstance(ours, bool) else theirs
        ok = (ours == t) if isinstance(ours, bool) or not isinstance(t, float) else abs(float(ours) - t) <= tol
        checks.append({"field": name, "this_script": ours, "mesh_report_csv": theirs, "match": bool(ok)})

    chk("triangles", meas["triangle_count"], row.get("triangles"), 0)
    chk("unique_vertices", meas["vertex_count_welded"], row.get("unique_vertices"), 0)
    chk("bbox_x_mm", round(meas["bbox"]["size"][0], 3), row.get("bbox_x_mm"), 0.002)
    chk("bbox_y_mm", round(meas["bbox"]["size"][1], 3), row.get("bbox_y_mm"), 0.002)
    chk("bbox_z_mm", round(meas["bbox"]["size"][2], 3), row.get("bbox_z_mm"), 0.002)
    chk("volume_mm3", round(meas["volume_mm3"], 2), row.get("volume_mm3"), 0.02)
    chk("surface_area_mm2", round(meas["surface_area_mm2"], 2), row.get("surface_area_mm2"), 0.02)
    chk("watertight", meas["watertight"], row.get("watertight"), 0)
    chk("file_size_bytes", meas["file_size_bytes"], row.get("file_size_bytes"), 0)
    return {"status": "ALL MATCH" if all(c["match"] for c in checks) else "MISMATCH", "checks": checks}


def extract(stl_path: str):
    stl = gc.read_stl(stl_path)
    tri = stl.triangles
    n = gc.facet_normals(tri)
    a = gc.facet_areas(tri)
    c = gc.facet_centroids(tri)
    degenerate = a <= gc.DEGENERATE_AREA_MM2
    verts, faces = gc.weld(tri)
    repeated_idx = (faces[:, 0] == faces[:, 1]) | (faces[:, 1] == faces[:, 2]) | (faces[:, 0] == faces[:, 2])
    er = gc.edge_report(faces)
    adj = gc.face_adjacency(faces)
    comp = gc.connected_components(len(faces), adj)
    n_comp = int(comp.max() + 1) if len(comp) else 0
    vol = gc.signed_volume(tri)
    com = gc.center_of_mass(tri) if er["watertight"] else np.full(3, np.nan)
    b = gc.bbox(tri)
    stored = stl.stored_normals
    stored_len = np.linalg.norm(stored, axis=1)
    agree = np.einsum("ij,ij->i", np.nan_to_num(n), stored / np.where(stored_len > 0, stored_len, 1)[:, None])
    edge_len = np.linalg.norm(tri - np.roll(tri, -1, axis=1), axis=2)

    meas = {
        "source_file": pj.rel(stl_path) if stl_path.startswith(pj.REPO) else stl_path,
        "sha256": gc.sha256_file(stl_path),
        "last_git_commit_touching_file": pj.last_commit_for(stl_path),
        "stl_format": stl.fmt,
        "stl_header": stl.header,
        "file_size_bytes": stl.file_size,
        "declared_triangle_count": stl.declared_count,
        "triangle_count": int(len(tri)),
        "vertex_count_unwelded": int(len(tri) * 3),
        "vertex_count_welded": int(len(verts)),
        "welding_rule": "exact float32 coordinate equality (no tolerance merge)",
        "surface_area_mm2": float(a.sum()),
        "volume_mm3": vol,
        "volume_valid": bool(er["watertight"] and er["winding_consistent"] and vol > 0),
        "center_of_mass_mm": com.tolist(),
        "center_of_mass_valid": bool(er["watertight"] and vol > 0),
        "bbox": {k: v.tolist() for k, v in b.items()},
        "watertight": er["watertight"],
        "winding_consistent": er["winding_consistent"],
        "edges": er,
        "connected_components": n_comp,
        "component_facet_counts": np.bincount(comp).tolist() if n_comp else [],
        "euler_number": int(len(verts) - er["edges"] + len(faces)),
        "outward_normals": bool(vol > 0 and er["winding_consistent"]),
        "degenerate_facets_zero_area": int(degenerate.sum()),
        "facets_with_repeated_vertex_index": int(repeated_idx.sum()),
        "facet_area_mm2": {"min": float(a.min()), "max": float(a.max()), "mean": float(a.mean())},
        "edge_length_mm": {"min": float(edge_len.min()), "max": float(edge_len.max()),
                           "mean": float(edge_len.mean())},
        "stored_normals": {
            "zero_length": int((stored_len == 0).sum()),
            "agree_with_winding_dot_gt_0.99": int((agree > 0.99).sum()),
            "opposite_to_winding_dot_lt_-0.99": int((agree < -0.99).sum()),
            "note": "geometry uses normals recomputed from vertex winding; stored normals are only compared",
        },
        "normal_unit_length_max_error": float(np.nanmax(np.abs(np.linalg.norm(n, axis=1) - 1))),
    }
    meas["genus"] = int((2 * n_comp - meas["euler_number"]) // 2) if er["watertight"] else None
    facets = {"normals": n, "areas": a, "centroids": c, "faces": faces, "degenerate": degenerate,
              "component": comp, "stored": stored}
    return stl, verts, facets, meas


def write_outputs(out_dir, stl, verts, facets, meas, mesh_report_row):
    os.makedirs(out_dir, exist_ok=True)
    tri = stl.triangles
    rows = []
    n, a, c, f = facets["normals"], facets["areas"], facets["centroids"], facets["faces"]
    for i in range(len(tri)):
        rows.append({
            "facet_id": f"F{i:05d}",
            "v0_id": int(f[i, 0]), "v1_id": int(f[i, 1]), "v2_id": int(f[i, 2]),
            **{f"v{k}{ax}": f"{tri[i, k, j]:.6f}" for k in range(3) for j, ax in enumerate("xyz")},
            "nx": f"{n[i, 0]:.6f}", "ny": f"{n[i, 1]:.6f}", "nz": f"{n[i, 2]:.6f}",
            "stored_nx": f"{facets['stored'][i, 0]:.6f}", "stored_ny": f"{facets['stored'][i, 1]:.6f}",
            "stored_nz": f"{facets['stored'][i, 2]:.6f}",
            "area_mm2": f"{a[i]:.6f}",
            "cx": f"{c[i, 0]:.6f}", "cy": f"{c[i, 1]:.6f}", "cz": f"{c[i, 2]:.6f}",
            "degenerate": int(facets["degenerate"][i]),
            "component": int(facets["component"][i]),
        })
    pj.write_csv(os.path.join(out_dir, "facets.csv"), rows)
    pj.write_csv(os.path.join(out_dir, "vertices.csv"),
                 [{"vertex_id": i, "x": f"{v[0]:.6f}", "y": f"{v[1]:.6f}", "z": f"{v[2]:.6f}"}
                  for i, v in enumerate(verts)])
    report = {
        "generated_by": f"AI/scripts/extract_geometry.py v{SCRIPT_VERSION}",
        "units": "mm",
        "units_verification": units_verification(meas["bbox"]["size"], mesh_report_row),
        "coordinate_system": {
            "frame": "STL export frame (Onshape, Z-up export), right-handed",
            "note": "no rotation or translation applied; facet IDs F00000.. follow STL file order",
        },
        "measurements": meas,
        "crosscheck_mesh_report_csv": compare_with_mesh_report(meas, mesh_report_row),
        "drawing_reference_dimensions": DRAWING_REFERENCE,
        "uncertainties": [
            "STL stores planar triangles only: cylinders, fillets and holes are polygonal approximations "
            "(chord error of the O19.9 section recorded in Mesh/mesh_report.csv).",
            "STL encodes no units, tolerances, material, surface finish or design intent; units verified "
            "externally (units_verification).",
            "Feature semantics (which surface mates with which part) are not in the STL; functional labels are "
            "human annotations (AI/geometry_payload/functional_surfaces.json).",
            "Overall flange height in the mesh (75.00 mm) differs from the instructor reference drawing "
            "(75.83 mm); to be resolved at gate G1.",
        ],
        "outputs": {"facets_csv": "AI/geometry_payload/facets.csv",
                    "vertices_csv": "AI/geometry_payload/vertices.csv"},
    }
    with open(os.path.join(out_dir, "mesh_validation.json"), "w") as fh:
        json.dump(report, fh, indent=2, sort_keys=False, default=float)
        fh.write("\n")
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stl", default=pj.MESH)
    ap.add_argument("--out", default=pj.PAYLOAD_DIR)
    args = ap.parse_args(argv)
    sha_before = gc.sha256_file(args.stl)
    stl, verts, facets, meas = extract(args.stl)
    row = next((r for r in pj.read_csv(pj.MESH_REPORT) if r.get("file") == os.path.basename(args.stl)), None)
    rep = write_outputs(args.out, stl, verts, facets, meas, row)
    assert gc.sha256_file(args.stl) == sha_before, "source STL changed during extraction"
    m = rep["measurements"]
    print(f"{m['source_file']}  sha256={m['sha256'][:16]}…  {m['stl_format']}  {m['file_size_bytes']} B")
    print(f"triangles={m['triangle_count']} welded vertices={m['vertex_count_welded']} "
          f"components={m['connected_components']} watertight={m['watertight']} "
          f"winding_consistent={m['winding_consistent']} degenerate={m['degenerate_facets_zero_area']}")
    print("bbox size mm:", [round(x, 4) for x in m["bbox"]["size"]],
          " volume mm3: %.2f  area mm2: %.2f" % (m["volume_mm3"], m["surface_area_mm2"]))
    print("centre of mass mm:", [round(x, 4) for x in m["center_of_mass_mm"]])
    print("units:", rep["units_verification"]["status"],
          "| mesh_report.csv cross-check:", rep["crosscheck_mesh_report_csv"]["status"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
