import os

import pytest

import analyze_gcode as ag
import project as pj

ABS = """; test absolute
G90
M82
M104 S215
M140 S60
M190 S60
M109 S215
G28
G92 E0
;TYPE:WALL-OUTER
G1 Z0.2 F600
G1 X10 Y0 E1.0
G1 X10 Y10 E2.0
G1 E1.2            ; retract 0.8
G1 Z0.6            ; z-hop travel
G1 X0 Y10
G1 Z0.2
G1 E2.0            ; unretract
G1 X0 Y0 E3.0
G92 E0
;TYPE:SUPPORT
G1 Z0.4
G1 X5 Y0 E0.5
G1 E-0.3
G1 Z0.8
G1 Z0.4
G1 E0.5
G92 E0
;TYPE:FILL
G1 X5 Y5 E0.25
G1 Z0.6
G1 X6 Y5 E0.5
M104 S0
M140 S0
M107
M84
"""

REL = ABS.replace("M82", "M83").replace("G1 E1.2            ; retract 0.8", "G1 E-0.8") \
    .replace("G1 E2.0            ; unretract", "G1 E0.8") \
    .replace("G1 X10 Y10 E2.0", "G1 X10 Y10 E1.0").replace("G1 X0 Y0 E3.0", "G1 X0 Y0 E1.0") \
    .replace("G1 E-0.3", "G1 E-0.8").replace("G1 E0.5\nG92", "G1 E0.8\nG92") \
    .replace("G1 X6 Y5 E0.5", "G1 X6 Y5 E0.25")


def run(tmp_path, text, name="T.gcode"):
    p = tmp_path / name
    p.write_text(text)
    return ag.parse(str(p), 1.75, 1.24)


@pytest.mark.parametrize("text", [ABS, REL])
def test_extrusion_accounting(tmp_path, text):
    r = run(tmp_path, text)
    # deposited: wall 3.0, support 0.5, fill 0.5 -> 4.0 mm; retract/unretract cancel
    assert r["filament_deposited_mm"] == pytest.approx(4.0)
    assert r["filament_net_e_mm"] == pytest.approx(4.0)
    assert r["support_filament_mm"] == pytest.approx(0.5)
    assert r["retractions"] == 2 and r["retracted_mm"] == pytest.approx(1.6)
    assert r["g92_e_resets"] == 3


def test_modes_layers_and_sequences(tmp_path):
    r = run(tmp_path, ABS)
    assert r["positioning_modes"] == {"G90": 1} and r["extrusion_modes"] == {"M82": 1}
    assert r["layer_count_extrusion_z"] == 3           # z-hops at 0.6/0.8 without extrusion ignored ... 0.2/0.4/0.6
    assert r["first_layer_height_mm"] == 0.2 and r["normal_layer_height_mm"] == 0.2
    assert r["nozzle_temps"] == [0.0, 215.0] and r["bed_temps"] == [0.0, 60.0]
    assert r["complete"]


def test_truncated_program_flagged(tmp_path):
    r = run(tmp_path, ABS.split("M104 S0")[0])
    assert not r["complete"]


def test_support_unknown_without_markers(tmp_path):
    r = run(tmp_path, "\n".join(l for l in ABS.splitlines() if not l.startswith(";TYPE")))
    assert str(r["support_filament_mm"]).startswith("UNKNOWN")


def test_mass_conversion(tmp_path):
    r = run(tmp_path, ABS)
    assert r["filament_mass_net_e_g"] == pytest.approx(4.0 * 3.14159265 * 0.875 ** 2 * 1.24 / 1000, abs=6e-4)  # reported to 1 mg


def test_duplicate_detection(tmp_path):
    a = tmp_path / "A.gcode"
    b = tmp_path / "B.gcode"
    c = tmp_path / "C.gcode"
    a.write_text(ABS)
    b.write_text(ABS)
    c.write_text(ABS.replace("; test absolute", "; different comment"))
    _, res = ag.analyse([str(a), str(b), str(c)])
    by = {r["run_id"]: r for r in res}
    assert by["A"]["byte_identical_to"] == ["B"]
    assert set(by["C"]["same_program_body_as"]) == {"A", "B"} and by["C"]["byte_identical_to"] == []


@pytest.mark.parametrize("run_id,layers,footer_g,support_g", [("H0", 375, 29.85, 4.68), ("H1", 250, 23.51, 0.06),
                                                               ("H2", 250, 26.74, 1.48)])
def test_real_baseline_gcode(run_id, layers, footer_g, support_g):
    r = ag.parse(os.path.join(pj.GCODE_DIR, f"{run_id}.gcode"), 1.75, 1.24)
    assert r["complete"] and r["layer_count_extrusion_z"] == r["layer_count_header"] == layers
    assert r["filament_mass_footer_g"] == footer_g
    assert r["net_e_vs_footer_rel_diff"] < 0.001
    assert r["support_filament_g"] == pytest.approx(support_g, abs=0.01)
    assert r["extrusion_modes"] == {"M83": 1}
