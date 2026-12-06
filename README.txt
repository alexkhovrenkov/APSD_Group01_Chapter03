APSD-STEPPE: 3D PRINTING, SLICING AND AI-ASSISTED ORIENTATION
=============================================================
Course:      CO-581-B Advanced Production System Design, Fall 2026
             Constructor University Bremen
Submission:  Chapter 3 group report, Team01
Instructor:  Prof. Dr. Omid Fatahi Valilai
Repository:  https://github.com/alexkhovrenkov/APSD_Group01_Chapter03

Start with report.pdf. This file explains what is in the archive, how to
repeat the work, and who did what.


1. RESULT
---------
Recommended orientation: one click on "Rotate 90 deg: Y" in Slicer Lab. The
flange rear face is on the bed and the stem points up.

  250 layers | 122.4 min | 23.51 g PLA | 0.055 g support

Final program: Gcode/FINAL.gcode
The part was sliced and simulated. It was not physically printed.


2. FOLDERS
----------
  report.pdf   Group report
  CAD/         Onshape link, part drawing, assembly drawing, fit checks
  Mesh/        coarse.stl, validated.stl (used for all runs), mesh report
  Geometry/    Facet calculations, Part B figures and scripts
  Slicing/     Slicer profile, run results, G-code line table, checks,
               comparison table and charts, screenshots
  Gcode/       One complete G-code program per run
  AI/          Part E: prompts, AI answers, geometry data, scripts, approval
               records and revision log. Details are in AI/README.md


3. RUN IDS
----------
The run IDs are the same in the report, the CSV files and the G-code names.

  Run    Source                Rotation     Layers  Time     Total    Support
                                                    (min)    (g)      (g)
  -----  --------------------  -----------  ------  -------  -------  -------
  H0     Human baseline        none           375    184.3    29.85    4.68
  H1     Human baseline        Y, 90 deg      250    122.4    23.51    0.055
  H2     Human baseline        X, 90 deg      250    156.2    26.74    1.48
  AI-I   AI, drawing only      Y, 90 deg      250    122.4    23.51    0.055
  AI-II  AI, CAD data          Y, 90 deg      250    122.4    23.51    0.055
  FINAL  Approved by the team  Y, 90 deg      250    122.4    23.51    0.055

H1, AI-I, AI-II and FINAL have byte-identical G-code. Both AI modes chose the
same orientation as H1, so AI-I and AI-II are confirmation runs, not new
experiments.


4. HOW TO REPEAT THE SLICING
----------------------------
Slicer Lab runs in the browser: https://mohammadrezaconstructor.github.io/slicer/

  1. Prepare: open Mesh/validated.stl at 100 % scale. The size must read
     50.0 x 50.0 x 75.0 mm.
  2. Enter the settings from Slicing/profile.csv. Main values: Prusa i3 MK3S+,
     PLA, 0.4 mm nozzle, 0.20 mm layers, 3 walls, 20 % gyroid infill,
     215/60 deg C, support ON, 55 deg measured from vertical.
  3. Rotate the part as shown in section 3.
  4. Click Slice, inspect Preview, run Simulate to the end, then export the
     G-code.


5. HOW TO RUN THE SCRIPTS
-------------------------
Needed: Python 3 (tested with 3.13) and internet access for the first install.
No paid services, accounts or API keys are needed. Run everything from this
folder.

Install (macOS / Linux):

  python3 -m venv .venv
  source .venv/bin/activate
  pip install -r AI/scripts/requirements.txt -r Geometry/scripts/requirements.txt shapely

Part E, full pipeline with 82 tests (about 1 minute):

  python AI/scripts/run_pipeline.py --tests

Part B, mesh check:

  python Geometry/scripts/mesh_check.py Mesh/coarse.stl Mesh/validated.stl --out mesh_report_check.csv

Part B, figures:

  python Geometry/scripts/make_partB_figures.py Mesh/coarse.stl Mesh/validated.stl figures_check

Part D, filament per feature in a G-code file:

  python Geometry/scripts/gcode_scan.py Gcode/H1.gcode

The Part E pipeline rewrites its own output files and adds a log in
AI/validation/logs/. It does not change the STL or G-code files.


6. DEPENDENCIES
---------------
  Part E scripts:  numpy, scipy, matplotlib, pymupdf, pytest
  Part B scripts:  numpy, scipy, matplotlib, trimesh, networkx, shapely

Tested versions for Part E: numpy 2.5.5, scipy 1.18.1, matplotlib 3.11.2,
pymupdf 2.2, pytest 9.2.0.


7. CONTRIBUTIONS
----------------
G1 to G4 are the human approval gates. The signed record is
AI/validation/approval_gates.csv.

  Alexei Khovrenkov
    Work:      CAD assembly, drawing, slicing
    Verified:  dimensions and labels in Onshape (G1), quality scores,
               final release (G4)

  Julissa Michelle Barahona Nuñez
    Work:      AI pipeline and verification
    Verified:  AI answers (G1, G2), simulation (G3), quality scores,
               final release (G4)

  Ezgi Ceren Kutlu
    Work:      CAD of APSD-STEPPE, drawing, documentation
    Verified:  dimensions, units and labels in Onshape (G1)

  Mario Enrique Iraheta Lopez
    Work:      report, validation of the AI results
    Verified:  AI answers (G1, G2)


8. AI USE
---------
Claude Opus 5.5 (effort High) was used for the Mode I and Mode II sessions on
6 December 2026. Claude Code was used for the Part E pipeline and prompts, for
reviewing the AI answers, and for drafting and checking parts of the report
and this README. The full declaration is in report.pdf, section 7.1. Prompts
and answers are in AI/prompts_and_outputs/.


9. NOTES
--------
- Some screenshots in Slicing/screenshots/ are WebP images with a .png name.
  If your image viewer cannot open one, drag it into a web browser.
- The G-code files are large (about 80 MB together) and may open slowly.
