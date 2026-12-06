import os

import numpy as np
import pytest

import geom_core as gc
import project as pj
import extract_geometry as eg
from conftest import box

REPORT = {r["file"]: r for r in pj.read_csv(pj.MESH_REPORT)}


def test_loads_repository_validated_stl():
    stl = gc.read_stl(pj.MESH)
    assert stl.fmt == "binary"
    assert len(stl.triangles) == stl.declared_count == int(REPORT["validated.stl"]["triangles"]) == 26124
    assert stl.file_size == 84 + 50 * 26124


def test_validated_stl_measurements_match_mesh_report():
    _, verts, facets, m = eg.extract(pj.MESH)
    row = REPORT["validated.stl"]
    assert m["vertex_count_welded"] == int(row["unique_vertices"])
    assert m["watertight"] and m["winding_consistent"] and m["outward_normals"]
    assert m["connected_components"] == 1 and m["degenerate_facets_zero_area"] == 0
    assert abs(m["volume_mm3"] - float(row["volume_mm3"])) < 0.01
    assert abs(m["surface_area_mm2"] - float(row["surface_area_mm2"])) < 0.01
    for i, k in enumerate(("bbox_x_mm", "bbox_y_mm", "bbox_z_mm")):
        assert abs(m["bbox"]["size"][i] - float(row[k])) < 1e-3


def test_extraction_does_not_modify_source():
    before = gc.sha256_file(pj.MESH)
    eg.extract(pj.MESH)
    assert gc.sha256_file(pj.MESH) == before


def test_positive_areas_and_unit_normals_on_real_mesh():
    tri = gc.read_stl(pj.MESH).triangles
    a = gc.facet_areas(tri)
    assert (a > 0).all()
    n = gc.facet_normals(tri)
    assert np.allclose(np.linalg.norm(n, axis=1), 1.0, atol=1e-9)


def test_cube_measurements(cube):
    assert np.allclose(gc.facet_areas(cube), 50.0)
    assert gc.facet_areas(cube).sum() == pytest.approx(600.0)
    assert gc.signed_volume(cube) == pytest.approx(1000.0)
    assert np.allclose(gc.center_of_mass(cube), [5, 5, 5])
    b = gc.bbox(cube)
    assert np.allclose(b["min"], 0) and np.allclose(b["max"], 10) and np.allclose(b["size"], 10)
    # outward normals: bottom faces point -z
    n = gc.facet_normals(cube)
    c = gc.facet_centroids(cube)
    assert (np.einsum("ij,ij->i", n, c - 5) > 0).all()


def test_bbox_of_offset_box():
    b = gc.bbox(box(-3, 2, -7, 4, 5, 1))
    assert np.allclose(b["min"], [-3, 2, -7]) and np.allclose(b["size"], [7, 3, 8])


def test_detects_degenerate_triangle(cube):
    bad = np.concatenate([cube, np.array([[[0, 0, 0], [1, 1, 1], [2, 2, 2]]], float)])
    a = gc.facet_areas(bad)
    assert (a <= gc.DEGENERATE_AREA_MM2).sum() == 1
    assert np.isnan(gc.facet_normals(bad)[-1]).all()


def test_detects_open_mesh(cube):
    _, f = gc.weld(cube[:-1])
    r = gc.edge_report(f)
    assert not r["watertight"] and r["boundary_edges"] == 3


def test_detects_inconsistent_winding(cube):
    bad = cube.copy()
    bad[0] = bad[0][::-1]
    _, f = gc.weld(bad)
    r = gc.edge_report(f)
    assert r["watertight"] and not r["winding_consistent"]


def test_detects_two_components(cube):
    two = np.concatenate([cube, box(20, 0, 0, 30, 10, 10)])
    _, f = gc.weld(two)
    comp = gc.connected_components(len(f), gc.face_adjacency(f))
    assert comp.max() + 1 == 2


def test_ascii_and_binary_roundtrip(tmp_path, cube):
    p = tmp_path / "c.stl"
    gc.write_binary_stl(str(p), cube, "test")
    s = gc.read_stl(str(p))
    assert s.fmt == "binary" and np.allclose(s.triangles, cube)
    q = tmp_path / "a.stl"
    with open(q, "w") as f:
        f.write("solid t\n")
        for t in cube:
            f.write(" facet normal 0 0 0\n  outer loop\n")
            for v in t:
                f.write(f"   vertex {v[0]} {v[1]} {v[2]}\n")
            f.write("  endloop\n endfacet\n")
        f.write("endsolid t\n")
    s2 = gc.read_stl(str(q))
    assert s2.fmt == "ascii" and np.allclose(s2.triangles, cube)


def test_rejects_garbage_file(tmp_path):
    p = tmp_path / "x.stl"
    p.write_bytes(b"not an stl at all")
    with pytest.raises(ValueError):
        gc.read_stl(str(p))
