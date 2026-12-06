import numpy as np
import pytest

import geom_core as gc
from conftest import box

EX, EY, EZ = np.eye(3)


def test_identity():
    assert np.array_equal(gc.compose_rotation([]), np.eye(3))
    assert np.array_equal(gc.compose_rotation([("x", 0)]), np.eye(3))


@pytest.mark.parametrize("axis,deg,vec,expected", [
    ("x", 90, EY, EZ), ("x", 90, EZ, -EY), ("y", 90, EZ, EX), ("y", 90, EX, -EZ),
    ("z", 90, EX, EY), ("z", 90, EY, -EX),
    ("x", 180, EY, -EY), ("y", 180, EX, -EX), ("z", 180, EX, -EX),
    ("x", -90, EY, -EZ), ("y", 270, EX, EZ),
])
def test_principal_rotations(axis, deg, vec, expected):
    assert np.allclose(gc.axis_rotation(axis, deg) @ vec, expected, atol=1e-12)


def test_matches_slicer_lab_zp_matrices():
    # zp() from the Slicer Lab source, written row-major
    assert np.array_equal(gc.axis_rotation("x", 90), np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float))
    assert np.array_equal(gc.axis_rotation("y", 90), np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float))
    assert np.array_equal(gc.axis_rotation("z", 90), np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]], float))


def test_compound_rotation_order():
    Rx, Ry = gc.axis_rotation("x", 90), gc.axis_rotation("y", 90)
    ext = gc.compose_rotation([("x", 90), ("y", 90)], "extrinsic")
    intr = gc.compose_rotation([("x", 90), ("y", 90)], "intrinsic")
    assert np.allclose(ext, Ry @ Rx)            # x first about fixed axes, then y
    assert np.allclose(intr, Rx @ Ry)
    assert not np.allclose(ext, intr)           # order matters
    # intrinsic sequence == reversed extrinsic sequence
    assert np.allclose(intr, gc.compose_rotation([("y", 90), ("x", 90)], "extrinsic"))
    # Slicer Lab click behaviour: rot = R_click @ rot
    rot = np.eye(3)
    for a in ("x", "y"):
        rot = gc.axis_rotation(a, 90) @ rot
    assert np.allclose(rot, ext)


def test_parse_rotation_string():
    assert gc.parse_rotation_string("none") == []
    assert gc.parse_rotation_string("x,y") == [("x", 90.0), ("y", 90.0)]
    assert gc.parse_rotation_string("x:90, z:-45") == [("x", 90.0), ("z", -45.0)]


def test_dimensions_permute_under_rotation():
    b = box(0, 0, 0, 10, 20, 30)
    for seq, dims in (([("x", 90)], [10, 30, 20]), ([("y", 90)], [30, 20, 10]),
                      ([("z", 90)], [20, 10, 30]), ([("x", 90), ("y", 90)], [20, 30, 10])):
        t = gc.place_on_bed(gc.rotate(b, gc.compose_rotation(seq)))
        assert np.allclose(gc.bbox(t)["size"], dims), seq


def test_area_volume_and_scale_preserved():
    b = box(0, 0, 0, 10, 20, 30)
    R = gc.compose_rotation([("x", 37), ("z", 113), ("y", -20)])
    t = gc.place_on_bed(gc.rotate(b, R), bed_xy=(250, 210))
    assert gc.facet_areas(t).sum() == pytest.approx(gc.facet_areas(b).sum(), rel=1e-12)
    assert gc.signed_volume(t) == pytest.approx(gc.signed_volume(b), rel=1e-12)
    e0 = np.linalg.norm(b - np.roll(b, -1, 1), axis=2)
    e1 = np.linalg.norm(t - np.roll(t, -1, 1), axis=2)
    assert np.allclose(e0, e1, atol=1e-9)
    assert len(t) == len(b)


def test_lowest_point_on_bed_and_centred():
    b = box(-5, -5, -40, 5, 15, -10)
    t = gc.place_on_bed(gc.rotate(b, gc.axis_rotation("y", 90)), bed_xy=(250, 210))
    bb = gc.bbox(t)
    assert bb["min"][2] == pytest.approx(0.0, abs=1e-12)
    assert (bb["min"][0] + bb["max"][0]) / 2 == pytest.approx(125.0)
    assert (bb["min"][1] + bb["max"][1]) / 2 == pytest.approx(105.0)


def test_reflection_rejected():
    with pytest.raises(ValueError):
        gc.rotate(box(0, 0, 0, 1, 1, 1), np.diag([1.0, 1.0, -1.0]))


def test_real_mesh_h1_dimensions_match_slicer_lab_screenshot():
    # Slicing/screenshots/H1/H1_1_prepare.png shows 75.0 x 50.0 x 50.0 mm after 'Rotate Y'
    import project as pj
    tri = gc.read_stl(pj.MESH).triangles
    t = gc.place_on_bed(gc.rotate(tri, gc.compose_rotation([("y", 90)])), bed_xy=(250, 210))
    assert np.allclose(np.round(gc.bbox(t)["size"], 1), [75.0, 50.0, 50.0])
