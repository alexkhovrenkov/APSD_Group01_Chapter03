#!/usr/bin/env python3
"""Geometric evaluation of arbitrary build orientations of APSD-STEPPE.

!! The results are a GEOMETRIC PREDICTION. They are not Slicer Lab output and
!! must not be reported as support filament consumption. They must also NOT be
!! given to the initial Mode I / Mode II AI sessions (experimental isolation).

Rotation convention (see geom_core docstring):
  right-handed, positive = counter-clockwise looking from +axis to origin;
  "extrinsic" (default): rotations about FIXED world axes in the listed order,
  R = R_n ... R_1 -> identical to clicking Slicer Lab's "Rotate 90°" buttons
  in that order; "intrinsic": about the body's current axes, R = R_1 ... R_n.
Placement: centred on the bed (bed_x/2, bed_y/2) and lowest point at Z = 0,
  like Slicer Lab's Ip().

Overhang mathematics:
  For a facet with outward unit normal n, the surface leans phi = asin(-n_z)
  from vertical (0 = wall, 90 = ceiling). Slicer Lab adds support where a layer
  contour extends beyond the previous layer's contour offset by h*tan(theta_s)
  (theta_s = 55° from vertical, team profile). A plane leaning phi steps out
  h*tan(phi) per layer, so it needs support iff phi > theta_s <=> n_z < -sin(theta_s)
  (= -0.8192). Facets whose max z < 0.05 mm rest on the bed (Slicer Lab's own
  overhang-display rule) and are counted as bed contact, never as overhang.
  Projected (horizontal) overhang area = A * |n_z|.
  Support-volume proxy = sum over overhang facets of A*|n_z| * (z_centroid - z_landing),
  where z_landing is found by casting a vertical ray downward to the first
  upward-facing facet (support on the model) or to the bed (z = 0).

Usage:
  python AI/scripts/analyze_orientations.py                       # all entries in config/orientations.json
  python AI/scripts/analyze_orientations.py --rot "x:90,y:90" --run-id TEST
  python AI/scripts/analyze_orientations.py --rot "y" --export-stl /tmp/out   # Slicer Lab clicks (+90 each)
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom_core as gc  # noqa: E402
import project as pj  # noqa: E402

SCRIPT_VERSION = "1.0.0"
BED_TOL_MM = 0.05
HEIGHT_BIN_MM = 5.0
WARNING = ("GEOMETRIC PREDICTION - not slicer output; not support filament consumption; "
           "do not share with initial AI sessions")


def load_surface_map(payload_dir):
    fmap = pj.read_csv(os.path.join(payload_dir, "facet_surface_map.csv"))
    groups = pj.read_csv(os.path.join(payload_dir, "surface_groups.csv"))
    if not fmap or not groups:
        return None, {}
    face_group = np.array([r["surface_id"] for r in fmap])
    labels = {g["surface_id"]: g["functional_labels"].split() for g in groups if g.get("functional_labels")}
    return face_group, labels


def load_symmetry_planes(payload_dir):
    p = os.path.join(payload_dir, "geometry_manifest.json")
    if not os.path.exists(p):
        return []
    man = json.load(open(p))
    return [s["normal"] for s in man.get("mirror_symmetry", []) if s.get("mirror_symmetric")]


def evaluate(tri0, R, prof, face_group=None, labels=None, com0=None):
    out = {"warning": WARNING}
    prof.require("layer_height_mm", "first_layer_height_mm")
    theta = pj.support_angle_from_vertical(prof)
    bed_xy = prof.build_volume_mm[:2] if prof.build_volume_mm else None
    tri = gc.place_on_bed(gc.rotate(tri0, R), bed_xy=bed_xy)
    b = gc.bbox(tri)
    out["rotation_matrix"] = np.round(R, 9).tolist()
    up = gc.up_vector_in_part_frame(R)
    out["part_frame_up_vector"] = np.round(up, 6).tolist()
    out["part_frame_down_vector"] = np.round(-up, 6).tolist()
    out["dims_mm"] = np.round(b["size"], 4).tolist()
    out["height_mm"] = round(float(b["size"][2]), 4)
    if prof.build_volume_mm:
        bv = np.asarray(prof.build_volume_mm, float)
        fits = bool(np.all(b["min"][:2] >= -1e-6) and b["max"][0] <= bv[0] + 1e-6 and
                    b["max"][1] <= bv[1] + 1e-6 and b["max"][2] <= bv[2] + 1e-6)
        out["build_envelope_mm"] = bv.tolist()
        out["fits_build_envelope"] = fits
    else:
        out["build_envelope_mm"] = None
        out["fits_build_envelope"] = "NOT VERIFIED (build volume unavailable in profile)"
    H, h, h1 = out["height_mm"], prof.layer_height_mm, prof.first_layer_height_mm
    out["layers_ceil_H_over_h"] = gc.layer_count_ceil(H, h)
    out["layers_slicerlab_scheme"] = len(gc.slicerlab_layer_heights(H, h1, h))

    cls = gc.classify_facets(tri, theta, bed_tol=BED_TOL_MM)
    n, a = cls["normals"], cls["areas"]
    bed, over, near = cls["bed"], cls["overhang"], cls["near_threshold"]
    out["support_angle_from_vertical_deg"] = theta
    out["overhang_nz_limit"] = round(-math.sin(math.radians(theta)), 5)
    out["bed_contact_rule"] = f"facet max z < {BED_TOL_MM} mm"
    out["bed_contact_facets"] = int(bed.sum())
    out["bed_contact_area_mm2"] = round(float(a[bed].sum()), 3)
    out["first_layer_section_area_mm2"] = round(gc.section_area(tri, h1 / 2), 3)
    out["first_layer_section_z_mm"] = h1 / 2
    pts = tri[bed].reshape(-1, 3)[:, :2] if bed.any() else tri.reshape(-1, 3)[tri.reshape(-1, 3)[:, 2] < BED_TOL_MM][:, :2]
    com = gc.center_of_mass(tri)
    out["center_of_mass_mm"] = np.round(com, 4).tolist()
    out["contact_polygon_area_mm2"] = round(gc.convex_hull_2d_area(pts), 3) if len(pts) else 0.0
    margin = gc.point_in_hull_margin(pts, com[:2]) if len(pts) >= 3 else float("nan")
    out["com_margin_to_contact_polygon_mm"] = None if not np.isfinite(margin) else round(margin, 3)
    if not np.isfinite(margin):
        out["bed_stability"] = "LINE/POINT CONTACT - relies on support/adhesion"
    else:
        out["bed_stability"] = "STABLE (COM inside contact polygon)" if margin > 0 else \
            "UNSTABLE (COM outside contact polygon) - relies on support/adhesion"
    if pts.size:
        out["contact_bbox_xy_mm"] = [np.round(pts.min(0), 3).tolist(), np.round(pts.max(0), 3).tolist()]

    proj = a * np.abs(np.nan_to_num(n[:, 2]))
    out["overhang_facets"] = int(over.sum())
    out["overhang_area_mm2"] = round(float(a[over].sum()), 3)
    out["overhang_projected_area_mm2"] = round(float(proj[over].sum()), 3)
    out["near_threshold_area_mm2"] = round(float(a[near].sum()), 3)
    cen = tri.mean(axis=1)
    idx = np.flatnonzero(over)
    land, land_facet = gc.first_hit_below(cen[idx], tri, return_index=True) if len(idx) else \
        (np.array([]), np.array([], dtype=int))
    on_bed = np.isnan(land)
    col = np.where(on_bed, cen[idx, 2], cen[idx, 2] - np.nan_to_num(land))
    out["support_volume_proxy_mm3"] = round(float((proj[idx] * col).sum()), 1)
    out["overhang_projected_area_landing_on_bed_mm2"] = round(float(proj[idx][on_bed].sum()), 3)
    out["overhang_projected_area_landing_on_model_mm2"] = round(float(proj[idx][~on_bed].sum()), 3)
    if len(idx):
        out["overhang_z_range_mm"] = [round(float(cen[idx, 2].min()), 3), round(float(cen[idx, 2].max()), 3)]
    bins = np.arange(0, max(H, HEIGHT_BIN_MM) + HEIGHT_BIN_MM, HEIGHT_BIN_MM)
    hist, _ = np.histogram(cen[idx, 2], bins=bins, weights=proj[idx])
    out["overhang_projected_area_by_height_mm2"] = {
        f"{bins[i]:.0f}-{bins[i + 1]:.0f}": round(float(v), 3) for i, v in enumerate(hist) if v > 0}

    if face_group is not None:
        def by_group(mask, weights):
            d = {}
            for g, w in zip(face_group[mask], weights[mask]):
                d[g] = d.get(g, 0.0) + float(w)
            return {k: round(v, 3) for k, v in sorted(d.items(), key=lambda kv: -kv[1]) if v > 0.01}
        out["overhang_area_by_surface_group_mm2"] = by_group(over, a)
        out["bed_contact_area_by_surface_group_mm2"] = by_group(bed, a)
        # landing surfaces of support columns that end on the model
        land_groups = {}
        for s_, f_ in zip(idx[~on_bed], land_facet[~on_bed]):
            g = face_group[f_]
            land_groups[g] = land_groups.get(g, 0.0) + float(proj[s_])
        out["support_landing_area_on_model_by_surface_group_mm2"] = {k: round(v, 3) for k, v in land_groups.items()}

        def fs(groupdict):
            d = {}
            for g, v in groupdict.items():
                for lab in labels.get(g, []):
                    d[lab] = round(d.get(lab, 0.0) + v, 3)
            return d
        out["functional_surfaces_needing_support_mm2"] = fs(out["overhang_area_by_surface_group_mm2"])
        out["functional_surfaces_in_bed_contact_mm2"] = fs(out["bed_contact_area_by_surface_group_mm2"])
        out["functional_surfaces_under_support_landing_mm2"] = fs(out["support_landing_area_on_model_by_surface_group_mm2"])
        try:
            out["functional_label_status"] = json.load(open(os.path.join(pj.PAYLOAD_DIR, "functional_surfaces.json"))).get(
                "status", "UNKNOWN") + " (functional_surfaces.json)"
        except (OSError, ValueError):
            out["functional_label_status"] = "UNKNOWN (functional_surfaces.json not readable)"
    else:
        out["functional_surface_evaluation"] = "NOT AVAILABLE (run analyze_surfaces.py first)"

    # rigid-transform invariants
    inv = {
        "triangle_count_preserved": bool(len(tri) == len(tri0)),
        "surface_area_rel_error": float(abs(a.sum() - gc.facet_areas(tri0).sum()) / gc.facet_areas(tri0).sum()),
        "volume_rel_error": float(abs(gc.signed_volume(tri) - gc.signed_volume(tri0)) / abs(gc.signed_volume(tri0))),
        "edge_length_max_abs_error_mm": float(np.abs(np.linalg.norm(tri - np.roll(tri, -1, 1), axis=2) -
                                                     np.linalg.norm(tri0 - np.roll(tri0, -1, 1), axis=2)).max()),
        "min_z_mm": float(b["min"][2]),
    }
    inv["ok"] = bool(inv["triangle_count_preserved"] and inv["surface_area_rel_error"] < 1e-9 and
                     inv["volume_rel_error"] < 1e-9 and inv["edge_length_max_abs_error_mm"] < 1e-6 and
                     abs(inv["min_z_mm"]) < 1e-9)
    out["rigid_transform_checks"] = inv
    return out, tri


def flag_duplicates(results, sym_planes):
    for i, ri in enumerate(results):
        ri["duplicate_of"] = []
        ri["mirror_equivalent_to"] = []
        for j, rj in enumerate(results[:i]):
            Ri, Rj = np.asarray(ri["rotation_matrix"]), np.asarray(rj["rotation_matrix"])
            if gc.yaw_equivalent(Ri, Rj):
                ri["duplicate_of"].append(rj["run_id"])
            elif gc.mirror_equivalent(Rj, Ri, sym_planes):
                ri["mirror_equivalent_to"].append(rj["run_id"])
        if ri["duplicate_of"]:
            ri["duplicate_status"] = ("GEOMETRICALLY EQUIVALENT to " + ", ".join(ri["duplicate_of"]) +
                                      " (same up-vector; differs at most by a rotation about build Z) - "
                                      "reference the existing run instead of claiming a new experiment")
        elif ri["mirror_equivalent_to"]:
            ri["duplicate_status"] = ("MIRROR-EQUIVALENT to " + ", ".join(ri["mirror_equivalent_to"]) +
                                      " (part verified mirror-symmetric; layer contours mirrored)")
        else:
            ri["duplicate_status"] = "UNIQUE"
    return results


def flat_row(r):
    keys = ["run_id", "source", "rotation", "convention", "slicer_lab_clicks", "dims_mm", "height_mm",
            "fits_build_envelope", "layers_ceil_H_over_h", "layers_slicerlab_scheme", "bed_contact_area_mm2",
            "first_layer_section_area_mm2", "contact_polygon_area_mm2", "com_margin_to_contact_polygon_mm",
            "bed_stability", "overhang_area_mm2", "overhang_projected_area_mm2", "near_threshold_area_mm2",
            "support_volume_proxy_mm3", "overhang_projected_area_landing_on_bed_mm2",
            "overhang_projected_area_landing_on_model_mm2", "overhang_z_range_mm",
            "functional_surfaces_needing_support_mm2", "functional_surfaces_in_bed_contact_mm2",
            "functional_surfaces_under_support_landing_mm2", "part_frame_down_vector", "duplicate_status"]
    row = {}
    for k in keys:
        v = r.get(k, "")
        row[k] = json.dumps(v) if isinstance(v, (list, dict)) else v
    row["rigid_transform_ok"] = r["rigid_transform_checks"]["ok"]
    row["note"] = WARNING
    return row


def run(entries, convention, stl_path=pj.MESH, out_dir=pj.ORIENT_DIR, export_dir=None, write=True):
    prof = pj.load_profile()
    stl = gc.read_stl(stl_path)
    tri0 = stl.triangles
    face_group, labels = load_surface_map(pj.PAYLOAD_DIR)
    sym = load_symmetry_planes(pj.PAYLOAD_DIR)
    results, skipped = [], []
    for e in entries:
        if e.get("rotation") is None:
            skipped.append({"run_id": e["run_id"], "status": e.get("status", "PENDING")})
            continue
        seq = [(ax, float(d)) for ax, d in e["rotation"]]
        conv = e.get("convention", convention)
        R = gc.compose_rotation(seq, conv)
        res, tri = evaluate(tri0, R, prof, face_group, labels)
        res = {"run_id": e["run_id"], "source": e.get("source", ""),
               "rotation": [[ax, d] for ax, d in seq], "convention": conv,
               "slicer_lab_clicks": e.get("slicer_lab_clicks", ""), **res}
        if export_dir:
            os.makedirs(export_dir, exist_ok=True)
            p = os.path.join(export_dir, f"validated_{e['run_id']}.stl")
            gc.write_binary_stl(p, tri, f"APSD-STEPPE {e['run_id']} rot={seq} {conv} src_sha256={gc.sha256_file(stl_path)[:16]}")
            res["exported_stl"] = p
        results.append(res)
    flag_duplicates(results, sym)
    meta = {"generated_by": f"AI/scripts/analyze_orientations.py v{SCRIPT_VERSION}", "warning": WARNING,
            "mesh": pj.rel(stl_path) if stl_path.startswith(pj.REPO) else stl_path,
            "mesh_sha256": gc.sha256_file(stl_path), "profile": prof.as_dict(),
            "mirror_symmetry_planes_used": sym, "skipped_pending": skipped, "bed_contact_tol_mm": BED_TOL_MM,
            "height_bin_mm": HEIGHT_BIN_MM}
    if write:
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "orientation_metrics.json"), "w") as fh:
            json.dump({"meta": meta, "results": results}, fh, indent=2, default=float)
            fh.write("\n")
        pj.write_csv(os.path.join(out_dir, "orientation_metrics.csv"), [flat_row(r) for r in results])
        hist_rows = []
        for r in results:
            for band, v in r["overhang_projected_area_by_height_mm2"].items():
                hist_rows.append({"run_id": r["run_id"], "z_band_mm": band, "overhang_projected_area_mm2": v})
        pj.write_csv(os.path.join(out_dir, "overhang_height_distribution.csv"), hist_rows,
                     ["run_id", "z_band_mm", "overhang_projected_area_mm2"])
    return meta, results


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=os.path.join(pj.CONFIG_DIR, "orientations.json"))
    ap.add_argument("--rot", help="ad-hoc rotation, e.g. 'x:90,y:-90' or Slicer Lab clicks 'x,y'")
    ap.add_argument("--convention", choices=["extrinsic", "intrinsic"], default=None)
    ap.add_argument("--run-id", default="ADHOC")
    ap.add_argument("--stl", default=pj.MESH)
    ap.add_argument("--out", default=pj.ORIENT_DIR)
    ap.add_argument("--export-stl", metavar="DIR", help="write rotated+placed STL(s) to DIR")
    a = ap.parse_args(argv)
    cfg = json.load(open(a.config))
    conv = a.convention or cfg.get("convention", "extrinsic")
    if a.rot is not None:
        entries = [*cfg["orientations"], {"run_id": a.run_id, "source": "ad-hoc",
                                          "rotation": [list(x) for x in gc.parse_rotation_string(a.rot)]}]
        write = False
    else:
        entries, write = cfg["orientations"], True
    meta, results = run(entries, conv, a.stl, a.out, a.export_stl, write)
    print(WARNING)
    for r in results:
        if a.rot is not None and r["run_id"] != a.run_id:
            continue
        print(f"{r['run_id']:6s} rot={r['rotation']} dims={r['dims_mm']} layers={r['layers_slicerlab_scheme']} "
              f"fits={r['fits_build_envelope']}")
        print(f"       bed contact {r['bed_contact_area_mm2']} mm2 (1st-layer section {r['first_layer_section_area_mm2']}), "
              f"{r['bed_stability']}")
        print(f"       overhang {r['overhang_area_mm2']} mm2 (projected {r['overhang_projected_area_mm2']}), "
              f"support-volume proxy {r['support_volume_proxy_mm3']} mm3, FS needing support "
              f"{r.get('functional_surfaces_needing_support_mm2')}")
        print(f"       {r['duplicate_status']}  rigid-transform ok={r['rigid_transform_checks']['ok']}")
        if r.get("exported_stl"):
            print("       exported:", r["exported_stl"])
    for s in meta["skipped_pending"]:
        print(f"{s['run_id']:6s} {s['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
