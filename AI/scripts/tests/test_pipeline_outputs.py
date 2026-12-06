import filecmp
import json
import os
import re

import numpy as np
import pytest

import analyze_orientations as ao
import analyze_surfaces as asf
import extract_geometry as eg
import geom_core as gc
import project as pj

LABELS = os.path.join(pj.PAYLOAD_DIR, "functional_surfaces.json")
REPRO_FILES = ["mesh_validation.json", "facets.csv", "vertices.csv", "surface_groups.csv",
               "facet_surface_map.csv", "geometry_manifest.json", "mode_II_input.json"]


@pytest.fixture(scope="module")
def regenerated(tmp_path_factory):
    outs = []
    for k in range(2):
        d = tmp_path_factory.mktemp(f"payload{k}")
        stl, verts, facets, meas = eg.extract(pj.MESH)
        row = next(r for r in pj.read_csv(pj.MESH_REPORT) if r["file"] == "validated.stl")
        eg.write_outputs(str(d), stl, verts, facets, meas, row)
        asf.run(pj.MESH, str(d), LABELS)
        outs.append(d)
    return outs


def test_manifest_reproducible_between_runs(regenerated):
    a, b = regenerated
    for f in REPRO_FILES:
        assert filecmp.cmp(a / f, b / f, shallow=False), f


def test_committed_payload_matches_regeneration(regenerated):
    a = regenerated[0]
    for f in REPRO_FILES:
        p = os.path.join(pj.PAYLOAD_DIR, f)
        assert os.path.exists(p), f"{f} missing - run run_pipeline.py"
        assert filecmp.cmp(a / f, p, shallow=False), f"{f} differs from regenerated output"


def test_manifest_content():
    man = json.load(open(os.path.join(pj.PAYLOAD_DIR, "geometry_manifest.json")))
    assert man["units"] == "mm" and man["mesh_source"]["sha256"] == gc.sha256_file(pj.MESH)
    tot = sum(g["area_mm2"] for g in man["surface_groups"])
    assert tot == pytest.approx(man["mesh_validation"]["surface_area_mm2"], rel=1e-4)  # every facet assigned
    labs = {m["label"]: m["matched_surface_groups"] for m in man["functional_surface_labels"]}
    assert all(len(v) == 1 for v in labs.values()), labs
    groups = {g["id"]: g for g in man["surface_groups"]}
    assert groups[labs["FS1"][0]]["diameter_mm"] == pytest.approx(19.9, abs=0.01)
    assert groups[labs["FS4"][0]]["diameter_mm"] == pytest.approx(5.0, abs=0.05)
    assert groups[labs["FS3"][0]]["diameter_mm"] == pytest.approx(4.0, abs=0.05)
    sym = {s["plane"].split()[0]: s["mirror_symmetric"] for s in man["mirror_symmetry"]}
    assert sym == {"x": False, "y": True, "z": False}


@pytest.fixture(scope="module")
def baseline_results():
    cfg = json.load(open(os.path.join(pj.CONFIG_DIR, "orientations.json")))
    _, res = ao.run(cfg["orientations"], "extrinsic", write=False)
    return {r["run_id"]: r for r in res}


def test_baseline_orientations_geometry(baseline_results):
    r = baseline_results
    assert np.allclose(r["H0"]["dims_mm"], [50, 50, 75], atol=0.01)
    assert np.allclose(r["H1"]["dims_mm"], [75, 50, 50], atol=0.01)
    assert np.allclose(r["H2"]["dims_mm"], [50, 75, 50], atol=0.01)
    assert [r[k]["layers_slicerlab_scheme"] for k in ("H0", "H1", "H2")] == [375, 250, 250]
    assert all(r[k]["rigid_transform_checks"]["ok"] for k in r)
    assert all(r[k]["fits_build_envelope"] is True for k in r)
    # H1 rests on the flange rear face (NF1) and needs support only in the FS3 cross hole
    assert r["H1"]["bed_contact_area_mm2"] == pytest.approx(2638.04, abs=0.1)
    assert set(r["H1"]["functional_surfaces_needing_support_mm2"]) == {"FS3"}
    assert all(r[k]["duplicate_status"] == "UNIQUE" for k in ("H0", "H1", "H2"))
    # any configured AI candidate that reproduces H1's up-vector must be flagged, never reported as new
    for k in r:
        if k.startswith("AI") and np.allclose(r[k]["dims_mm"], r["H1"]["dims_mm"], atol=0.01) and \
                r[k]["bed_contact_area_mm2"] == pytest.approx(r["H1"]["bed_contact_area_mm2"], abs=0.01):
            assert r[k]["duplicate_status"].startswith("GEOMETRICALLY EQUIVALENT to H1"), k


def test_mirror_candidate_detected(baseline_results):
    cfg = json.load(open(os.path.join(pj.CONFIG_DIR, "orientations.json")))
    entries = cfg["orientations"] + [{"run_id": "TEST-MIRROR", "rotation": [["x", -90]]},
                                     {"run_id": "TEST-YAW", "rotation": [["y", 90], ["z", 90]]}]
    _, res = ao.run(entries, "extrinsic", write=False)
    by = {r["run_id"]: r for r in res}
    assert by["TEST-MIRROR"]["duplicate_status"].startswith("MIRROR-EQUIVALENT to H2")
    assert by["TEST-YAW"]["duplicate_status"].startswith("GEOMETRICALLY EQUIVALENT to H1")


FORBIDDEN = [r"\bH[012]\b", r"orientation_runs", r"predicted_rank", r"\.gcode", r"orientation_metrics",
             r"support_volume_proxy", r"Run [123]\b", r"filament used"]


def block(text, name):
    m = re.search(rf"===== BEGIN {name} =====(.*?)===== END {name} =====", text, re.S)
    assert m, name
    return m.group(1)


def test_mode_II_payload_isolated():
    txt = open(os.path.join(pj.PAYLOAD_DIR, "mode_II_input.json")).read()
    for pat in FORBIDDEN:
        assert not re.search(pat, txt), pat


def test_mode_I_package_isolated():
    brief = block(open(os.path.join(pj.PROMPTS_DIR, "common_task_brief.md")).read(), "COMMON TASK BRIEF")
    p1 = block(open(os.path.join(pj.PROMPTS_DIR, "Mode_I", "initial_prompt.md")).read(), "MODE I PROMPT")
    for txt in (brief, p1):
        for pat in FORBIDDEN + [r"\bS\d{3}\b", r"mode_II_input", r"facets\.csv", r"validated\.stl"]:
            assert not re.search(pat, txt), pat
    files = os.listdir(os.path.join(pj.PROMPTS_DIR, "Mode_I", "drawing_input"))
    assert all(f.lower().endswith(".png") for f in files)


def test_mode_II_prompt_isolated():
    p2 = block(open(os.path.join(pj.PROMPTS_DIR, "Mode_II", "initial_prompt.md")).read(), "MODE II PROMPT")
    for pat in FORBIDDEN + [r"STEPPE_isometric"]:
        assert not re.search(pat, p2), pat


def test_no_fabricated_ai_output():
    for m in ("Mode_I", "Mode_II"):
        for f in ("initial_response.md", "revised_response.md"):
            txt = open(os.path.join(pj.PROMPTS_DIR, m, f)).read()
            if "STATUS: PENDING" not in txt:
                assert "Model name and version" in txt and "PENDING" not in txt.split("Verbatim response")[0], f
    for g in ("AI-I", "AI-II", "FINAL"):
        assert not os.path.exists(os.path.join(pj.GCODE_DIR, f"{g}.gcode")) or \
            os.path.getsize(os.path.join(pj.GCODE_DIR, f"{g}.gcode")) > 100000
