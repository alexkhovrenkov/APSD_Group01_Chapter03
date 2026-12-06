import math

import numpy as np
import pytest

import geom_core as gc
from conftest import box, wedge


def test_cube_on_bed_has_contact_but_no_overhang(cube):
    c = gc.classify_facets(cube, 55)
    assert c["bed"].sum() == 2 and c["areas"][c["bed"]].sum() == pytest.approx(100.0)
    assert c["overhang"].sum() == 0


def test_floating_plate_bottom_is_overhang():
    plate = box(0, 0, 5, 10, 10, 6)
    base = box(100, 100, 0, 101, 101, 1)     # defines z_min = 0 elsewhere on the bed
    tri = np.concatenate([plate, base])
    c = gc.classify_facets(tri, 55)
    assert c["overhang"].sum() == 2
    assert c["areas"][c["overhang"]].sum() == pytest.approx(100.0)


@pytest.mark.parametrize("angle,needs", [(30, False), (50, False), (54, False), (56, True), (60, True), (80, True)])
def test_inclined_surface_threshold(angle, needs):
    w = wedge(angle)
    c = gc.classify_facets(w, 55)
    phi = c["phi"]
    sloped = np.isclose(phi, angle, atol=1e-6)
    assert sloped.sum() == 2                       # two triangles of the sloped face
    assert bool(c["overhang"][sloped].all()) == needs
    assert not c["overhang"][~sloped].any()        # vertical/top faces never overhang


def test_overhang_angle_convention():
    n = np.array([[0, 0, -1.0], [1, 0, 0], [0, 0, 1.0],
                  [math.sin(math.radians(30)), 0, -math.cos(math.radians(30))]])
    phi = gc.overhang_angle_from_vertical(n)
    assert np.allclose(phi, [90, 0, -90, 60])
    assert -math.sin(math.radians(55)) == pytest.approx(-0.81915, abs=1e-5)


def test_section_area_of_cube_and_hollow(cube):
    assert gc.section_area(cube, 5.0) == pytest.approx(100.0)
    assert gc.section_area(cube, 0.0) == pytest.approx(100.0, rel=1e-6)   # plane through vertices
    assert gc.section_area(cube, 12.0) == 0.0


def test_section_area_with_hole():
    # frame = outer box minus inner box (inner wound inward)
    outer = box(0, 0, 0, 10, 10, 10)
    inner = box(3, 3, 0, 7, 7, 10)[:, ::-1]
    assert gc.section_area(np.concatenate([outer, inner]), 5.0) == pytest.approx(100 - 16)


def test_ray_landing_on_model_vs_bed():
    table = box(0, 0, 0, 10, 10, 2)
    plate = box(5, 0, 6, 20, 10, 7)
    tri = np.concatenate([table, plate])
    pts = np.array([[7, 5, 6.0], [15, 5, 6.0]])
    z = gc.first_hit_below(pts, tri)
    assert z[0] == pytest.approx(2.0)       # lands on the table top
    assert np.isnan(z[1])                   # reaches the bed
    z2, idx = gc.first_hit_below(pts, tri, return_index=True)
    assert idx[0] >= 0 and idx[1] == -1


def test_layer_counts():
    assert gc.layer_count_ceil(50.0, 0.2) == 250
    assert gc.layer_count_ceil(74.9995, 0.2) == 375
    assert len(gc.slicerlab_layer_heights(50.0, 0.2, 0.2)) == 250
    assert len(gc.slicerlab_layer_heights(74.9995, 0.2, 0.2)) == 375
    assert len(gc.slicerlab_layer_heights(10.0, 0.3, 0.2)) == 50


def test_hull_margin_and_area():
    sq = np.array([[0, 0], [10, 0], [10, 10], [0, 10]], float)
    assert gc.convex_hull_2d_area(sq) == pytest.approx(100.0)
    assert gc.point_in_hull_margin(sq, np.array([5.0, 5.0])) == pytest.approx(5.0)
    assert gc.point_in_hull_margin(sq, np.array([12.0, 5.0])) == pytest.approx(-2.0)
    assert np.isnan(gc.point_in_hull_margin(sq[:2], np.array([1.0, 1.0])))
