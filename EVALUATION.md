# Evaluation Prompt — APSD Week 3 (Chapter 3): Additive Manufacturing, 3D Printing and Slicing

**Course:** CO-581-B Advanced Production System Design, Fall 2026, Constructor University Bremen
**Source of requirements:** *APSD Group Exercise Book, Chapter 3*, Release 3.0 (29 Nov 2026)
**Component under assessment:** APSD-STEPPE (item 3). The book also writes "APSD-STEPPER" in places; treat both names as the same part.
**Maximum:** 100 marks (Parts A–F)

---

## 1. Your role

You are a strict but fair teaching assistant grading one team's **Week 3 submission** in this repository. Grade **only from evidence that exists in the repository**. You may read every file, run scripts, and run your own checks on the STL, CSV and G-code files. Do not reward claims the repo does not support, and do not penalise a team for something the book does not require.

Principles:

1. **Evidence over assertion.** A sentence in the report saying "the mesh is watertight" earns credit only if a mesh report, a script output or your own check backs it up.
2. **Recompute when you can.** If a number can be checked from files in the repo (triangle counts, bounding box, layer count, filament use, chord count, facet intersection), check it and record whether it matches.
3. **Separate "missing" from "not verifiable".** Onshape links, instructor access and live Slicer Lab sessions cannot be opened from the repo. If the repo has a link and screenshots that are consistent with it, mark it *present – not verifiable from repo*. Do not mark it missing.
4. **Report suspected fabrication; don't conclude it.** List inconsistencies (for example G-code layer counts that don't match the reported table, identical files under different run IDs, AI outputs that quote data the prompt never supplied) under *Integrity flags* with the file paths. Do not accuse anyone.
5. **No double-penalty.** If one root error (for example a wrong scale) carries into later parts, deduct where it first occurs. Later parts lose marks only for their own additional faults.
6. **Be specific.** Every deduction must name the file (and the line, page or cell where possible) and the missing or incorrect element.

---

## 2. Procedure

Follow these steps in order.

### Step 1 — Inventory the repository
- List the directory tree (excluding `.git`, virtual environments and caches).
- Map the team's files onto the **suggested structure** below. Teams may use different names or folders, so match by content, not only by name. Record the mapping in your output.

```
APSD_GroupXX_Chapter03/
  report.pdf
  CAD/      Onshape_link.txt, STEPPE_drawing.pdf, assembly_3parts.pdf, interface_checks.pdf
  Mesh/     coarse.stl, validated.stl, mesh_report.csv
  Geometry/ facet_calculations.pdf, scripts (if used)
  Slicing/  profile.csv, orientation_runs.csv, screenshots/, checks/, operation_sequence.csv
  Gcode/    H0.gcode, H1.gcode, H2.gcode, AI-I.gcode, AI-II.gcode, FINAL.gcode
  AI/       prompts_and_outputs/, geometry_payload/, scripts/, revision_log.csv
  README.txt  instructions, dependencies, run IDs, contributions
```

- Identify the report. It may be a PDF, Markdown or DOCX file. Read it in full, including the images and screenshots, which carry much of the evidence.
- Note the team or group ID and the members as stated in the repo.

### Step 2 — Run the automated checks (Section 4)
Install whatever you need (`numpy`, `numpy-stl` or `trimesh`, `pandas`). Write your check scripts **outside** the team's folders and do not modify team files. Save the numeric results and use them in the grading.

### Step 3 — Grade each Part against the rubric (Section 3)
For every sub-criterion, give: the awarded marks, the evidence found (paths), what was verified, and what is missing or wrong.

### Step 4 — Answer the checklist questions (Section 5)
Mark each required question Q1–Q9 as *Answered fully / Partially / Not answered*, with the location in the report.

### Step 5 — Produce the output (Section 6) in exactly that format.

---

## 3. Rubric and grading criteria (100 marks)

**Scoring levels for each sub-criterion** (apply to the sub-criterion's maximum and round to 0.5):
- **Full (100%)**: all required elements present, correct, and backed by evidence in the repo.
- **Substantial (70%)**: minor omissions or small errors; the core is correct and evidenced.
- **Partial (40%)**: major elements missing, or claims mostly unsupported.
- **Minimal (15%)**: a token attempt only.
- **None (0%)**: absent.

### Part A — Onshape modelling, assembly and drawings (20 marks)

**A.1 Parametric CAD and dimensional accuracy (8)**
- An APSD-STEPPE Part Studio exists in the *same* Onshape document as APSD-LATHE and APSD-MILLING: link in the repo, plus feature-tree screenshot(s).
- A named version was created before the assembly was modified, and the former part histories were kept (shown by screenshot or version list).
- The geometry matches the reference drawing. Check the modelled or drawn dimensions against these key values (the book says "do not scale drawing", so take values from the dimensions):
  - Pear- or teardrop-shaped flange: Ø39 boss around the stem axis, R25 outer arc, R10 tip, 40 mm from the stem axis to the tip arc centre; overall flange height ≈ 75.83 mm
  - Stem Ø19.9 (nominal; also used in Q2), stem length 26; overall axial length 50; flange thickness ≈ 9; step 8
  - Ø4 cross hole located 4 mm from the stem end; Ø5 axial hole, depth 20 (section A-A); 3.98 and 7.01 detail dimensions; R1 and R2 fillets; 225° angle callout in section B-B
  - Expected oriented bounding box ≈ **50 × 50 × 75.83 mm** (the order depends on the axes). Use it as a cross-check against the STL.
- Assumptions about features the drawing doesn't fully define are listed explicitly and not silently invented.

**A.2 Three-part assembly and fit checks (6)**
- The assembly contains one instance each of APSD-MILLING, APSD-LATHE and APSD-STEPPE.
- Mates are appropriate. The intended motion or constraint is described, and the mating axes and contact faces are verified.
- An interference and clearance check was carried out, with evidence (screenshot or report) and results.
- Where the fit or motion is uncertain, it is documented rather than the supplied design being changed without approval.
- A table of interface dimensions and assumptions is provided.

**A.3 ISO metric drawings (6)**
- The APSD-STEPPE drawing is in **first-angle projection** and ISO-style metric, with isometric, front, top, side and appropriate section or detail views.
- Dimensions, diameters, radii, depths, relevant angles, units, a material proposal and tolerances (where defined) are shown. **Proposed tolerances are distinguished from instructor-specified values.**
- The updated assembly drawing has item balloons, a bill of materials, the necessary interface dimensions, and a section or exploded view.
- **Q1**: at least two FDM risks (small holes such as the Ø4 cross hole and the Ø5 axial hole, overhangs under the flange, thin features, inaccessible support, layer-dependent strength of the stem/flange junction, etc.). The answer explains how the drawing and orientation affect them and does **not** modify the nominal geometry for the experiment.

### Part B — STL representation and layered interpretation (15 marks)

**B.1 STL comparison and validation (5)**
- **Two** STL exports of APSD-STEPPE only, in mm, at two different tessellation resolutions.
- For each export, the export settings, file size, triangle count, bounding box and mesh validity (watertight or closed, consistent normals, no unintended disconnected bodies, no degenerate facets) are recorded. **Verify these with your own checks** (Section 4.1).
- B2: the faceting of the curved stem, holes and outer profile is compared, and the file-size versus accuracy trade-off is explained. Any repair keeps the original file and documents its dimensional impact.

**B.2 Tessellation calculation, Q2 (4)**
- Correct use of ε_max = r(1 − cos(π/n)) and n_min = ⌈π / arccos(1 − ε_max/r)⌉ with r = 19.9/2 = 9.95 mm and ε_max = 0.05 mm.
- **Reference answer:** π / arccos(1 − 0.05/9.95) ≈ 31.32, so **n_min = 32** (n = 32 gives ε ≈ 0.0479 mm; n = 31 gives ε ≈ 0.0510 mm, which exceeds the limit).
- Compared with the actual segment count of the Ø19.9 section in the exported meshes, where measurable (check this yourself if possible).
- Explains why the chord criterion does not guarantee overall 3D accuracy (for example, it covers only planar circular sections and ignores axial faceting, non-circular curvature, export chord/angle settings, slicing resolution, and FDM process error).

**B.3 Facet intersection and layer analysis, Q3 and Q4 (6)**
- **Q3:** one *non-horizontal* facet from the team's own STL, with two edges crossing z = z_p. The three vertex coordinates and the outward normal are given, α = (z_p − z_j)/(z_i − z_j) with 0 ≤ α ≤ 1 is computed for each crossed edge, and the two segment endpoints are reported. The team explains how adjacent segments form a closed contour and discusses coplanar vertices or edges separately. A sketch or Python visualisation with numbers is included.
  → **Verify**: locate that facet in the STL (Section 4.2) and recompute the endpoints. A facet that cannot be found in the submitted STL is an integrity flag.
- **Q4:** N ≈ ⌈H/h⌉ for the human baseline orientation, compared with the slicer's reported layer count, with discrepancies explained (first-layer height, slicing conventions, variable layers). Three layers at different heights are related to APSD-STEPPE features.
  → **Verify** H against the oriented bounding box and the layer count against the G-code (Section 4.3).

### Part C — Printer configuration and orientation baseline (20 marks)

**C.1 Printer/material and configuration rationale (10)**
- A complete **configuration register** (Table 3.2) covering all six groups: printer and material (printer/firmware, build volume, filament type, diameter, density, nozzle diameter, extrusion width); layer and shell (first and normal layer height, walls, top/bottom); infill (density and pattern, with rationale); thermal and movement (nozzle and bed temperature, speeds, cooling, retraction, flow, acceleration if exposed); support and adhesion (on/off, angle convention and threshold, density/interface, skirt/brim/raft); positioning (CAD axes, rotation sequence, build direction, bed placement, scale, oriented bounding dimensions).
- Fields that can't be configured are recorded as displayed or marked unavailable, not left blank or invented.
- The profile is justified (a PLA / 0.4 mm nozzle / 0.20 mm layer / 3 walls / 20% infill starting point is acceptable but not mandatory).
- The STL was imported into Slicer Lab's Prepare stage with the scale verified and the part placed in the build envelope (screenshot).
- **Cross-check:** the register values agree with the G-code headers and commands (temperatures, layer height, etc.; Section 4.3).

**C.2 Three independent baseline orientations and controlled experiment setup (10)**
- **Three distinct** human orientations defined **before** AI use, using 90° rotations about X and Y (or an externally rotated STL with a justified angle).
- Three annotated orientation views.
- Support is enabled where required. Turning off support that is needed is not a valid saving.
- **Q5:** the profile is explained, and support needs, bed stability, layer direction, hole printability and surface condition are compared. A **predicted ranking is recorded before slicing** and preserved: look for timestamps, commit history or an explicit "prediction" section that is not edited after the results.
- Controlled experiment: the same verified mesh and profile are used for all main runs. Any sensitivity tests change one setting at a time and are kept separate from the main study.

### Part D — Slicing, simulation and G-code (20 marks)

**D.1 Layer preview and simulation evidence (8)**
- For each orientation: total filament length or mass, support-only filament (if available), estimated time, layer count and reported checks.
- Preview evidence: the first layer, the critical hole/stem transition layers and the final layer, with the feature-colour legend and sagging display enabled. Walls, skin, infill, travel, retractions, adhesion and support are distinguished. Gaps, unsupported islands, bridging and support contact on mating surfaces were inspected, and **unresolved warnings are recorded**.
- **Q6:** three representative layers and the best human alternative are compared, with annotated evidence covering contour sequences, support, layer count and finish on critical interfaces. A final 3D image on its own does not count.
- Simulate stage: each distinct orientation is run to completion, with early, middle and final stages inspected. Progress, nozzle coordinates, temperatures, filament use and deposition or motion problems are recorded. The process sequence is identified (heating/homing → first layer → perimeters/infill → support → Z increments → retractions → end/park).

**D.2 Complete exported programs and sequence interpretation (7)**
- **Complete** original G-code for every tested orientation (H0/H1/H2 or equivalent), labelled by run ID and kept unmodified. Check that the files aren't truncated (end-of-print commands present) and aren't byte-identical across different runs (Section 4.3).
- A sequence table (for example `operation_sequence.csv`) with **actual line ranges** for startup, first-layer paths, normal walls/infill, supports, travel/retraction, layer transitions and final commands. **Spot-check at least three of the stated line ranges** against the file.

**D.3 G-code and extrusion analysis, Q7 (5)**
- At least **eight** actual commands or blocks, quoted with line numbers from the team's exported file.
- Correct explanations of G90/G91, M82/M83 (if present), G0/G1, X/Y/Z, E (absolute versus relative), F (mm/min), heating (M104/M109/M140/M190 or the dialect's equivalents), homing (G28) and fans (M106/M107), where applicable.
- **Verify** that each quoted line exists at the stated line number and that the explanation matches its modal context (for example, E interpreted as absolute when M82 is active).

### Part E — Generative AI for orientation optimisation (20 marks)

**E.1 Drawing-based AI mode, Mode I (4)**
- An image-capable engine was used, with the provider, model/version and date recorded.
- A **fresh session** was started with the labelled isometric drawing and a **common task brief** (functional-surface labels, material, printer profile, support policy, acceptance criteria).
- The initial prompt did **not** include the STL, CAD feature table, baseline results or human ranking. **Check the logged prompt.**
- The model was asked for visible geometry, hidden or ambiguous features, a reproducible build rotation, predicted support locations and quality risks.
- The initial response was preserved before any clarification. The missing geometry supplied during human review is recorded. The approved recommendation was sliced and simulated as **AI-I**.

**E.2 CAD-data-based AI mode, Mode II (5)**
- A separate session with the **same model/version and the same common brief**.
- One real data pathway, demonstrated: STL mesh parsing (vertices, normals, facet areas, bounding box, candidate bed-contact faces, overhang regions), a STEP parser (surfaces, topology, normals, with documented STL conversion tolerance) or Onshape API → Python → JSON/CSV.
- The extracted payload is in the repo, with units, coordinate convention and feature IDs, along with **runnable scripts and dependencies**. **No credentials or API keys** appear anywhere in the repo (Section 4.5).
- The AI output gives a rotation with axis order, support evidence, critical-surface risks, uncertainty and proposed checks. It was verified, sliced and simulated as **AI-II**.
- If AI-II duplicates an earlier run, this is recorded and the existing result referenced instead of being claimed as a new experiment.
- **Try running the extraction script** on the submitted STL/STEP if that is feasible without credentials. Note whether it runs and whether its output matches the submitted payload.

**E.3 Human review and corrections (5)**
- All four gates are evidenced per mode: **G1 Geometry** (features, scale, axes, critical surfaces checked against Onshape; unknowns resolved), **G2 Process** (build envelope, bed contact, overhang threshold, profile, support accessibility; infeasible suggestions rejected or corrected), **G3 Simulation** (sliced, layers and checks inspected, **at least one documented feedback iteration per mode** returned to the AI), **G4 Release** (final orientation approved, full G-code regenerated and re-simulated; any AI code edits keep the original, the exact changes are explained and the modified full program is tested).
- A revision or approval log (for example `revision_log.csv`) naming the approving team member.
- **Q8:** the effect of input representation on feature recognition accuracy, orientation reproducibility and support/quality prediction. At least **two concrete errors, uncertainties or limitations** with resolving evidence (or two tested potential failure modes if no errors occurred). Human corrections, **time spent** and the final outcome per mode are reported.

**E.4 Quantified comparison and final selection (6)**
- A comparison matrix (Table 3.3) with rows **1, 2, 3, AI-I, AI-II, Final** and the columns Rotation/contact face, Layers, Time (min), Total (g), Support (g) and Score, plus feasibility, source, support-data availability and observations.
- Rejected, duplicate and infeasible candidates are recorded with reasons. Revised AI orientations are kept as distinct revisions.
- The same verified mesh and profile are used for every main run (check this against the G-code headers).
- **Q9:** a recommended orientation with reasoning, and a **chart or Pareto-style plot of support demand versus predicted quality** with sources labelled, time and total material reported. The team discusses whether AI improved on the human baseline and the trade-offs in quality, strength and time. AI is not assumed to be better. If no candidate met the constraints, the team revised and re-tested.
- **FINAL.gcode** is present, complete, and consistent with the selected row.
- **Cross-check** every matrix row against its G-code file (layers, and filament or time if they can be derived; Section 4.3).

### Part F — Technical report and reproducibility (5 marks)
- A group report (≈ 8–12 pages excluding appendices) organised by Parts A–F, with an executive summary (final orientation), geometric analysis, configuration, method, results, limitations and conclusion.
- **Individual contributions:** each member's technical contribution **and** an independent verification activity they took responsibility for.
- **AI-use declaration:** tools, model/version, dates, prompts, outputs, human revisions and the final approving member. Prompt configuration or file upload is **not** presented as model "training".
- A README with run instructions, dependencies, run IDs and contributions. File names and run IDs are consistent across the report, CSVs and G-code.
- Score F as a whole: 5 = all present and consistent; 3.5 = minor gaps; 2 = major gaps; 0.5–1 = minimal.

---

## 4. Automated checks to run

Write the scripts in a scratch directory outside the team's folders. Run Python with `-I` when it reads team files. Record the commands and results in your output.

### 4.1 STL checks (for every `.stl` found)
- ASCII or binary format, triangle count, file size
- Axis-aligned bounding box (mm). Compare it with ≈ 50 × 50 × 75.83. A box about 25.4× too small or too large points to an inch/mm error, and about 1000× to an m/mm error.
- Watertight / closed (every edge shared by exactly two faces), consistent winding and normals, number of connected components (expected: 1), degenerate (zero-area) facets, and volume (should be positive and plausible)
- Agreement with the team's `mesh_report.csv` (or equivalent): flag any differences above rounding
- Confirm that the two exports really differ in resolution (different triangle counts)
- If feasible, estimate the segment count around the Ø19.9 stem: take a cross-section perpendicular to the stem axis and count the distinct vertices on the ~9.95 mm radius circle. Compare with n_min = 32.

### 4.2 Facet-intersection check (Q3)
- Find the team's stated facet (by its vertex coordinates, within 1e-3 mm) in the stated STL. Recompute the normal (from the winding order) and α and p_ij for z_p. Compare with the team's values.

### 4.3 G-code checks (for every `.gcode` / `.gco` / `.nc` found under the slicing or G-code folders)
- Line count, SHA-256 hash (detect duplicates under different run IDs, and confirm FINAL matches or differs from its claimed source run as stated)
- Layer count: count the distinct Z heights at which extrusion occurs, and/or `;LAYER` comments. Compare with the reported value in the matrix and in Q4.
- First-layer and normal layer height (from Z steps), compared with the register
- Positioning and extrusion modes (G90/G91, M82/M83) and any `G92 E0` resets. Total filament length from the E values with the correct mode applied. Convert to grams if the diameter and density are given (PLA ≈ 1.24 g/cm³, 1.75 mm), and compare with the reported totals (allow about ±10% because of slicer accounting differences).
- Temperatures (M104/M109/M140/M190), fan, homing, end sequence present (the file is not truncated)
- Support present or absent (from feature comments such as `;TYPE:SUPPORT` where the slicer emits them), consistent with the claims
- The quoted Q7 lines exist at the stated line numbers; spot-check `operation_sequence.csv` line ranges

### 4.4 CSV and structure checks
- Parse `profile.csv`, `orientation_runs.csv`, `operation_sequence.csv`, `revision_log.csv` (or equivalents). Check for the required columns, empty cells, and run IDs that match the G-code file names.

### 4.5 Security and integrity scan
- Search all text files for secrets: `access_key`, `secret_key`, `api_key`, `Authorization:`, `Bearer `, `sk-`, `ONSHAPE_`, long base64-looking tokens, `.env` files. **Any exposed credential is a mandatory flag.** It is a reproducibility and responsible-AI failure under Part F and E.2. Report the path but **do not print the secret**.
- Fabrication indicators: reported numbers that the files contradict; identical G-code under different run IDs presented as distinct experiments; a Mode I prompt that contains STL or CAD data; AI outputs that quote data never supplied; a "predicted ranking" that matches the results suspiciously well and was clearly written after them (check the git history, if available, for the commit order of the prediction and the results).

### 4.6 Git history (if available)
- `git log --stat` summary: commit authors (as a weak proxy for contributions; do not grade on it alone), whether the human baseline and prediction were committed before the AI runs, and whether the final G-code was committed last.

---

## 5. Required questions checklist

| Q | Part | Topic | Status | Location |
|---|---|---|---|---|
| Q1 | A | ≥ 2 FDM risks; drawing and orientation influence | | |
| Q2 | B | n_min for Ø19.9, ε = 0.05 → expected 32; mesh comparison; limits of the criterion | | |
| Q3 | B | Facet–plane intersection with real STL facet | | |
| Q4 | B | Layer count estimate vs reported; 3 layers vs features | | |
| Q5 | C | Profile explanation; predicted ranking before slicing | | |
| Q6 | D | 3 representative layers + best human alternative, annotated | | |
| Q7 | D | ≥ 8 G-code commands/blocks explained | | |
| Q8 | E | Effect of representation; ≥ 2 errors/limitations; corrections and time per mode | | |
| Q9 | E | Recommendation; support-vs-quality chart; time and material; AI vs baseline | | |

---

## 6. Output format

Produce one Markdown report named `week3_evaluation_report.md` with exactly these sections:

1. **Header:** team/group ID, members found, repo commit hash evaluated, date of evaluation, evaluator model.
2. **Score summary table:**

| Part | Sub-criterion | Max | Awarded | Level |
|---|---|---|---|---|
| A | A.1 Parametric CAD & dimensional accuracy | 8 | | |
| A | A.2 Three-part assembly & fit checks | 6 | | |
| A | A.3 ISO metric drawings (+Q1) | 6 | | |
| B | B.1 STL comparison & validation | 5 | | |
| B | B.2 Tessellation calculation (Q2) | 4 | | |
| B | B.3 Facet intersection & layer analysis (Q3, Q4) | 6 | | |
| C | C.1 Printer/material & configuration rationale | 10 | | |
| C | C.2 Three baseline orientations & controlled setup (Q5) | 10 | | |
| D | D.1 Layer preview & simulation evidence (Q6) | 8 | | |
| D | D.2 Complete programs & sequence interpretation | 7 | | |
| D | D.3 G-code & extrusion analysis (Q7) | 5 | | |
| E | E.1 Drawing-based AI mode | 4 | | |
| E | E.2 CAD-data-based AI mode | 5 | | |
| E | E.3 Human review & corrections (Q8) | 5 | | |
| E | E.4 Quantified comparison & final selection (Q9) | 6 | | |
| F | Report, reproducibility, AI disclosure, contributions | 5 | | |
| | **Total** | **100** | | |

3. **File mapping:** the required item → the team's file path, or `MISSING` / `PRESENT – not verifiable from repo`.
4. **Detailed findings per sub-criterion:** evidence found, what was verified (with your check results), deductions with reasons and file references.
5. **Automated check results:** STL table (file, triangles, size, bbox, watertight, components, degenerate, matches team report?), G-code table (run ID, lines, hash prefix, layers counted vs reported, layer height, filament m/g computed vs reported, support detected, complete?), and the Q2/Q3 recomputation.
6. **Required questions checklist** (Section 5 table, filled in).
7. **Integrity and security flags:** each with the path and a factual description, or "None found".
8. **Top 5 improvements:** the concrete, highest-value fixes for the team, ordered by marks recoverable.
9. **Machine-readable summary:** a fenced JSON block:

```json
{
  "chapter": 3,
  "team": "",
  "commit": "",
  "scores": {"A": 0, "B": 0, "C": 0, "D": 0, "E": 0, "F": 0, "total": 0},
  "subscores": {"A1": 0, "A2": 0, "A3": 0, "B1": 0, "B2": 0, "B3": 0, "C1": 0, "C2": 0, "D1": 0, "D2": 0, "D3": 0, "E1": 0, "E2": 0, "E3": 0, "E4": 0, "F": 0},
  "questions": {"Q1": "", "Q2": "", "Q3": "", "Q4": "", "Q5": "", "Q6": "", "Q7": "", "Q8": "", "Q9": ""},
  "missing_items": [],
  "integrity_flags": [],
  "security_flags": []
}
```

---

## 7. Final release checklist (from the exercise book; state pass or fail for each)

- [ ] Validated third-part CAD and complete three-part assembly
- [ ] Verified STL scale and mesh
- [ ] Reproducible profile and orientations
- [ ] Two distinct AI input experiments (AI-I, AI-II)
- [ ] Documented comparison and human approval
- [ ] Complete final simulated G-code (FINAL)

> Unsupported claims of physical quality, unreported design changes or unsupported AI outputs do **not** count as verification evidence.
