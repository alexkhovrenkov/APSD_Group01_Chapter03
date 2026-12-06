"""Core geometry routines for the APSD-STEPPE Part E pipeline.

Pure numpy/scipy functions with no repository paths, so they can be unit-tested
on synthetic meshes (cubes, wedges) independently of APSD-STEPPE.

Conventions (documented once here, used by every script)
--------------------------------------------------------
* Units: millimetres. STL carries no units; the unit is verified externally
  (see extract_geometry.py -> units_verification).
* Frame: right-handed X, Y, Z. +Z is "up" (build direction) after placement.
* Facet normal: n = (v1 - v0) x (v2 - v0) / |...| (right-hand rule on the stored
  vertex order). For a closed, consistently wound mesh with positive signed
  volume, these normals point outward.
* Rotations: right-handed, positive angle = counter-clockwise when looking from
  the positive end of the axis towards the origin. R_x(90) maps +Y -> +Z.
  This is identical to Slicer Lab's zp() matrices (inspected in the public
  Slicer Lab source, see AI/README.md).
* "extrinsic" sequence [(a1, t1), (a2, t2), ...]: each rotation is about the
  FIXED world axis, applied in the listed order: R = R_n ... R_2 R_1.
  Slicer Lab's "Rotate 90°" buttons behave exactly like this: each click
  left-multiplies the current matrix (rot = R_click * rot).
* "intrinsic" sequence: each rotation is about the body's CURRENT (already
  rotated) axis: R = R_1 R_2 ... R_n. An intrinsic sequence equals the
  extrinsic sequence in reverse order.
* Placement: after rotation the mesh is translated so that min(z) = 0 and,
  optionally, the XY bounding-box centre sits at the bed centre (Slicer Lab's
  Ip() placement).
* Overhang: the support angle theta_s is measured FROM VERTICAL (Slicer Lab /
  team profile: 0° = vertical wall, 90° = flat ceiling). A downward-facing
  facet whose surface leans phi = asin(-n_z) from vertical needs support when
  phi > theta_s, i.e. when -n_z > sin(theta_s). For theta_s = 55° this is
  n_z < -0.8192 (normal within 35° of straight down). Facets in contact with
  the bed are excluded (Slicer Lab: max facet z < z_min + 0.05 mm).
"""
from __future__ import annotations

import hashlib
import math
import os
import struct
from dataclasses import dataclass

import numpy as np

AXIS_INDEX = {"x": 0, "y": 1, "z": 2}
DEGENERATE_AREA_MM2 = 1e-10  # same threshold as Geometry/scripts/mesh_check.py


# --------------------------------------------------------------------------
# File reading
# --------------------------------------------------------------------------
def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass
class StlData:
    path: str
    fmt: str                 # "binary" or "ascii"
    header: str
    triangles: np.ndarray    # (n, 3, 3) float64, file order
    stored_normals: np.ndarray  # (n, 3) float64 as written in the file
    attributes: np.ndarray | None
    declared_count: int | None
    file_size: int


def read_stl(path: str) -> StlData:
    """Read an STL exactly as stored (no merging, repair or rescaling)."""
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        data = f.read()
    if size >= 84:
        n = struct.unpack("<I", data[80:84])[0]
        if 84 + 50 * n == size:
            dt = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
            rec = np.frombuffer(data, dtype=dt, count=n, offset=84)
            header = data[:80].split(b"\x00")[0].decode("latin-1", "replace").strip()
            return StlData(path, "binary", header, rec["v"].astype(np.float64),
                           rec["n"].astype(np.float64), rec["a"].copy(), n, size)
    text = data.decode("latin-1", "replace")
    if not text.lstrip().lower().startswith("solid"):
        raise ValueError(f"{path}: neither a valid binary nor an ASCII STL")
    normals, verts = [], []
    for line in text.splitlines():
        tok = line.split()
        if not tok:
            continue
        if tok[0] == "facet" and len(tok) >= 5:
            normals.append([float(t) for t in tok[2:5]])
        elif tok[0] == "vertex":
            verts.append([float(t) for t in tok[1:4]])
    if len(verts) % 3 or len(verts) // 3 != len(normals):
        raise ValueError(f"{path}: malformed ASCII STL")
    tri = np.asarray(verts, float).reshape(-1, 3, 3)
    header = text.lstrip().splitlines()[0][5:].strip()
    return StlData(path, "ascii", header, tri, np.asarray(normals, float), None, None, size)


# --------------------------------------------------------------------------
# Facet-level geometry
# --------------------------------------------------------------------------
def facet_cross(tri: np.ndarray) -> np.ndarray:
    return np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])


def facet_areas(tri: np.ndarray) -> np.ndarray:
    return 0.5 * np.linalg.norm(facet_cross(tri), axis=1)


def facet_normals(tri: np.ndarray) -> np.ndarray:
    """Unit normals from winding order; NaN rows for zero-area facets."""
    c = facet_cross(tri)
    L = np.linalg.norm(c, axis=1)
    out = np.full_like(c, np.nan)
    ok = L > 0
    out[ok] = c[ok] / L[ok, None]
    return out


def facet_centroids(tri: np.ndarray) -> np.ndarray:
    return tri.mean(axis=1)


def signed_volume(tri: np.ndarray) -> float:
    return float(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6.0)


def center_of_mass(tri: np.ndarray) -> np.ndarray:
    """Centroid of the enclosed solid (uniform density), valid for closed meshes."""
    vol = np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])) / 6.0
    V = vol.sum()
    if abs(V) < 1e-12:
        return np.full(3, np.nan)
    return (vol[:, None] * tri.sum(axis=1) / 4.0).sum(axis=0) / V


def bbox(tri: np.ndarray) -> dict:
    p = tri.reshape(-1, 3)
    lo, hi = p.min(axis=0), p.max(axis=0)
    return {"min": lo, "max": hi, "size": hi - lo}


# --------------------------------------------------------------------------
# Topology
# --------------------------------------------------------------------------
def weld(tri: np.ndarray, decimals: int | None = None):
    """Merge identical vertex coordinates. decimals=None -> exact equality
    (STL exporters write bit-identical float32 values for shared vertices)."""
    p = tri.reshape(-1, 3)
    key = p if decimals is None else np.round(p, decimals)
    verts, inv = np.unique(key, axis=0, return_inverse=True)
    if decimals is not None:  # keep original (unrounded) coordinates
        verts = np.zeros_like(verts)
        verts[inv] = p
    return verts, inv.reshape(-1, 3)


def edge_report(faces: np.ndarray) -> dict:
    """Edge manifoldness and winding consistency on welded faces."""
    directed = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    und = np.sort(directed, axis=1)
    _, cnt = np.unique(und, axis=0, return_counts=True)
    _, dcnt = np.unique(directed, axis=0, return_counts=True)
    return {
        "edges": int(len(cnt)),
        "boundary_edges": int((cnt == 1).sum()),
        "non_manifold_edges": int((cnt > 2).sum()),
        "watertight": bool((cnt == 2).all()),
        # a consistently wound closed mesh uses every directed edge exactly once
        "winding_consistent": bool((dcnt == 1).all() and (cnt == 2).all()),
        "repeated_directed_edges": int((dcnt > 1).sum()),
    }


def face_adjacency(faces: np.ndarray):
    """Pairs of face indices sharing an edge (manifold edges only)."""
    nf = len(faces)
    e = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    fid = np.tile(np.arange(nf), 3)
    e = np.sort(e, axis=1)
    order = np.lexsort((e[:, 1], e[:, 0]))
    e, fid = e[order], fid[order]
    same = (e[1:] == e[:-1]).all(axis=1)
    # only keep edges shared by exactly two faces
    pairs = []
    i = 0
    n = len(e)
    starts = np.flatnonzero(np.r_[True, ~same])
    ends = np.r_[starts[1:], n]
    for s, t in zip(starts, ends):
        if t - s == 2:
            pairs.append((fid[s], fid[s + 1]))
    return np.asarray(pairs, dtype=np.int64).reshape(-1, 2)


def connected_components(n_faces: int, adjacency: np.ndarray) -> np.ndarray:
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components as cc
    if len(adjacency) == 0:
        return np.arange(n_faces)
    g = coo_matrix((np.ones(len(adjacency)), (adjacency[:, 0], adjacency[:, 1])),
                   shape=(n_faces, n_faces))
    return cc(g, directed=False)[1]


# --------------------------------------------------------------------------
# Rotations
# --------------------------------------------------------------------------
def axis_rotation(axis: str, deg: float) -> np.ndarray:
    """Right-handed rotation matrix; multiples of 90° are exact (Slicer Lab
    rounds cos/sin to 1e-12, which gives the same exact 0/±1 entries)."""
    a = axis.lower()
    if a not in AXIS_INDEX:
        raise ValueError(f"unknown axis {axis!r}")
    t = math.radians(deg)
    c, s = math.cos(t), math.sin(t)
    if float(deg) % 90 == 0:  # exact for quarter turns, like Slicer Lab's rounding
        c, s = float(round(c)), float(round(s))
    if a == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)
    if a == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def compose_rotation(sequence, convention: str = "extrinsic") -> np.ndarray:
    """sequence: iterable of (axis, degrees). See module docstring."""
    R = np.eye(3)
    for axis, deg in sequence:
        Ri = axis_rotation(axis, float(deg))
        if convention == "extrinsic":
            R = Ri @ R
        elif convention == "intrinsic":
            R = R @ Ri
        else:
            raise ValueError("convention must be 'extrinsic' or 'intrinsic'")
    return R


def parse_rotation_string(text: str):
    """'none' | 'x:90,y:-90' | 'x,y' (Slicer Lab clicks, +90 each)."""
    t = (text or "").strip().lower()
    if t in ("", "none", "identity", "0"):
        return []
    seq = []
    for part in t.replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        if ":" in part:
            a, d = part.split(":")
            seq.append((a.strip(), float(d)))
        else:
            seq.append((part, 90.0))
    return seq


def is_proper_rotation(R: np.ndarray, tol: float = 1e-9) -> bool:
    return bool(np.allclose(R @ R.T, np.eye(3), atol=tol) and abs(np.linalg.det(R) - 1) < tol)


def rotate(tri: np.ndarray, R: np.ndarray) -> np.ndarray:
    if not is_proper_rotation(R):
        raise ValueError("matrix is not a proper rotation (det must be +1)")
    return tri @ R.T


def place_on_bed(tri: np.ndarray, bed_xy=None, offset=(0.0, 0.0)) -> np.ndarray:
    """Translate so min z = 0; if bed_xy given, centre XY bbox on the bed."""
    b = bbox(tri)
    t = np.array([0.0, 0.0, -b["min"][2]])
    if bed_xy is not None:
        t[0] = bed_xy[0] / 2 + offset[0] - (b["min"][0] + b["max"][0]) / 2
        t[1] = bed_xy[1] / 2 + offset[1] - (b["min"][1] + b["max"][1]) / 2
    return tri + t


def up_vector_in_part_frame(R: np.ndarray) -> np.ndarray:
    """The part-frame direction that ends up pointing along +Z (build direction)."""
    return R.T @ np.array([0.0, 0.0, 1.0])


def yaw_equivalent(R1: np.ndarray, R2: np.ndarray, tol_deg: float = 0.5) -> bool:
    """True if R1 and R2 differ only by a rotation about the vertical axis,
    i.e. they produce the same layer geometry (up to an in-plane rotation)."""
    u1, u2 = up_vector_in_part_frame(R1), up_vector_in_part_frame(R2)
    return bool(np.dot(u1, u2) > math.cos(math.radians(tol_deg)))


def mirror_equivalent(R1, R2, plane_normals, tol_deg: float = 0.5) -> list:
    """Planes (part frame) for which R2's up-vector is R1's up-vector mirrored."""
    u1, u2 = up_vector_in_part_frame(R1), up_vector_in_part_frame(R2)
    hits = []
    for m in plane_normals:
        m = np.asarray(m, float) / np.linalg.norm(m)
        r = u1 - 2 * np.dot(u1, m) * m
        if np.dot(r, u2) > math.cos(math.radians(tol_deg)) and not np.dot(u1, u2) > math.cos(math.radians(tol_deg)):
            hits.append(m.tolist())
    return hits


# --------------------------------------------------------------------------
# Layers, overhangs, bed contact
# --------------------------------------------------------------------------
def layer_count_ceil(height: float, layer_h: float) -> int:
    return int(math.ceil(round(height / layer_h, 9)))


def slicerlab_layer_heights(height: float, first: float, layer_h: float) -> list:
    """Replicates Slicer Lab's layer scheme ne(): first layer at `first`,
    then add layers while a + h/2 < height."""
    zs = [first]
    a = first
    while a + layer_h / 2 < height:
        a += layer_h
        zs.append(round(a, 6))
    return zs


def overhang_angle_from_vertical(normals: np.ndarray) -> np.ndarray:
    """phi = asin(-n_z) in degrees: 0 = vertical wall, 90 = ceiling,
    negative values = upward-facing."""
    return np.degrees(np.arcsin(np.clip(-normals[:, 2], -1, 1)))


def classify_facets(tri: np.ndarray, support_angle_deg: float, bed_tol: float = 0.05,
                    near_band_deg: float = 15.0) -> dict:
    """Per-facet classification after placement (z_min = 0 assumed but not required)."""
    n = facet_normals(tri)
    a = facet_areas(tri)
    zmin = tri[:, :, 2].min()
    bed = tri[:, :, 2].max(axis=1) < zmin + bed_tol
    phi = overhang_angle_from_vertical(np.nan_to_num(n))
    valid = a > DEGENERATE_AREA_MM2
    over = valid & ~bed & (phi > support_angle_deg)
    near = valid & ~bed & ~over & (phi > support_angle_deg - near_band_deg)
    return {"normals": n, "areas": a, "bed": bed & valid, "overhang": over,
            "near_threshold": near, "phi": phi}


def section_area(tri: np.ndarray, z: float) -> float:
    """Area enclosed by the planar section z = const of a closed, outward-wound
    mesh (holes subtract automatically). Segments are oriented so that material
    is on their left (tangent = rot90(n_xy)), then summed with the shoelace
    formula; no loop assembly is needed."""
    zs = tri[:, :, 2]
    if np.any(np.abs(zs - z) < 1e-9):  # avoid vertices lying exactly on the plane
        z = z + 1e-7
    cross = (zs.min(axis=1) < z) & (zs.max(axis=1) > z)
    T = tri[cross]
    if len(T) == 0:
        return 0.0
    n = facet_normals(T)
    pts = []
    for (i, j) in ((0, 1), (1, 2), (2, 0)):
        zi, zj = T[:, i, 2], T[:, j, 2]
        hit = (zi - z) * (zj - z) < 0
        with np.errstate(divide="ignore", invalid="ignore"):
            alpha = (z - zj) / (zi - zj)  # p = v_j + alpha (v_i - v_j), same form as Q3
            p = T[:, j, :2] + alpha[:, None] * (T[:, i, :2] - T[:, j, :2])
        p[~hit] = np.nan
        pts.append(p)
    pts = np.stack(pts, axis=1)  # (m, 3, 2)
    seg = np.zeros((len(T), 2, 2))
    for k in range(len(T)):
        q = pts[k][~np.isnan(pts[k][:, 0])]
        if len(q) < 2:
            seg[k] = np.nan
            continue
        seg[k] = q[:2]
    ok = ~np.isnan(seg[:, 0, 0])
    seg, n = seg[ok], n[ok]
    t = np.stack([-n[:, 1], n[:, 0]], axis=1)
    d = seg[:, 1] - seg[:, 0]
    flip = (d * t).sum(axis=1) < 0
    seg[flip] = seg[flip][:, ::-1]
    x1, y1, x2, y2 = seg[:, 0, 0], seg[:, 0, 1], seg[:, 1, 0], seg[:, 1, 1]
    return float(0.5 * (x1 * y2 - x2 * y1).sum())


def first_hit_below(points: np.ndarray, tri: np.ndarray, eps: float = 1e-4,
                    cell: float = 2.0, return_index: bool = False):
    """For each point, z of the highest UPWARD-facing facet strictly below it on
    the same vertical line (support landing surface); NaN if the vertical ray
    reaches the bed. Pure numpy vertical ray casting with a uniform XY grid."""
    n = facet_normals(tri)
    up = np.flatnonzero(np.nan_to_num(n[:, 2]) > 1e-9)
    T = tri[up]
    lo = T[:, :, :2].min(axis=1)
    hi = T[:, :, :2].max(axis=1)
    origin = lo.min(axis=0) - 1e-6
    i0 = np.floor((lo - origin) / cell).astype(int)
    i1 = np.floor((hi - origin) / cell).astype(int)
    grid: dict = {}
    for k in range(len(T)):
        for gx in range(i0[k, 0], i1[k, 0] + 1):
            for gy in range(i0[k, 1], i1[k, 1] + 1):
                grid.setdefault((gx, gy), []).append(k)
    out = np.full(len(points), np.nan)
    hit_idx = np.full(len(points), -1, dtype=np.int64)
    for q, p in enumerate(points):
        key = tuple(np.floor((p[:2] - origin) / cell).astype(int))
        cand = grid.get(key)
        if not cand:
            continue
        C = T[cand]
        a, b, c = C[:, 0], C[:, 1], C[:, 2]
        v0, v1, v2 = b[:, :2] - a[:, :2], c[:, :2] - a[:, :2], p[:2] - a[:, :2]
        den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]
        with np.errstate(divide="ignore", invalid="ignore"):
            s = (v2[:, 0] * v1[:, 1] - v1[:, 0] * v2[:, 1]) / den
            t = (v0[:, 0] * v2[:, 1] - v2[:, 0] * v0[:, 1]) / den
        inside = (s >= -1e-9) & (t >= -1e-9) & (s + t <= 1 + 1e-9) & (np.abs(den) > 1e-15)
        zhit = a[:, 2] + s * (b[:, 2] - a[:, 2]) + t * (c[:, 2] - a[:, 2])
        ok = inside & (zhit < p[2] - eps)
        if ok.any():
            k = np.flatnonzero(ok)[np.argmax(zhit[ok])]
            out[q] = zhit[k]
            hit_idx[q] = up[cand[k]]
    return (out, hit_idx) if return_index else out


def convex_hull_2d_area(points: np.ndarray) -> float:
    from scipy.spatial import ConvexHull, QhullError
    pts = np.unique(np.round(points, 6), axis=0)
    if len(pts) < 3:
        return 0.0
    try:
        return float(ConvexHull(pts).volume)  # 2-D "volume" is area
    except QhullError:
        return 0.0


def point_in_hull_margin(points: np.ndarray, q: np.ndarray) -> float:
    """Signed distance of q to the 2-D convex hull boundary (+ inside, - outside);
    NaN if the contact set is degenerate (line/point contact)."""
    from scipy.spatial import ConvexHull, QhullError
    pts = np.unique(np.round(points, 6), axis=0)
    if len(pts) < 3:
        return float("nan")
    try:
        h = ConvexHull(pts)
    except QhullError:
        return float("nan")
    # hull equations: a x + b y + c <= 0 inside, (a, b) unit
    d = h.equations[:, :2] @ q + h.equations[:, 2]
    return float(-d.max())


def area_weighted_sample(tri: np.ndarray, count: int, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    a = facet_areas(tri)
    idx = rng.choice(len(tri), size=count, p=a / a.sum())
    r1, r2 = rng.random(count), rng.random(count)
    s = np.sqrt(r1)
    T = tri[idx]
    return (1 - s)[:, None] * T[:, 0] + (s * (1 - r2))[:, None] * T[:, 1] + (s * r2)[:, None] * T[:, 2]


def write_binary_stl(path: str, tri: np.ndarray, header: str = "") -> None:
    """Write triangles as binary STL with normals recomputed from winding."""
    n = np.nan_to_num(facet_normals(tri))
    dt = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec = np.zeros(len(tri), dtype=dt)
    rec["n"], rec["v"] = n, tri
    h = header.encode("ascii", "replace")[:80].ljust(80, b" ")
    with open(path, "wb") as f:
        f.write(h)
        f.write(struct.pack("<I", len(tri)))
        f.write(rec.tobytes())
