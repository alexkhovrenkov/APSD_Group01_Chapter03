import csv

import numpy as np
import pytest

import project as pj
import analyze_orientations as ao
from conftest import box


def write_profile(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["group", "parameter", "value", "unit", "justification"])
        w.writerows(rows)


def test_repository_profile_complete():
    p = pj.load_profile()
    assert p.missing == []
    assert p.build_volume_mm == (250.0, 210.0, 210.0)
    assert p.layer_height_mm == 0.2 and p.first_layer_height_mm == 0.2
    assert p.support_angle_deg == 55 and p.support_angle_convention == "from_vertical"
    assert p.filament_diameter_mm == 1.75 and p.density_g_cm3 == 1.24 and p.support_enabled


def test_missing_file_reported(tmp_path):
    p = pj.load_profile(str(tmp_path / "nope.csv"))
    assert p.missing == ["<profile file missing>"]
    with pytest.raises(pj.ProfileValueUnavailable):
        p.require("layer_height_mm")


def test_missing_support_angle_is_not_guessed(tmp_path):
    f = tmp_path / "p.csv"
    write_profile(f, [["x", "Layer height", "0.2", "mm", ""], ["x", "First layer height", "0.2", "mm", ""]])
    p = pj.load_profile(str(f))
    assert "support_angle_deg" in p.missing and "build_volume_mm" in p.missing
    with pytest.raises(pj.ProfileValueUnavailable):
        pj.support_angle_from_vertical(p)


def test_undocumented_angle_convention_is_not_guessed(tmp_path):
    f = tmp_path / "p.csv"
    write_profile(f, [["x", "Overhang angle threshold", "55", "°", "slicer default"]])
    with pytest.raises(pj.ProfileValueUnavailable):
        pj.support_angle_from_vertical(pj.load_profile(str(f)))


def test_horizontal_convention_converted(tmp_path):
    f = tmp_path / "p.csv"
    write_profile(f, [["x", "Overhang angle threshold", "35", "°", "measured from horizontal"]])
    assert pj.support_angle_from_vertical(pj.load_profile(str(f))) == 55


def test_unavailable_build_volume_gives_not_verified(tmp_path):
    f = tmp_path / "p.csv"
    write_profile(f, [["x", "Layer height", "0.2", "mm", ""], ["x", "First layer height", "0.2", "mm", ""],
                      ["x", "Overhang angle threshold", "55", "°", "Measured from vertical"]])
    p = pj.load_profile(str(f))
    res, _ = ao.evaluate(box(0, 0, 0, 10, 10, 10), np.eye(3), p)
    assert str(res["fits_build_envelope"]).startswith("NOT VERIFIED")
    assert res["layers_slicerlab_scheme"] == 50


def test_missing_layer_height_raises(tmp_path):
    f = tmp_path / "p.csv"
    write_profile(f, [["x", "Overhang angle threshold", "55", "°", "Measured from vertical"]])
    with pytest.raises(pj.ProfileValueUnavailable):
        ao.evaluate(box(0, 0, 0, 1, 1, 1), np.eye(3), pj.load_profile(str(f)))
