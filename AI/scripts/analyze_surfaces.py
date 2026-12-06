#!/usr/bin/env python3
"""Mode II step 2: surface segmentation, feature inference and the AI payload.

Automatically extracted (from Mesh/validated.stl only):
  * planar groups  - connected facets within PLANE_ANGLE_TOL of a seed normal
                     and PLANE_DIST_TOL of the seed plane (region growing,
                     seeds taken in decreasing facet area -> deterministic)
  * cylinders      - connected non-planar facets whose normals are
                     perpendicular to a candidate axis, with a least-squares
                     circle fit (radius, residual); convex = boss/stem,
                     concave = hole
  * cones          - normals at a constant angle to an axis (chamfers)
  * CURVED_OTHER   - smooth regions that fit none of the above (fillets/blends);
                     reported as UNKNOWN feature type
  * candidate bed-contact planes - planes of the mesh's convex hull (a rigid
                     part can only rest on a supporting plane), with contact
                     area, support polygon and centre-of-mass stability margin
  * downward-facing regions in the EXPORT frame (no orientation implied)
  * mirror-symmetry test about the bbox mid-planes

Human annotations (AI/geometry_payload/functional_surfaces.json) are matched to
the extracted groups by geometric selectors and kept separate from measurements.

Outputs:
  AI/geometry_payload/surface_groups.csv
  AI/geometry_payload/facet_surface_map.csv
  AI/geometry_payload/geometry_manifest.json   full manifest
  AI/geometry_payload/mode_II_input.json       compact payload for the Mode II AI session

Usage: python AI/scripts/analyze_surfaces.py [--stl Mesh/validated.stl]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from collections import deque

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom_core as gc  # noqa: E402
import project as pj  # noqa: E402
import extract_geometry as eg  # noqa: E402

SCRIPT_VERSION = "1.0.0"
PARAMS = {
    "plane_angle_tol_deg": 0.5,
    "plane_dist_tol_mm": 0.01,
    "min_plane_area_mm2": 20.0,
    "smooth_edge_max_deg": 30.0,
    "cylinder_normal_tol_deg": 1.0,
    "cylinder_max_residual_mm": 0.03,
    "cylinder_min_facets": 8,
    "cylinder_min_span_deg": 20.0,
    "cone_max_residual": 0.01,
    "hull_plane_merge_deg": 0.5,
    "contact_tol_mm": 0.05,
    "min_planar_contact_mm2": 5.0,
    "symmetry_samples": 200000,
    "symmetry_test_points": 4000,
    "symmetry_p99_max_mm": 0.30,
    "symmetry_max_mm": 0.50,
}


# --------------------------------------------------------------------------
def neighbours(n_faces, adj):
    nb = [[] for _ in range(n_faces)]
    for a, b in adj:
        nb[a].append(b)
        nb[b].append(a)
    return nb


def planar_groups(tri, normals, areas, nb):
    n_f = len(tri)
    cos_tol = math.cos(math.radians(PARAMS["plane_angle_tol_deg"]))
    gid = np.full(n_f, -1)
    order = np.lexsort((np.arange(n_f), -areas))
    groups = []
    for seed in order:
        if gid[seed] >= 0:
            continue
        ns = normals[seed]
        if not np.isfinite(ns).all():
            gid[seed] = len(groups)
            groups.append([seed])
            continue
        d0 = float(ns @ tri[seed, 0])
        members = [seed]
        gid[seed] = len(groups)
        q = deque([seed])
        while q:
            f = q.popleft()
            for g in nb[f]:
                if gid[g] >= 0 or not np.isfinite(normals[g]).all():
                    continue
                if normals[g] @ ns < cos_tol:
                    continue
                if np.abs(tri[g] @ ns - d0).max() > PARAMS["plane_dist_tol_mm"]:
                    continue
                gid[g] = len(groups)
                members.append(g)
                q.append(g)
        groups.append(members)
    return gid, groups


def fit_circle_2d(xy):
    A = np.c_[2 * xy, np.ones(len(xy))]
    b = (xy ** 2).sum(1)
    c, *_ = np.linalg.lstsq(A, b, rcond=None)
    cx, cy = c[0], c[1]
    r = math.sqrt(max(c[2] + cx ** 2 + cy ** 2, 0))
    res = np.abs(np.hypot(xy[:, 0] - cx, xy[:, 1] - cy) - r)
    return cx, cy, r, float(res.max())


def basis_perp(a):
    a = a / np.linalg.norm(a)
    t = np.array([1.0, 0, 0]) if abs(a[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(a, t)
    u /= np.linalg.norm(u)
    v = np.cross(a, u)
    return u, v


def components(faces_idx, nb, allowed, smooth_ok):
    """Connected components of `faces_idx` through neighbours in `allowed`
    joined by smooth edges."""
    seen = set()
    out = []
    allowed = set(allowed)
    for f in faces_idx:
        if f in seen:
            continue
        comp = [f]
        seen.add(f)
        q = deque([f])
        while q:
            x = q.popleft()
            for y in nb[x]:
                if y in allowed and y not in seen and smooth_ok(x, y):
                    seen.add(y)
                    comp.append(y)
                    q.append(y)
        out.append(sorted(comp))
    return out


def segment(tri, faces, normals, areas, nb):
    gid, pgroups = planar_groups(tri, normals, areas, nb)
    garea = np.array([areas[g].sum() for g in pgroups])
    is_plane_group = garea >= PARAMS["min_plane_area_mm2"]
    plane_face = is_plane_group[gid]
    cos_smooth = math.cos(math.radians(PARAMS["smooth_edge_max_deg"]))

    def smooth(x, y):
        return normals[x] @ normals[y] >= cos_smooth

    curved = np.flatnonzero(~plane_face)
    # candidate axes: principal axes + dominant axis of every smooth curved region
    regions = components(list(curved), nb, curved, smooth)
    cand_axes = [np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])]
    for reg in regions:
        if len(reg) < 6:
            continue
        N = normals[reg] * np.sqrt(areas[reg])[:, None]
        w, V = np.linalg.eigh(N.T @ N)
        a = V[:, 0]
        if w[0] / w.sum() < 1e-3 and all(abs(a @ c) < math.cos(math.radians(1)) for c in cand_axes):
            cand_axes.append(a / np.linalg.norm(a))
    sin_tol = math.sin(math.radians(PARAMS["cylinder_normal_tol_deg"]))
    assigned = np.zeros(len(tri), bool)
    assigned[plane_face] = True
    features = []
    # cylinders
    for a in cand_axes:
        sel = [f for f in curved if not assigned[f] and abs(normals[f] @ a) < sin_tol]
        for comp in components(sel, nb, sel, smooth):
            if len(comp) < 4:
                continue
            u, v = basis_perp(a)
            pts = tri[comp].reshape(-1, 3)
            xy = np.c_[pts @ u, pts @ v]
            cx, cy, r, res = fit_circle_2d(xy)
            if res > PARAMS["cylinder_max_residual_mm"] or r <= 0:
                continue
            ang_all = np.degrees(np.arctan2(xy[:, 1] - cy, xy[:, 0] - cx))
            if len(comp) < PARAMS["cylinder_min_facets"] or angular_span(ang_all) < PARAMS["cylinder_min_span_deg"]:
                continue
            centre = cx * u + cy * v
            cen = tri[comp].mean(axis=1)
            radial = cen - np.outer(cen @ a, a) - centre
            radial /= np.linalg.norm(radial, axis=1)[:, None]
            outward = float(np.mean(np.einsum("ij,ij->i", normals[comp], radial)))
            ang = np.degrees(np.arctan2(xy[:, 1] - cy, xy[:, 0] - cx))
            span = angular_span(ang)
            t = pts @ a
            features.append({"kind": "CYLINDER_CONVEX" if outward > 0 else "CYLINDER_CONCAVE",
                             "faces": comp, "axis": a, "axis_point": centre, "radius": r,
                             "residual": res, "axial_range": (float(t.min()), float(t.max())),
                             "angular_span_deg": span})
            assigned[comp] = True
    # cones
    for a in cand_axes:
        sel = [f for f in curved if not assigned[f]]
        for comp in components(sel, nb, sel, smooth):
            if len(comp) < PARAMS["cylinder_min_facets"]:
                continue
            c = normals[comp] @ a
            if np.ptp(c) < PARAMS["cone_max_residual"] and 0.05 < abs(c.mean()) < 0.995:
                pts = tri[comp].reshape(-1, 3)
                t = pts @ a
                features.append({"kind": "CONE", "faces": comp, "axis": a,
                                 "half_angle_deg": float(math.degrees(math.asin(min(1, abs(c.mean()))))),
                                 "axial_range": (float(t.min()), float(t.max()))})
                assigned[comp] = True
    features = merge_coaxial(features, tri)
    rest = [f for f in curved if not assigned[f]]
    for comp in components(rest, nb, rest, smooth):
        features.append({"kind": "CURVED_OTHER", "faces": comp})
    for g, members in enumerate(pgroups):
        if is_plane_group[g]:
            features.append({"kind": "PLANE", "faces": sorted(members)})
    return features


def merge_coaxial(features, tri):
    """Merge pieces of one cylinder (parallel axis, same radius, coincident axis
    line) or one cone (parallel axis, same half-angle, same apex) that were
    split by intersecting features or tessellation seams."""
    merged = []
    for f in features:
        for g in merged:
            if g["kind"] != f["kind"] or abs(abs(g["axis"] @ f["axis"]) - 1) > 1e-6:
                continue
            if f["kind"].startswith("CYLINDER"):
                if abs(g["radius"] - f["radius"]) > 0.02:
                    continue
                d = f["axis_point"] - g["axis_point"]
                d = d - (d @ g["axis"]) * g["axis"]
                if np.linalg.norm(d) > 0.05:
                    continue
            elif f["kind"] == "CONE":
                if abs(g["half_angle_deg"] - f["half_angle_deg"]) > 0.2:
                    continue
                if not (g["axial_range"][0] - 0.05 <= f["axial_range"][1] and
                        f["axial_range"][0] - 0.05 <= g["axial_range"][1]):
                    continue
                if abs(g["axial_range"][0] - f["axial_range"][0]) > 0.05 or \
                        abs(g["axial_range"][1] - f["axial_range"][1]) > 0.05:
                    continue
            g["faces"] = sorted(g["faces"] + f["faces"])
            g["pieces"] = g.get("pieces", 1) + 1
            g["axial_range"] = (min(g["axial_range"][0], f["axial_range"][0]),
                                max(g["axial_range"][1], f["axial_range"][1]))
            if "residual" in g:
                g["residual"] = max(g["residual"], f["residual"])
            break
        else:
            merged.append(dict(f))
    for g in merged:  # recompute angular span of merged cylinders
        if g["kind"].startswith("CYLINDER") and g.get("pieces", 1) > 1:
            u, v = basis_perp(g["axis"])
            pts = tri[g["faces"]].reshape(-1, 3) - g["axis_point"]
            g["angular_span_deg"] = angular_span(np.degrees(np.arctan2(pts @ v, pts @ u)))
    return merged


def angular_span(deg):
    a = np.sort(np.mod(deg, 360))
    gaps = np.diff(np.r_[a, a[0] + 360])
    return float(360 - gaps.max())


def describe(features, tri, normals, areas):
    kind_order = {"PLANE": 0, "CYLINDER_CONVEX": 1, "CYLINDER_CONCAVE": 2, "CONE": 3, "CURVED_OTHER": 4}
    for f in features:
        idx = f["faces"]
        A = areas[idx]
        f["area"] = float(A.sum())
        f["centroid"] = (tri[idx].mean(axis=1) * A[:, None]).sum(0) / max(A.sum(), 1e-12)
        p = tri[idx].reshape(-1, 3)
        f["bbox_min"], f["bbox_max"] = p.min(0), p.max(0)
        mn = (normals[idx] * A[:, None]).sum(0)
        f["mean_normal"] = mn / (np.linalg.norm(mn) or 1)
        if f["kind"] == "PLANE":
            n = f["mean_normal"]
            f["plane_offset"] = float(np.mean(p @ n))
            f["flatness"] = float(np.ptp(p @ n))
    features.sort(key=lambda f: (kind_order[f["kind"]], -round(f["area"], 6), tuple(np.round(f["centroid"], 4))))
    for i, f in enumerate(features, 1):
        f["id"] = f"S{i:03d}"
    return features


def axis_name(a):
    a = np.asarray(a)
    for i, nm in enumerate("xyz"):
        if abs(abs(a[i]) - 1) < 1e-6:
            return nm
    return "oblique"


# --------------------------------------------------------------------------
def hull_contacts(verts, faces, normals, areas, face_group, com, groups_by_id):
    plane_ids = {g for g, f in groups_by_id.items() if f["kind"] == "PLANE"}
    from scipy.spatial import ConvexHull
    h = ConvexHull(verts)
    eq = h.equations  # outward n, offset: n.x + d <= 0 inside
    cos_m = math.cos(math.radians(PARAMS["hull_plane_merge_deg"]))
    planes = []
    for e in eq:
        n, d = e[:3], e[3]
        for P in planes:
            if P["n"] @ n > cos_m and abs(P["d"] - d) < PARAMS["contact_tol_mm"]:
                break
        else:
            planes.append({"n": n / np.linalg.norm(n), "d": d})
    tol = PARAMS["contact_tol_mm"]
    out = []
    for P in planes:
        n, d = P["n"], P["d"]
        dist = verts @ n + d
        cv = np.flatnonzero(np.abs(dist) <= tol)
        fmask = np.all(np.abs(dist[faces]) <= tol, axis=1) & (normals @ n > math.cos(math.radians(PARAMS["hull_plane_merge_deg"])))
        fidx = np.flatnonzero(fmask)
        plane_fidx = [f for f in fidx if face_group[f] in plane_ids]
        contact_area = float(areas[plane_fidx].sum()) if plane_fidx else 0.0
        curved_contact_area = float(areas[fidx].sum()) - contact_area
        u, v = basis_perp(n)
        pts2 = np.c_[verts[cv] @ u, verts[cv] @ v]
        poly_area = gc.convex_hull_2d_area(pts2)
        margin = gc.point_in_hull_margin(pts2, np.array([com @ u, com @ v]))
        touched = sorted({face_group[f] for f in np.flatnonzero(np.any(np.abs(dist[faces]) <= tol, axis=1))
                          if face_group[f] is not None})
        if contact_area >= PARAMS["min_planar_contact_mm2"]:
            ctype = "PLANAR"
        elif curved_contact_area > 0:
            ctype = "CURVED_SURFACE_LINE_CONTACT"
        elif poly_area >= 1.0:
            ctype = "EDGE_OR_POINT_MULTI"
        else:
            ctype = "LINE_OR_POINT"
        out.append({"normal": n, "contact_area": contact_area, "support_polygon_area": poly_area,
                    "com_margin": margin, "type": ctype, "touched": touched,
                    "planar_groups": sorted({face_group[f] for f in plane_fidx})})
    return out


def summarise_contacts(contacts, groups_by_id):
    planar = [c for c in contacts if c["type"] == "PLANAR"]
    planar.sort(key=lambda c: -c["contact_area"])
    fam = {}
    for c in contacts:
        if c["type"] == "PLANAR":
            continue
        key = (c["type"], tuple(c["touched"]))
        fam.setdefault(key, []).append(c)
    fams = []
    for (t, touched), cs in fam.items():
        poly = [c["support_polygon_area"] for c in cs]
        marg = [c["com_margin"] for c in cs if np.isfinite(c["com_margin"])]
        fams.append({"type": t, "touched": list(touched), "count": len(cs),
                     "normals": [c["normal"] for c in cs],
                     "max_support_polygon_area": max(poly), "max_com_margin": max(marg) if marg else float("nan")})
    fams.sort(key=lambda f: (-f["max_support_polygon_area"], -f["count"]))
    return planar, fams


def symmetry(tri, b):
    pts = gc.area_weighted_sample(tri, PARAMS["symmetry_samples"], seed=1)
    test = gc.area_weighted_sample(tri, PARAMS["symmetry_test_points"], seed=2)
    from scipy.spatial import cKDTree
    tree = cKDTree(pts)
    mid = (np.asarray(b["min"]) + np.asarray(b["max"])) / 2
    res = []
    for i, nm in enumerate("xyz"):
        q = test.copy()
        q[:, i] = 2 * mid[i] - q[:, i]
        d, _ = tree.query(q)
        sym = bool(np.percentile(d, 99) <= PARAMS["symmetry_p99_max_mm"] and d.max() <= PARAMS["symmetry_max_mm"])
        res.append({"plane": f"{nm} = {mid[i]:.4f}", "normal": [float(i == 0), float(i == 1), float(i == 2)],
                    "nn_distance_p99_mm": round(float(np.percentile(d, 99)), 4),
                    "nn_distance_max_mm": round(float(d.max()), 4), "mirror_symmetric": sym})
    return res


def match_labels(features, labels_doc):
    out = []
    for L in labels_doc.get("labels", []):
        s = L.get("selector", {})
        hits = []
        for f in features:
            if f["kind"] != s.get("kind"):
                continue
            if f["kind"].startswith("CYLINDER"):
                if s.get("axis", "any") != "any" and axis_name(f["axis"]) != s["axis"]:
                    continue
                if abs(2 * f["radius"] - s["diameter_mm"]) > s.get("tol_mm", 0.3):
                    continue
                ao = s.get("axis_passes_through")
                if ao:
                    p = np.array([ao.get("x", 0.0), ao.get("y", 0.0), ao.get("z", 0.0)])
                    d = p - f["axis_point"]
                    d = d - (d @ f["axis"]) * f["axis"]
                    if np.linalg.norm(d) > ao.get("tol_mm", 0.2):
                        continue
            elif f["kind"] == "PLANE":
                if f["mean_normal"] @ np.asarray(s["normal"], float) < 0.9999:
                    continue
                pc = s.get("point_coordinate")
                if pc and abs(f["centroid"]["xyz".index(pc["axis"])] - pc["value"]) > pc.get("tol_mm", 0.1):
                    continue
            hits.append(f["id"])
        out.append({"label": L["label"], "name": L["name"], "criticality": L.get("criticality"),
                    "role": L.get("role"), "matched_surface_groups": hits,
                    "match_status": "MATCHED" if hits else "NOT FOUND - HUMAN VERIFICATION REQUIRED",
                    "label_source": "human annotation (functional_surfaces.json)",
                    "label_status": labels_doc.get("status")})
    return out


def r(x, k=4):
    if isinstance(x, (list, tuple, np.ndarray)):
        return [r(v, k) for v in x]
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return None
    return round(float(x), k)


# --------------------------------------------------------------------------
def run(stl_path=pj.MESH, out_dir=pj.PAYLOAD_DIR, labels_path=None, include_export_frame_overhang=True):
    labels_path = labels_path or os.path.join(out_dir, "functional_surfaces.json")
    stl, verts, facets, meas = eg.extract(stl_path)
    tri, faces = stl.triangles, facets["faces"]
    normals, areas = facets["normals"], facets["areas"]
    adj = gc.face_adjacency(faces)
    nb = neighbours(len(tri), adj)
    features = describe(segment(tri, faces, normals, areas, nb), tri, normals, areas)
    face_group = [None] * len(tri)
    for f in features:
        for i in f["faces"]:
            face_group[i] = f["id"]
    by_id = {f["id"]: f for f in features}
    labels_doc = json.load(open(labels_path)) if os.path.exists(labels_path) else {"labels": []}
    label_matches = match_labels(features, labels_doc)
    label_of = {}
    for m in label_matches:
        for g in m["matched_surface_groups"]:
            label_of.setdefault(g, []).append(m["label"])

    com = np.asarray(meas["center_of_mass_mm"])
    contacts = hull_contacts(verts, faces, normals, areas, face_group, com, by_id)
    planar_contacts, families = summarise_contacts(contacts, by_id)

    prof = pj.load_profile()
    theta = pj.support_angle_from_vertical(prof)
    cls = gc.classify_facets(tri, theta, bed_tol=PARAMS["contact_tol_mm"])
    sym = symmetry(tri, meas["bbox"])

    # ---------------- CSV outputs
    rows = []
    for f in features:
        row = {"surface_id": f["id"], "kind": f["kind"], "n_facets": len(f["faces"]),
               "area_mm2": f"{f['area']:.4f}",
               "centroid_x": f"{f['centroid'][0]:.4f}", "centroid_y": f"{f['centroid'][1]:.4f}",
               "centroid_z": f"{f['centroid'][2]:.4f}",
               "mean_nx": f"{f['mean_normal'][0]:.5f}", "mean_ny": f"{f['mean_normal'][1]:.5f}",
               "mean_nz": f"{f['mean_normal'][2]:.5f}",
               "bbox_min": " ".join(f"{v:.3f}" for v in f["bbox_min"]),
               "bbox_max": " ".join(f"{v:.3f}" for v in f["bbox_max"]),
               "plane_offset_mm": f"{f['plane_offset']:.4f}" if "plane_offset" in f else "",
               "flatness_mm": f"{f['flatness']:.5f}" if "flatness" in f else "",
               "axis": " ".join(f"{v:.5f}" for v in f["axis"]) if "axis" in f else "",
               "axis_point": " ".join(f"{v:.4f}" for v in f["axis_point"]) if "axis_point" in f else "",
               "diameter_mm": f"{2 * f['radius']:.4f}" if "radius" in f else "",
               "fit_residual_mm": f"{f['residual']:.5f}" if "residual" in f else "",
               "axial_range_mm": " ".join(f"{v:.3f}" for v in f["axial_range"]) if "axial_range" in f else "",
               "angular_span_deg": f"{f['angular_span_deg']:.1f}" if "angular_span_deg" in f else "",
               "cone_half_angle_deg": f"{f['half_angle_deg']:.2f}" if "half_angle_deg" in f else "",
               "export_frame_overhang_area_mm2": f"{areas[f['faces']][cls['overhang'][f['faces']]].sum():.4f}",
               "functional_labels": " ".join(label_of.get(f["id"], [])),
               "classification_source": "automatic (analyze_surfaces.py)",
               "feature_semantics": "UNKNOWN" if f["kind"] == "CURVED_OTHER" else "geometric type only"}
        rows.append(row)
    pj.write_csv(os.path.join(out_dir, "surface_groups.csv"), rows)
    pj.write_csv(os.path.join(out_dir, "facet_surface_map.csv"),
                 [{"facet_id": f"F{i:05d}", "surface_id": face_group[i]} for i in range(len(tri))])

    # ---------------- manifest
    def feat_json(f, full=True):
        d = {"id": f["id"], "kind": f["kind"], "n_facets": len(f["faces"]), "area_mm2": r(f["area"], 3),
             "centroid_mm": r(f["centroid"], 3), "mean_normal": r(f["mean_normal"], 4),
             "bbox_mm": [r(f["bbox_min"], 3), r(f["bbox_max"], 3)]}
        if f["kind"] == "PLANE":
            d.update(plane_offset_mm=r(f["plane_offset"], 4), flatness_mm=r(f["flatness"], 5))
        if f["kind"].startswith("CYLINDER"):
            d.update(axis=r(f["axis"], 5), axis_name=axis_name(f["axis"]), axis_point_mm=r(f["axis_point"], 4),
                     diameter_mm=r(2 * f["radius"], 4), fit_residual_mm=r(f["residual"], 5),
                     axial_range_mm=r(f["axial_range"], 3), angular_span_deg=r(f["angular_span_deg"], 1))
        if f["kind"] == "CONE":
            d.update(axis=r(f["axis"], 5), half_angle_deg=r(f["half_angle_deg"], 2),
                     axial_range_mm=r(f["axial_range"], 3))
        if label_of.get(f["id"]):
            d["functional_labels"] = label_of[f["id"]]
        if full:
            d["facet_ids"] = [f"F{i:05d}" for i in f["faces"]] if len(f["faces"]) <= 40 else \
                f"{len(f['faces'])} facets - see facet_surface_map.csv"
        return d

    def contact_json(c):
        return {"outward_normal_of_resting_face": r(c["normal"], 5),
                "contact_type": c["type"], "planar_contact_area_mm2": r(c["contact_area"], 2),
                "support_polygon_area_mm2": r(c["support_polygon_area"], 2),
                "com_projection_margin_mm": r(c["com_margin"], 2),
                "com_inside_support_polygon": (bool(c["com_margin"] > 0) if np.isfinite(c["com_margin"]) else None),
                "planar_contact_surface_groups": c["planar_groups"],
                "touched_surface_groups": c["touched"],
                "touched_functional_labels": sorted({l for g in c["touched"] for l in label_of.get(g, [])})}

    def family_json(fm):
        N = np.asarray(fm["normals"])
        return {"contact_type": fm["type"], "touched_surface_groups": fm["touched"],
                "touched_functional_labels": sorted({l for g in fm["touched"] for l in label_of.get(g, [])}),
                "number_of_hull_planes": fm["count"],
                "example_outward_normal": r(N[0], 4),
                "max_support_polygon_area_mm2": r(fm["max_support_polygon_area"], 2),
                "max_com_projection_margin_mm": r(fm["max_com_margin"], 2)}

    over_groups = []
    for f in features:
        A = float(areas[f["faces"]][cls["overhang"][f["faces"]]].sum())
        if A > 0.01:
            over_groups.append({"surface_id": f["id"], "kind": f["kind"], "overhang_area_mm2": r(A, 2),
                                "functional_labels": label_of.get(f["id"], [])})
    over_groups.sort(key=lambda d: -d["overhang_area_mm2"])

    kinds = {}
    for f in features:
        kinds.setdefault(f["kind"], [0, 0.0])
        kinds[f["kind"]][0] += 1
        kinds[f["kind"]][1] += f["area"]

    val = json.load(open(os.path.join(out_dir, "mesh_validation.json"))) \
        if os.path.exists(os.path.join(out_dir, "mesh_validation.json")) else None
    overhang_method = {
        "support_angle_threshold_deg": theta,
        "convention": "measured from vertical: 0 deg = vertical wall, 90 deg = flat ceiling (Slicer Lab / Slicing/profile.csv)",
        "criterion": "facet needs support if phi = asin(-n_z) > threshold, i.e. n_z < -sin(threshold)",
        "n_z_limit": r(-math.sin(math.radians(theta)), 5),
        "bed_contact_exclusion": f"facets with max z < z_min + {PARAMS['contact_tol_mm']} mm are bed contact, not overhang",
        "derivation": "A slicer adds support where a layer contour steps outward by more than h*tan(threshold) "
                      "relative to the layer below; a planar facet leaning phi from vertical steps out h*tan(phi) "
                      "per layer of height h, so support is needed when phi > threshold.",
        "limitation": "facet-level geometric prediction only; Slicer Lab's layer-polygon support generator is authoritative",
    }
    manifest = {
        "generated_by": f"AI/scripts/analyze_surfaces.py v{SCRIPT_VERSION}",
        "mesh_source": {"file": meas["source_file"], "sha256": meas["sha256"],
                        "revision": meas["last_git_commit_touching_file"],
                        "format": meas["stl_format"], "file_size_bytes": meas["file_size_bytes"]},
        "units": "mm",
        "units_verification": (val or {}).get("units_verification"),
        "coordinate_system": {
            "frame": "STL export frame of Mesh/validated.stl, right-handed, mm",
            "axes_relative_to_features": "stem axis along X (stem end at x = -50, flange rear face at x = 0); "
                                         "flange long axis along Z (flange tip towards -Z); Y completes the frame",
            "normal_convention": "outward unit normals from vertex winding (right-hand rule)",
            "rotation_convention": "right-handed; extrinsic sequences about fixed world axes, applied in listed order "
                                   "(R = R_n...R_1) - identical to Slicer Lab's 'Rotate 90°' buttons",
            "placement_convention": "after rotation the part is translated so min z = 0 (bed) and centred on the bed",
        },
        "dimensions_mm": {"bbox_min": r(meas["bbox"]["min"], 4), "bbox_max": r(meas["bbox"]["max"], 4),
                          "bbox_size": r(meas["bbox"]["size"], 4)},
        "mesh_validation": {k: meas[k] for k in (
            "triangle_count", "vertex_count_welded", "watertight", "winding_consistent", "outward_normals",
            "connected_components", "degenerate_facets_zero_area", "euler_number", "genus", "volume_mm3",
            "surface_area_mm2", "center_of_mass_mm")},
        "crosscheck_mesh_report_csv": (val or {}).get("crosscheck_mesh_report_csv", {}).get("status"),
        "segmentation_parameters": PARAMS,
        "surface_group_summary": {k: {"count": v[0], "area_mm2": r(v[1], 2)} for k, v in sorted(kinds.items())},
        "surface_groups": [feat_json(f) for f in features],
        "functional_surface_labels": label_matches,
        "candidate_bed_contact": {
            "method": "planes of the convex hull of the mesh vertices; contact = vertices within "
                      f"{PARAMS['contact_tol_mm']} mm of the plane; stability = signed distance of the centre-of-mass "
                      "projection to the support polygon (positive = inside)",
            "planar_contacts": [contact_json(c) for c in planar_contacts],
            "line_or_point_contact_families": [family_json(f) for f in families[:25]],
            "total_hull_planes": len(contacts),
        },
        "export_frame_downward_facing": {
            "frame_note": "export frame as stored in the STL; no build orientation is implied",
            "method": overhang_method,
            "overhang_area_mm2": r(float(areas[cls["overhang"]].sum()), 2),
            "near_threshold_area_mm2": r(float(areas[cls["near_threshold"]].sum()), 2),
            "by_surface_group": over_groups,
        },
        "mirror_symmetry": sym,
        "printer_profile": prof.as_dict(),
        "limitations": [
            "Planar/cylindrical/conical classification is inferred from triangle geometry with the tolerances in "
            "segmentation_parameters; CURVED_OTHER regions (fillets/blends) are UNKNOWN feature types.",
            "Hole diameters are polygon fits of a tessellated surface (STL chord error), not CAD nominal values; "
            "tolerances and fits are not encoded in the STL.",
            "Functional-surface labels are human annotations matched by geometric selectors; until verified at G1 "
            "they are PROPOSED.",
            "Hull-plane contact and stability ignore adhesion, brim/skirt and support structures.",
            "Overhang prediction is facet-based; Slicer Lab computes support from layer polygons and is authoritative.",
        ],
        "outputs": {"surface_groups_csv": "AI/geometry_payload/surface_groups.csv",
                    "facet_surface_map_csv": "AI/geometry_payload/facet_surface_map.csv",
                    "facets_csv": "AI/geometry_payload/facets.csv",
                    "vertices_csv": "AI/geometry_payload/vertices.csv",
                    "mode_II_input_json": "AI/geometry_payload/mode_II_input.json"},
    }
    with open(os.path.join(out_dir, "geometry_manifest.json"), "w") as fh:
        json.dump(manifest, fh, indent=2, default=float)
        fh.write("\n")

    # ---------------- compact Mode II payload
    sig = [f for f in features if f["kind"] != "PLANE" or f["area"] >= PARAMS["min_plane_area_mm2"]]
    payload = {
        "payload": "APSD-STEPPE structured geometry extracted from the validated STL mesh",
        "generated_by": manifest["generated_by"],
        "mesh_source": manifest["mesh_source"],
        "units": "mm",
        "coordinate_system": manifest["coordinate_system"],
        "dimensions_mm": manifest["dimensions_mm"],
        "mesh_validation": manifest["mesh_validation"],
        "surface_group_summary": manifest["surface_group_summary"],
        "surface_groups": [feat_json(f, full=False) for f in sig],
        "functional_surface_labels": [{k: m[k] for k in ("label", "name", "criticality", "role",
                                                         "matched_surface_groups", "match_status", "label_status")}
                                      for m in label_matches],
        "candidate_bed_contact": {
            "method": manifest["candidate_bed_contact"]["method"],
            "planar_contacts": manifest["candidate_bed_contact"]["planar_contacts"],
            "line_or_point_contact_families": manifest["candidate_bed_contact"]["line_or_point_contact_families"][:12],
        },
        "overhang_method": overhang_method,
        "mirror_symmetry": sym,
        "limitations": manifest["limitations"],
        "aggregation_note": "Facet-level data (26k facets) is aggregated into surface groups here; the complete "
                            "per-facet dataset is AI/geometry_payload/facets.csv (not needed for this task).",
    }
    if include_export_frame_overhang:
        payload["export_frame_downward_facing"] = manifest["export_frame_downward_facing"]
    with open(os.path.join(out_dir, "mode_II_input.json"), "w") as fh:
        json.dump(payload, fh, indent=1, default=float)
        fh.write("\n")
    return manifest, payload


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stl", default=pj.MESH)
    ap.add_argument("--out", default=pj.PAYLOAD_DIR)
    ap.add_argument("--labels", default=None)
    ap.add_argument("--no-export-frame-overhang", action="store_true",
                    help="omit export-frame downward-facing regions from mode_II_input.json")
    a = ap.parse_args(argv)
    man, pay = run(a.stl, a.out, a.labels, not a.no_export_frame_overhang)
    print("surface groups:", man["surface_group_summary"])
    for g in man["surface_groups"]:
        if g["kind"] != "CURVED_OTHER" and g["area_mm2"] >= 5:
            extra = g.get("diameter_mm") or g.get("plane_offset_mm") or g.get("half_angle_deg")
            print(f"  {g['id']} {g['kind']:17s} A={g['area_mm2']:9.2f}  n={g['mean_normal']}  "
                  f"{g.get('axis_name', '')} {extra} {g.get('functional_labels', '')}")
    print("label matches:", [(m["label"], m["matched_surface_groups"]) for m in man["functional_surface_labels"]])
    print("planar bed-contact candidates:")
    for c in man["candidate_bed_contact"]["planar_contacts"]:
        print("  ", c["outward_normal_of_resting_face"], c["planar_contact_area_mm2"], "margin",
              c["com_projection_margin_mm"], c["planar_contact_surface_groups"])
    print("export-frame overhang area mm2:", man["export_frame_downward_facing"]["overhang_area_mm2"])
    print("symmetry:", [(s["plane"], s["mirror_symmetric"], s["nn_distance_max_mm"]) for s in man["mirror_symmetry"]])
    print("payload bytes:", os.path.getsize(os.path.join(a.out, "mode_II_input.json")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
