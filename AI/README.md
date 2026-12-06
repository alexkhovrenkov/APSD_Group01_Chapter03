# Part E – Generative AI for orientation optimisation (APSD-STEPPE)

This folder holds the computational and experimental infrastructure for Part E (book §3.7, rubric E.1–E.4). Three things are in it:

- the scripts and the data they produce;
- the two isolated AI experiment packages;
- the human-in-the-loop records.

**Experimental status (2026-12-06): complete.**

- G1 passed.
- Mode I and Mode II sessions and one feedback iteration each are done (Claude Opus 5.5, High). Both recommend one Y click, which is geometrically equivalent to H1.
- Confirmation slices `Gcode/AI-I.gcode` and `AI-II.gcode` are byte-identical to `H1.gcode`.
- The one-Y-click program was simulated to completion (screenshots in `Slicing/screenshots/AI-I/`).
- G3 passed (Julissa).
- Quality scores: H1 = AI-I = AI-II 6/10, H2 5, H0 4 (Julissa and Alexei Khovrenkov).
- G4 passed (Alexei Khovrenkov and Julissa): final orientation one Y click; `Gcode/FINAL.gcode` is byte-identical to H1.
- Open: one Mode I G1 recording row needs a named approver; the team still has to confirm the lessons learned and the Q8/Q9 wording.

The review of the AI answers is in `validation/ai_response_review.md`; the findings are in `Part_E_report_draft.md`.

## Layout

| Path | What it is |
|---|---|
| `scripts/` | Python pipeline: `extract_geometry.py`, `analyze_surfaces.py`, `analyze_orientations.py`, `analyze_gcode.py`, `compare_orientations.py`, `prepare_mode_I_drawing.py`, `build_session_packets.py`, `run_pipeline.py`, shared `geom_core.py` / `project.py`, `config/orientations.json`, `tests/` |
| `geometry_payload/` | Mode II data. `mesh_validation.json`, `facets.csv` (26,124 facets, IDs `F00000…`), `vertices.csv`, `surface_groups.csv` (IDs `S001…S016`), `facet_surface_map.csv`, `geometry_manifest.json` (full), **`mode_II_input.json`** (compact AI payload, 22.6 kB), `functional_surfaces.json` (human annotation, **PROPOSED**) |
| `prompts_and_outputs/` | `common_task_brief.md`, `Mode_I/` (prompt, drawing input, response templates), `Mode_II/` (prompt, response templates), **`session_packets/`** (ready-to-paste message + single attachment per mode, `HOW_TO_RUN.md`), `session_log.md`, protocol `README.md` |
| `orientation_analysis/` | Geometric predictions for every orientation in `config/orientations.json`. **Not for the AI sessions** |
| `validation/` | **`G1_checklist.md`**, `approval_gates.csv` (G1–G4), `quality_rubric.md` + `quality_scores.csv` (PROPOSED/PENDING), `effort_log.csv`, `gcode_validation.csv/.json`, `test_results.txt`, `logs/` |
| `revision_log.csv` | Every event: prompt, response, human correction, approval |
| `slicer_lab_procedure.md` | Manual Slicer Lab procedure, plus the platform conventions read from its source |
| `../Slicing/comparison/` | Table 3.3 matrix (`orientation_comparison.csv/.md`), `crosscheck.csv`, charts |

## Install (macOS, no paid services)

```bash
cd APSD_Group01_Chapter03
python3 -m venv .venv
.venv/bin/pip install -r AI/scripts/requirements.txt
```

Tested with Python 3.13.12, numpy 2.5.5, scipy 1.18.1, matplotlib 3.11.2, pymupdf 2.2 and pytest 9.2.0. The exact versions of the last run are in `AI/validation/logs/environment.json`.

## Commands

All commands are run from the repository root with `.venv/bin/python` (or with the venv activated).

| Task | Command |
|---|---|
| Whole workflow + tests + logs | `python AI/scripts/run_pipeline.py --tests` |
| Extract and validate geometry | `python AI/scripts/extract_geometry.py` |
| Surfaces, manifest, Mode II payload | `python AI/scripts/analyze_surfaces.py` |
| Mode I drawing input | `python AI/scripts/prepare_mode_I_drawing.py` |
| Session packets (paste-ready) | `python AI/scripts/build_session_packets.py` |
| Test suite | `python -m pytest AI/scripts/tests -v` |
| Analyse all configured orientations | `python AI/scripts/analyze_orientations.py` |
| Analyse one candidate ad hoc | `python AI/scripts/analyze_orientations.py --rot "x:90,z:90" --run-id TEST` (Slicer Lab clicks: `--rot "x,z"`) |
| Export a rotated STL | `python AI/scripts/analyze_orientations.py --rot "x:-30" --run-id AI-II --export-stl Slicing/rotated_stl` |
| Validate G-code | `python AI/scripts/analyze_gcode.py` (all `Gcode/*.gcode`) or `… Gcode/AI-I.gcode` |
| Regenerate table + charts | `python AI/scripts/compare_orientations.py` |

## Conventions (used everywhere, identical to Slicer Lab)

**Units.** Millimetres. The STL stores none. The mm interpretation is verified against three sources: the drawing dimensions, `Mesh/mesh_report.csv`, and the Slicer Lab Prepare panel (75.0 × 50.0 × 50.0 mm, 46.69 cm³ at 100 %). See `units_verification` in `mesh_validation.json`.

**Part frame.** This is the STL export frame:

- the stem axis lies along X, with the stem end at x = −50 and the flange rear face at x = 0;
- the flange tip points towards −Z;
- the centre of mass is at (−12.70, 0.00, −4.81) mm.

**Rotations.**

- Right-handed; a positive angle is counter-clockwise when you look from +axis towards the origin.
- *Extrinsic*: each rotation is about the fixed world axis, applied in the listed order, so R = Rₙ…R₁.
- Every click of Slicer Lab's "Rotate 90°" button does exactly this. I checked it in the Slicer Lab source, where each click computes `rot = zp(axis, 90) · rot`.
- After rotating, the part is centred on the bed and its lowest point is placed at Z = 0.

**Overhang criterion.**

- The support angle θ = 55° is measured from vertical (`Slicing/profile.csv`).
- A facet with outward normal n leans φ = asin(−n_z) from vertical. It needs support when φ > θ, i.e. n_z < −sin 55° = −0.8192.
- Why: a slicer supports a layer region that extends more than h·tan θ beyond the layer below it, and a plane leaning φ steps out by h·tan φ per layer.
- Facets whose highest vertex is below 0.05 mm are counted as bed contact, never as overhang. This is the same rule as Slicer Lab's overhang display.

**Bed-contact candidates.** These are the supporting planes of the convex hull, with planar contact area and the signed distance from the centre-of-mass projection to the support polygon (stability).

**Duplicates.**

- Two orientations are *geometrically equivalent* when they map the same part-frame direction to +Z (they differ only by a rotation about the build axis).
- They are *mirror-equivalent* when the up-vectors are mirror images about a verified symmetry plane. The mesh is mirror-symmetric about y = 0: maximum nearest-neighbour deviation 0.39 mm.

## What was extracted from `Mesh/validated.stl`

SHA-256 `8ec4e235…b137be`, last changed in commit `bab86c5`.

| Measurement | Value |
|---|---|
| Format, size | binary STL, 1,306,284 B, 26,124 triangles, 13,060 welded vertices |
| Validity | watertight, consistent winding, outward normals, 1 component, 0 degenerate facets, genus 2 |
| Bounding box | 50.000 × 49.999 × 75.000 mm |
| Volume, area | 46,691.60 mm³, 10,438.09 mm² |
| Cross-check | every compared field equals `Mesh/mesh_report.csv` |

**Surface groups (automatic).** 16 groups. Their areas sum to the total mesh area.

- **6 planes:**
  - flange rear face S001, 2,638 mm²;
  - flange front face S002 (x = −10);
  - shoulder S003 (x = −20, the FS2 candidate);
  - two flange flanks S004/S005 (normal (0, ±0.927, −0.375));
  - stem end face S006 (x = −50).
- **4 convex cylinders:**
  - stem Ø19.900 (FS1), x −46…−20;
  - boss Ø39.0 (U1);
  - flange arc Ø50 (R25);
  - flange tip Ø20 (R10, axis at z = −40).
- **2 holes:**
  - axial Ø5.0, x −50…−30 (FS4);
  - cross hole Ø3.98 along Z, axis at x = −42.99 (FS3).
- **2 cones:**
  - 45° chamfer at the stem end, x −50…−46;
  - 59° drill point at the bottom of the axial hole.
- **2 CURVED_OTHER regions** (UNKNOWN; consistent with the R1/R2 fillets).

**Planar bed-contact candidates.**

| Face | Contact area | Stability (centre-of-mass margin) |
|---|---|---|
| Flange rear face S001 | 2,638 mm² | stable, +23.2 mm |
| Stem end face S006 | 91.6 mm² | stable, +1.1 mm |
| Flank planes S004/S005 | 334 mm² each | unstable, −3.4 mm: the stem overhangs |

**Points for the G1 gate:**

- The flange height is 75.00 mm in the STL and the team drawing, but 75.83 mm in the instructor reference drawing.
- The cross-hole axis is 7.01 mm from the stem end face. The team drawing's section A-A shows 7.01. The "4" in the side view is consistent with the 4 mm × 45° chamfer, whereas `EVALUATION.md` reads it as the hole position.
- The title block of `CAD/STEPPE_drawing.pdf` says "inches".

## Validation of the conventions against the existing human runs

`Slicing/comparison/crosscheck.csv` compares the team's `orientation_runs.csv` with values derived independently from the G-code. Layers, total grams, support grams and time all match for H0, H1 and H2.

The predicted bed-contact footprints lie inside the G-code first-layer extents. For H1 they are inset by 0.21 mm, about half a line width. So the rotation and placement conventions reproduce Slicer Lab.

The geometric support proxy ranks H1 (128.6 mm³) < H2 (9,765 mm³) < H0 (18,174 mm³). This is the same order as the measured support filament: 0.055 g < 1.48 g < 4.68 g. The proxy is still not a measurement.

## Next steps for the team

See `AI/prompts_and_outputs/README.md` and `AI/slicer_lab_procedure.md`.

1. G1: work through `AI/validation/G1_checklist.md` (labels, leader positions on the drawing, the discrepancies above).
2. Approve or edit the quality rubric.
3. Freeze the brief.
4. Run Mode I and Mode II in fresh sessions with the same model, pasting from `prompts_and_outputs/session_packets/` (`HOW_TO_RUN.md`).
5. G2: run `analyze_orientations.py` on each candidate.
6. G3: slice, simulate and export `AI-I` / `AI-II`, then do one feedback iteration per mode.
7. G4: select, regenerate and simulate `FINAL`.
8. After each step, run `python AI/scripts/run_pipeline.py --tests` and commit.
