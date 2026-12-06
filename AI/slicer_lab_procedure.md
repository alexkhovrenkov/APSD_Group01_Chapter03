# Slicer Lab procedure for AI candidates (AI-I, AI-II, revisions, FINAL)

**Platform:** https://mohammadrezaconstructor.github.io/slicer/

## Automation decision

I inspected the public page source on 2026-12-04. Slicer Lab is a single client-side web app (three.js; the slicer runs in a Web Worker). It has **no documented API, command line or URL parameters** for loading a mesh, setting a rotation or exporting G-code; every step goes through the browser UI.

Driving that UI with a headless browser would be fragile and would not be the documented workflow. I therefore did not automate it. Every candidate is processed **manually** with the steps below, so the screenshots are genuine evidence of the run.

## How Slicer Lab transforms the part (read from its source code)

- **Rotate 90° X/Y/Z:**
  - Each click applies R = R_axis(+90°) · R_current. That is a right-handed rotation about the **fixed** world axis, with clicks applied in order (extrinsic).
  - Matrices: R_x = [[1,0,0],[0,0,-1],[0,1,0]], R_y = [[0,0,1],[0,1,0],[-1,0,0]], R_z = [[0,-1,0],[1,0,0],[0,0,1]].
  - **Reset** returns to the identity matrix and 100 % scale.
- **Placement after every change:** the part's XY bounding box is centred on the bed (125, 105). Its lowest point is moved to Z = 0.
- **Overhang highlight:**
  - A facet is shown red when asin(−n_z) > overhang angle, and orange when it is within 15° of the threshold.
  - Facets whose highest vertex is below 0.05 mm are treated as bed contact.
- **Layers:** the first layer is at the first-layer height, and further layers are added while z + h/2 < part height. For a 50 mm part that gives 250 layers; for 75 mm, 375.

`AI/scripts/analyze_orientations.py` uses exactly these conventions, so its predicted dimensions and layer counts can be compared with the Prepare panel.

## Per-candidate steps

The run ID is `AI-I`, `AI-II`, `AI-I-R1`, … or `FINAL`.

1. **Duplicate check.** Add the candidate to `AI/scripts/config/orientations.json` and run `python AI/scripts/analyze_orientations.py`.
   - If its `duplicate_status` is `GEOMETRICALLY EQUIVALENT to Hx`, record the duplication in `Slicing/orientation_runs.csv` (observations column) and in `AI/revision_log.csv`, and reference the existing Hx evidence. Do not claim a new experiment.
   - You may still slice it to confirm, but label it as a confirmation run.
2. **Fresh page.** Open Slicer Lab in a new browser tab (default settings). Select printer **Prusa i3 MK3S+** and profile **Normal 0.20 mm**.
3. **Settings.** Choose **All settings** and enter every value from `Slicing/profile.csv`. The values most often changed by mistake:
   - support **ON**;
   - overhang angle **55**, placement **Everywhere**, density **15 %**, roof **2**, XY **0.7**, Z **1**;
   - 3 walls, 5 top / 4 bottom, 20 % gyroid, 215/60 °C, skirt.

   Take a screenshot of the support panel: `Slicing/screenshots/<RUN>/<RUN>_0_settings.png`.
4. **Load the mesh.** Click **Open file…** and select `Mesh/validated.stl`. Confirm that the panel shows 26,124 triangles, 46.69 cm³ and scale 100 %.
5. **Rotate.** Click **Reset**, then click the Rotate buttons in exactly the listed order (for example `X` then `Z`).
   - Compare **Size** with `dims_mm` from `analyze_orientations.py`; they must match to 0.1 mm.
   - For a non-90° rotation, run `python AI/scripts/analyze_orientations.py --rot "<seq>" --run-id <RUN> --export-stl Slicing/rotated_stl`, open that STL instead, and record this in the observations.
   - Screenshot: `<RUN>_1_prepare.png`.
6. **Slice.** Click **Slice**. Record from the bottom bar or Preview:
   - print time;
   - filament (m and g);
   - layers;
   - every warning message, verbatim.

   Screenshot the checks/summary panel: `Slicing/checks/<RUN>_checks.png` and `<RUN>_time_plastic.png`.
7. **Preview.** Turn on the feature-colour legend and the sagging display. Take screenshots of:
   - layer 1 (`<RUN>_2_preview_layer001.png`);
   - the critical transition layers for the FS3 cross hole, the FS4 axial hole and the stem/boss junction (`<RUN>_3_preview_transition.png`, more if needed);
   - the final layer (`<RUN>_4_preview_layerNNN.png`);
   - any lines printed in mid-air (`<RUN>_5_preview_overair.png`).

   Note support contact on FS1/FS2/U1, unsupported islands, bridging over FS3/FS4, and gaps.
8. **Simulate.** Run the simulation to completion and take screenshots at the start, early, middle and end (`<RUN>_6…9_sim_*.png`). Note the nozzle coordinates, temperatures, filament use and any motion or deposition problems.
9. **Export.** In the G-code stage, download the complete, unmodified program and save it as `Gcode/<RUN>.gcode`. Do not edit it.
10. **Record and analyse.**
    - Fill in the `<RUN>` row of `Slicing/orientation_runs.csv`: rotation (click order), contact face, build height, feasible, layers, time (min, incl. heating, matching the H0–H2 rows), total g, support g (G-code value), length, warnings, observations.
    - Then run:

      ```
      python AI/scripts/analyze_gcode.py
      python AI/scripts/compare_orientations.py
      ```

    - Check `Slicing/comparison/crosscheck.csv` for MISMATCH or INCONSISTENT rows. They usually mean a wrong click order or a wrong profile value.

## FINAL

Repeat steps 2–9 for the approved orientation, with the accepted configuration, and save the result as `Gcode/FINAL.gcode`. Slicer Lab is deterministic, so FINAL may be byte-identical to the run it reproduces; `analyze_gcode.py` reports this (`byte_identical_to`) and it should be stated in the report.
