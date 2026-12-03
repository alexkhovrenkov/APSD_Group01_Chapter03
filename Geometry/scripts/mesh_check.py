"""Mesh inspection for APSD-STEPPE STL exports (Chapter 3, Part B1/B2, Q2).

Usage: python3 mesh_check.py coarse.stl validated.stl [--out mesh_report.csv]
Requires: trimesh, numpy, scipy, networkx
"""
import argparse
import csv
import os
import struct

import numpy as np
import trimesh

TARGET_D = 19.9  # nominal diameter for Q2 (mm)


def raw_facet_count(path):
    with open(path, "rb") as f:
        f.seek(80)
        return struct.unpack("<I", f.read(4))[0]


def inspect(path, resolution):
    # process=False keeps the file as exported (no silent merging/repair)
    raw = trimesh.load(path, process=False, force="mesh")
    n_facets_file = raw_facet_count(path)
    areas = raw.area_faces
    degenerate = int((areas < 1e-10).sum())

    # merged copy for topology checks (STL stores unshared vertices)
    m = raw.copy()
    m.merge_vertices()
    bodies = m.split(only_watertight=False)
    ext = m.bounds[1] - m.bounds[0]

    return {
        "file": os.path.basename(path),
        "export_resolution": resolution,
        "units": "mm",
        "stl_format": "binary",
        "file_size_bytes": os.path.getsize(path),
        "file_size_kb": round(os.path.getsize(path) / 1024, 1),
        "triangles": n_facets_file,
        "unique_vertices": len(m.vertices),
        "bbox_x_mm": round(ext[0], 3),
        "bbox_y_mm": round(ext[1], 3),
        "bbox_z_mm": round(ext[2], 3),
        "bbox_min_mm": " ".join(f"{v:.3f}" for v in m.bounds[0]),
        "bbox_max_mm": " ".join(f"{v:.3f}" for v in m.bounds[1]),
        "watertight": bool(m.is_watertight),
        "consistent_winding": bool(m.is_winding_consistent),
        "outward_normals_positive_volume": bool(m.volume > 0),
        "euler_number": int(m.euler_number),
        "bodies": len(bodies),
        "degenerate_facets": degenerate,
        "volume_mm3": round(float(m.volume), 2),
        "surface_area_mm2": round(float(m.area), 2),
    }, m


def find_cylinders(m, d_target=TARGET_D, tol=0.6):
    """Find circular sections near d_target by slicing along each principal
    axis and fitting circles to closed planar loops. Returns list of
    (axis, z, diameter_fit, n_segments, max_radial_dev)."""
    hits = []
    for axis in range(3):
        normal = np.zeros(3)
        normal[axis] = 1
        lo, hi = m.bounds[0][axis], m.bounds[1][axis]
        for z in np.linspace(lo, hi, 61)[1:-1]:
            sec = m.section(plane_origin=normal * z, plane_normal=normal)
            if sec is None:
                continue
            for ent_pts in sec.discrete:
                pts = np.asarray(ent_pts)
                if len(pts) < 6:
                    continue
                # drop duplicate closing point
                if np.allclose(pts[0], pts[-1]):
                    pts = pts[:-1]
                other = [i for i in range(3) if i != axis]
                xy = pts[:, other]
                # algebraic circle fit
                A = np.c_[2 * xy, np.ones(len(xy))]
                b = (xy ** 2).sum(1)
                c, *_ = np.linalg.lstsq(A, b, rcond=None)
                cx, cy = c[0], c[1]
                r = np.sqrt(c[2] + cx ** 2 + cy ** 2)
                dev = np.abs(np.hypot(xy[:, 0] - cx, xy[:, 1] - cy) - r).max()
                if abs(2 * r - d_target) < tol and dev < 0.2:
                    # count distinct polygon vertices = chord segments
                    ang = np.round(np.degrees(np.arctan2(xy[:, 1] - cy, xy[:, 0] - cx)), 2)
                    hits.append({
                        "axis": "XYZ"[axis],
                        "slice_at_mm": round(z, 3),
                        "centre": (round(cx, 3), round(cy, 3)),
                        "fit_diameter_mm": round(2 * r, 3),
                        "segments": len(np.unique(ang)),
                        "max_radial_dev_mm": round(dev, 4),
                    })
    return hits


def chord_error(r, n):
    return r * (1 - np.cos(np.pi / n))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("coarse")
    ap.add_argument("fine")
    ap.add_argument("--out", default="mesh_report.csv")
    args = ap.parse_args()

    rows = []
    r = TARGET_D / 2
    n_min = int(np.ceil(np.pi / np.arccos(1 - 0.05 / r)))
    print(f"Q2 theory: r={r} mm, eps=0.05 mm -> n_min={n_min} "
          f"(err@{n_min}={chord_error(r, n_min):.4f}, err@{n_min-1}={chord_error(r, n_min-1):.4f})")

    for path, res in ((args.coarse, "Coarse"), (args.fine, "Fine")):
        row, m = inspect(path, res)
        hits = find_cylinders(m)
        if hits:
            h = hits[0]
            ax = "XYZ".index(h["axis"])
            oth = [i for i in range(3) if i != ax]
            v = m.vertices
            rad = np.hypot(v[:, oth[0]] - h["centre"][0], v[:, oth[1]] - h["centre"][1])
            on_cyl = np.abs(rad - r) < 0.02
            # use the end ring of the cylinder: vertices sharing one axial level
            lv, cnt = np.unique(np.round(v[on_cyl, ax], 3), return_counts=True)
            ring_at = lv[cnt.argmax()]
            ring = on_cyl & (np.abs(v[:, ax] - ring_at) < 1e-3)
            a = np.sort(np.degrees(np.arctan2(v[ring, oth[1]] - h["centre"][1],
                                              v[ring, oth[0]] - h["centre"][0])))
            steps = np.diff(np.r_[a, a[0] + 360])
            max_step = steps.max()
            n_equiv = 360 / max_step
            err = r * (1 - np.cos(np.radians(max_step) / 2))
            row["d19_9_axis"] = h["axis"]
            row["d19_9_axial_extent_mm"] = f"{lv.min():.1f} to {lv.max():.1f}"
            row["d19_9_ring_vertices"] = int(ring.sum())
            row["d19_9_max_angle_step_deg"] = round(max_step, 3)
            row["d19_9_equiv_uniform_segments"] = round(n_equiv, 1)
            row["d19_9_max_chord_error_mm"] = round(err, 4)
            row["d19_9_theory_n_min"] = n_min
            row["d19_9_meets_0_05mm"] = bool(err <= 0.05)
        else:
            row["d19_9_axis"] = "not found"
        rows.append(row)
        print(f"\n{row['file']}:")
        for k, v in row.items():
            print(f"  {k}: {v}")

    with open(args.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
