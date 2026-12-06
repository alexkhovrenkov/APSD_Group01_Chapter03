# Part E – Generative AI for orientation optimisation (DRAFT)

> **Draft status (2026-12-06).** All experimental steps and gates G1–G4 are complete, and their results are reported below. Still open for the team: confirming the drafted lessons learned and the Q8/Q9 wording.

## 1. Research objective and experimental design

**Question.** How does the geometric input representation affect a generative AI's build-orientation recommendation for APSD-STEPPE?

**Objective.** Minimise sacrificial support filament while protecting the functional surfaces, assembly fit and expected print quality (book §3.7).

**Four candidate sources are compared:**

1. the human baselines H0–H2 (Parts C/D);
2. Mode I: an AI given an isometric drawing;
3. Mode II: an AI given structured mesh data;
4. the final human-approved orientation.

Slicer Lab is the authority for deposition paths, time and material. The geometric analysis only predicts.

```mermaid
flowchart LR
  A[Onshape CAD<br/>CAD/Onshape_link.txt] --> B[STL export<br/>Mesh/validated.stl]
  A --> C[Drawing PDF<br/>CAD/STEPPE_drawing.pdf]
  C --> D[prepare_mode_I_drawing.py<br/>labelled isometric PNG]
  B --> E[extract_geometry.py<br/>validation + facets.csv]
  E --> F[analyze_surfaces.py<br/>surface groups, bed-contact planes,<br/>mode_II_input.json]
  H[functional_surfaces.json<br/>human labels G1] --> F
  H --> BR[common_task_brief.md]
  D --> M1[Mode I session<br/>fresh, same model]
  F --> M2[Mode II session<br/>fresh, same model]
  BR --> M1
  BR --> M2
  M1 --> G2[G2: analyze_orientations.py<br/>envelope, contact, overhang, duplicates]
  M2 --> G2
  G2 --> SL[Slicer Lab<br/>slice + simulate, fixed profile]
  SL --> GC[Gcode/AI-I, AI-II .gcode]
  GC --> AG[analyze_gcode.py]
  SL -->|G3 observed issues| FB[feedback iteration<br/>revised response]
  FB --> M1
  FB --> M2
  AG --> CMP[compare_orientations.py<br/>Table 3.3 + charts]
  CMP --> G4[G4: approval<br/>FINAL.gcode regenerated]
```

## 2. AI engine and controlled conditions

- **Engine:** Anthropic Claude Opus 5.5, effort setting High, in both modes. Sessions on 2026-12-06, operated by Julissa (`AI/prompts_and_outputs/session_log.md`). Each session was a separate incognito chat, so no memory or project files were available. The assistant that built the pipeline (Claude Code) is the same model family. It did not take part in the sessions; it only prepared the frozen packets beforehand and reviewed the archived answers afterwards.
- **Same in both modes:**
  - the frozen common brief (`AI/prompts_and_outputs/common_task_brief.md`): printer/material profile from `Slicing/profile.csv`, support ON with 55° measured from vertical, coordinate convention, functional-surface labels FS1–FS4/U1/NF1, acceptance criteria and output schema;
  - the model and version;
  - a fresh session.
- **Different between modes:** only the geometric input.
- **Isolation:** neither initial session receives baseline results, rankings, the other mode's output or the orientation analysis. the tests `test_mode_I_package_isolated`, `test_mode_II_payload_isolated` and `test_mode_II_prompt_isolated` in `AI/scripts/tests/test_pipeline_outputs.py` verify this automatically.
- **Mesh and profile:** one verified mesh (SHA-256 `8ec4e235…`) and one profile are used for every run. The profile summary line, machine limits and temperature commands are identical in the H0–H2 G-code headers (`AI/validation/gcode_validation.json`).

## 3. Mode I – drawing interpretation

**Input.** The isometric view only. It is cropped as vector graphics from `CAD/STEPPE_drawing.pdf` at 300 dpi, and the functional-surface labels are overlaid: `AI/prompts_and_outputs/Mode_I/drawing_input/STEPPE_isometric_labelled.png`, made by `AI/scripts/prepare_mode_I_drawing.py`.

**Prompt.** `Mode_I/initial_prompt.md`. It asks for:

- visible and hidden/ambiguous features;
- a reproducible rotation (axes, angles, order, Slicer Lab clicks);
- bed contact;
- support locations;
- risks to functional surfaces and holes;
- strength risks;
- uncertainties and checks.

**Findings** (review in `AI/validation/ai_response_review.md`, §1–3 and §6):

- **Initial response** (`Mode_I/initial_response.md`, archived unedited in commit `c152c27`):
  - one Y click: NF1 on the bed, stem up;
  - confidence medium;
  - the axis mapping was correct, including the flange tip going to world −X.
- **What it could not resolve from the drawing:** whether the holes are through or blind and whether they intersect, the FS4 depth, the stem-root fillet, the flatness of the rear face, and the boss/flange blend. It listed all of these as uncertainties and turned the related support into *conditional* items rather than inventing geometry.
- **Error:** it offered a counterbore as one reading of the stem-end ring, which is actually the 4 mm × 45° outer chamfer.
- **Support prediction:** "possibly a small support column inside FS3". This is correct (see §6).
- **G1/G2:** approved by Mario and Julissa. At G2 the candidate is *geometrically equivalent to H1*, so it is not a new experiment.
- **AI-I slicing:** `Gcode/AI-I.gcode` is byte-identical to `H1.gcode`: 250 layers, 122.4 min, 23.51 g, 0.055 g support inside FS3 only.
- **Feedback iteration** (14:12–14:14):
  - We supplied 8 geometric facts from CAD and the slicer results. The original incognito chat had been closed, so the conversation was replayed in a new chat.
  - The orientation was kept; confidence went to high.
  - It added a drilling order (FS3 → FS4 → FS3) to clear support debris from the blind FS4.
  - One question stayed open: whether FS4 reaches the stem root. It does not; it ends 8.5 mm above it.

## 4. Mode II – geometry extraction pipeline and findings

**Pipeline.** `extract_geometry.py` → `analyze_surfaces.py`. It reads the STL read-only and recomputes normals from the winding. It checks watertightness, winding, components and degenerate facets, and cross-checks every value against `Mesh/mesh_report.csv`: all fields match.

**Segmentation.** The mesh is split into 16 surface groups:

- 6 planes;
- 4 convex cylinders: stem Ø19.900, boss Ø39.0, flange arcs R25/R10;
- 2 holes: axial Ø5.0, cross hole Ø3.98 along Z;
- 2 cones: a 45° chamfer and a 59° drill point;
- 2 unclassified fillet regions, reported as UNKNOWN.

**Bed-contact candidates.** These are the convex-hull planes:

| Face | Contact area | Centre-of-mass margin |
|---|---|---|
| Flange rear face | 2,638 mm² | +23.2 mm |
| Stem end face | 91.6 mm² | +1.1 mm |
| Flank planes | 334 mm² each | −3.4 mm (unstable) |

**Payload.** `mode_II_input.json`, 22.6 kB. It aggregates the 26,124 facets into groups; the full facet data is kept in `facets.csv`. Units, frame, IDs and limitations are included (`AI/geometry_payload/`).

**Findings** (review §1–3 and §7):

- **Initial response:**
  - one Y click: S001/NF1 on the bed, stem up;
  - confidence high.
- **Hidden features:** it resolved every item Mode I had to leave open. FS3 is a through hole crossing FS4; FS4 is a 20 mm blind hole with a 118° drill point; the stem root has no fillet (S003 is a full annulus); the blends are R2/R1 by area. Its reconstructed volume (≈46.7 cm³) matches the mesh.
- **Support prediction:** it quantified the FS3 crown band (z 44.6–45.0 mm, two segments of about 7.4 mm) and named the S014 drill-point support for the stem-end-down alternative. Both are correct.
- **Error:** it labelled the flange tip as part +Z, so it stated that the tip points to world +X after the rotation. The correct direction is −X. This affects only the footprint description; support, contact and layers are unchanged.
- **It also flagged a weakness in our payload wording:** the label-status limitation sentence is conditional, and the AI read it as contradicting the VERIFIED status.
- **G1/G2:** approved by Mario and Julissa. The candidate is *geometrically equivalent to H1 and AI-I*.
- **AI-II slicing:** byte-identical to H1 and AI-I.
- **Feedback iteration** (14:19–14:23):
  - It corrected the tip direction and compared its facet prediction with the observed support (a match).
  - It checked the observed mass itself: 18.6 mm of filament ≈ 0.055 g.
  - It added the initial pose as the only family with FS3 vertical, and rejected it (line contact with the centre of mass 3.7 mm outside it, plus 671 mm² of overhang including FS1, U1 and FS4).

## 5. Human-in-the-loop verification

The gates G1–G4 are tracked per mode in `AI/validation/approval_gates.csv`, and the events in `AI/revision_log.csv`.

**Items the pipeline raised for G1:**

1. The flange height is 75.00 mm in the STL and the team drawing, but 75.83 mm in the instructor reference drawing.
2. The cross-hole axis is 7.01 mm from the stem end. The "4" in the side view matches the 4 mm × 45° chamfer.
3. The drawing's title block says inches, while the values are in mm.
4. The functional-surface labels were proposed by the assistant and need verification in Onshape.

**Gate outcomes** (`AI/validation/approval_gates.csv`):

| Gate | Outcome |
|---|---|
| G1 common | PASS 2026-12-06, Ezgi Kutlu and Alexei Khovrenkov. Onshape confirmed every dimension and the 75.00 mm flange height (the STL was kept). FS2 and U1 set to CRITICAL, NF1 to LOW. The rubric was approved |
| G1 per mode, G2 | PASS, Mario and Julissa |
| G3 | Sliced, exported (byte-identical to H1) and simulated to completion: 2:02:26, 7.88 m / 23.5 g, no motion or deposition problems visible (`Slicing/screenshots/AI-I/AI-I_6…9`). Feedback iterations archived. PASS, Julissa |
| G4 | PASS 2026-12-06, Alexei Khovrenkov and Julissa. Final orientation: one Y click. `FINAL.gcode` was exported and simulated |

**Human interventions and effort** (operator-reported, `effort_log.csv`):

| | Mode I | Mode II |
|---|---|---|
| AI session time (initial + feedback) | 2 + 2 min | 4 + 4 min |
| Human verification | about 23 min | about 18 min |
| **Total** | **about 27 min** | **about 26 min** |
| Facts supplied in feedback | 8 (CAD geometry, pose/size, and a note that loads are unspecified) | 1 correction + 2 clarifications |

The verification times are the team's estimates, reported afterwards. Mode II was verified second, when the team already knew the procedure, so its shorter time is at least partly a learning effect. The shared G1 preparation was not timed.

**Deviations** (`AI/revision_log.csv`):

- R009: the incognito chats were closed, so there is no raw export, and the feedback was replayed in a new chat.
- R012: the Mode I feedback said "sliced and simulated" before the Simulate step had been run. The Mode II wording was corrected before sending.

## 6. Quantitative comparison

`Slicing/comparison/orientation_comparison.csv/.md` holds Table 3.3. Time is the slicer estimate including heating, total mass comes from the slicer footer, and support mass from `;TYPE:SUPPORT` extrusion.

| Run | Rotation / contact | Layers | Time (min) | Total (g) | Support (g) | Score |
|---|---|---|---|---|---|---|
| 1 (H0) | none / arm tip | 375 | 184.3 | 29.85 | 4.68 | 4 |
| 2 (H1) | Y / flange rear face | 250 | 122.4 | 23.51 | 0.055 | 6 |
| 3 (H2) | X / flange rim | 250 | 156.2 | 26.74 | 1.48 | 5 |
| AI-I | Y / flange rear face | 250 | 122.4 | 23.51 | 0.055 | 6 (= H1) |
| AI-II | Y / flange rear face | 250 | 122.4 | 23.51 | 0.055 | 6 (= H1) |
| Final | Y / flange rear face | 250 | 122.4 | 23.51 | 0.055 | 6 (= H1) |

**Independent checks.** For H0–H2 the layer counts, masses and times were re-derived from the G-code, and all match the team table (`Slicing/comparison/crosscheck.csv`). The predicted bed-contact footprints fall inside the G-code first-layer extents, which confirms that the rotation convention matches Slicer Lab's. The geometric support proxy ranks the human runs in the same order as the measured support.

**Quality scores** (rubric approved at G1; scored by Julissa and Alexei Khovrenkov on 2026-12-06; `AI/validation/quality_scores.csv`, `quality_scoring_worksheet.md`):

| Run | Q1 bed | Q2 support access | Q3 FS1/FS2/U1 | Q4 holes | Q5 strength | Total /10 |
|---|---|---|---|---|---|---|
| H0 | 0 | 0 | 1 | 1 | 2 | 4 |
| H1 = AI-I = AI-II | 2 | 1 | 2 | 1 | 0 | **6** |
| H2 | 1 | 0 | 1 | 1 | 2 | 5 |

- **Q3 was corrected after the first pass, and this changed the ranking.** First-pass totals were H0 5, H1 4 and H2 6/5 (Julissa/Alexei), so H1 was lowest. The assistant pointed out that Q3 did not match the rubric wording and stated which values the wording implied (H1: 2; H0 and H2: 1 or 0). The scorers confirmed a mix-up and gave H0 1, H1 2, H2 1. The corrected Q3 values are therefore not independent of the assistant.
- The assistant's scoring guide also said beforehand that H1 would probably do well except on Q5, so the scores should be read as guided judgement, not blind scoring.
- Their only disagreement was H2 Q3 (2 vs 1) in the first pass; they agreed on 1.
- AI-I and AI-II were not scored separately, because their G-code is identical to H1's.
- In `Slicing/comparison/support_vs_quality.png`, H1 = AI-I = AI-II has both the least support and the highest score, so no other run beats it on both axes.
- H1 loses its points on Q5 (strength) and on the FS3 support (Q2, Q4).

**Differences against H1** (the feasible human run with the lowest support): **zero** for both AI modes. Their G-code is byte-identical to H1's (`analyze_gcode.py` → `byte_identical_to`), so time, material, support and layers are the same. Against H0 and H2, the AI orientation saves 4.62 g and 1.43 g of support and 61.9 and 33.8 min of print time.

## 7. Final orientation selection

**Decision (G4, 2026-12-06, approved by Alexei Khovrenkov and Julissa): one Y click.** The flange rear face NF1 is on the bed and the stem is vertical. This is the H1 orientation, which both AI modes reproduced independently.

**Reasons:**

- Least support of all candidates: 0.055 g, only inside the through hole FS3, where drilling removes it.
- No support or bed contact on the critical surfaces FS1, FS2 and U1.
- Largest and most stable bed contact: 2,638 mm², with the centre of mass 23.2 mm inside the contact polygon.
- Shortest print time (122.4 min) and least material (23.51 g).
- Highest quality score (6/10).

**Known risk.** The layer interfaces cross the sharp stem root (FS1/FS2 corner, z = 20 mm). The assignment specifies no stem loads, so the risk is recorded here rather than traded for support on the critical surfaces. If loads are specified later, re-evaluate this choice, or add a root fillet in the design.

**Suggested post-processing** (from the AI revisions; not yet reviewed by the team):

1. Drill FS3 through at Ø4 to remove the support.
2. Clear debris from the blind FS4 and ream it to Ø5 × 20 mm.
3. Deburr the FS3/FS4 intersection.
4. Gauge FS1 in the APSD-MILLING eye.

**Final program.** `Gcode/FINAL.gcode` was exported from Slicer Lab with the accepted configuration and simulated to completion: 2:02:26, 7.88 m / 23.5 g, head parked and heaters off (`Slicing/screenshots/FINAL/`). It is byte-identical to `H1.gcode`, `AI-I.gcode` and `AI-II.gcode` (`analyze_gcode.py` → `byte_identical_to`), as expected from a deterministic slicer with identical input. No AI-edited G-code was produced or released.

## 8. Limitations and lessons learned

**Known now:**

- The STL carries no units, tolerances or design intent.
- Surface types are inferred, and fillets remain UNKNOWN.
- The overhang and support proxy are facet-based predictions, not slicer support.
- Slicer Lab has no automation interface, so runs are manual.
- The functional-surface roles are partly assumed (FS2, U1).

- The incognito chats left no raw transcript (deviation R009).

**Lessons learned** (*draft by the assistant, from the project records; the team should confirm or edit*):

1. **Structured data made the AI's answer better founded, not different.** Both inputs gave the same orientation. The mesh data, however, let the AI resolve hidden features itself, while in the drawing mode those features stayed unknown until humans supplied them. For a simple prismatic part the drawing was enough to choose the orientation; for verification, the data was far better.
2. **An AI that sounds confident still needs human checks.** Mode II stated "high" confidence and still had a sign error in the pose (the flange-tip direction). The geometric re-check at G2 caught it.
3. **Archive before you touch anything.** Committing each response unedited before reviewing it gave a clean audit trail. Closing incognito chats without exporting them lost the raw transcripts (R009), so next time: screenshot first, close later.
4. **Wording in prompts matters.** Our own feedback template said "simulated" before the simulation had been run (R012), and a conditional sentence in the payload was read as a contradiction. Both were assistant-side wording errors, so prompt text needs the same review as data.
5. **Rubrics need a calibration pass.** Q3 was mixed up in the first pass (its values mirrored Q5, strength). A short check of the scores against the rubric wording fixed it. The correction moved H1 from the lowest to the highest total, so the ranking is sensitive to how one criterion is read. Next time, agree on the meaning of each criterion before scoring.
6. **Deterministic tools make duplicates provable.** Byte-identical G-code turned "the AI matched H1" from a claim into evidence. It also showed that, for this part, the AI did not improve on the best human orientation.

### Q8 – effect of input representation

*Draft based on the evidence. The team should check the wording.*

- **Same decision, different grounds.** Both representations led to the same orientation (one Y click), and that orientation equals the best human baseline H1. The representation changed *how well-founded* the answer was, not *which* orientation was chosen.
- **Feature recognition.**
  - Mode II identified all 16 surface groups correctly, including the hidden features, and verified them with area arithmetic.
  - Mode I identified the visible features and labels correctly, but could only list the hidden ones as uncertain. It made one misreading (a possible counterbore).
- **Reproducibility of the rotation.** Both gave an exact, reproducible click sequence. `analyze_orientations.py` reproduced both, and the slicer output equals H1 byte for byte. Mode II added numeric pose checks (size, centre-of-mass margin), but one of them was wrong: the tip direction.
- **Reliability of predictions.**
  - Both predicted support only in FS3, which is correct.
  - Mode II also predicted its height band, which matches the G-code support z-range.
  - Mode I hedged with conditional support regions that do not exist.
  - Neither predicted dimensional accuracy. Both said so.
- **Concrete errors and how they were resolved:**
  1. Mode II's flange-tip direction (+X instead of −X). Resolved with the payload frame definition and R_y(90°); corrected by the AI in iteration 1.
  2. Mode I's counterbore reading. Resolved with the CAD chamfer (S013).
  3. Mode I's open question about FS4 reaching the stem root. Resolved from the geometry: FS2 at z = 20 mm, FS4 tip at z = 28.5 mm.
  4. A pipeline weakness that Mode II exposed: the conditional label-status sentence in the payload.
- **Human effort and outcome.**
  - Mode I was given 8 facts plus its slicer results; its confidence rose from medium to high. Mode II already had most of the geometry in its payload.
  - Mode II needed one correction.
  - Human verification took about 23 min for Mode I and 18 min for Mode II, much longer than the AI sessions (4 and 8 min). Total effort was therefore almost the same: about 27 and 26 min.
  - The team attributes the faster Mode II check to already knowing the procedure, so the 5 min difference is not evidence that mesh data is quicker to verify.
  - Final outcome per mode: the same orientation as H1.

### Q9 – recommendation

*Draft. The recommendation becomes final only at G4 (team approval and `FINAL.gcode`).*

**Candidate for G4: one Y click** (flange rear face NF1 on the bed, stem vertical). This is H1 = AI-I = AI-II.

- **Support:** 0.055 g, the lowest of all runs, and only inside the through hole FS3, where drilling removes it.
- **Functional surfaces:** no support or bed contact on FS1, FS2 or U1.
- **Time and material:** the shortest print time (122.4 min) and the least material (23.51 g).

**Did AI improve on H1? No.** Both modes reproduced H1 independently; neither found a better orientation. The AI's added value was in the analysis:

- a post-processing order for FS3/FS4;
- an explicit argument that the FS3 support cannot be avoided without moving support onto FS1 and U1;
- a flag for the strength risk at the sharp stem root.

**Trade-off.** The layers run perpendicular to the stem, so bending or pull-out at the sharp FS1/FS2 corner (z = 20 mm) is carried by interlayer bonds. Avoiding this would need the stem horizontal (H2-type), which costs about 27× the support (1.48 g), support on FS1/U1/FS4, and 33.8 min more. Without specified loads, the support-first objective favours the Y orientation. On the approved rubric, H1 = AI-I = AI-II scores 6/10, against 5 (H2) and 4 (H0). Its only zero is Q5 (strength); H0 and H2 score 2 there but 0 on support access.
