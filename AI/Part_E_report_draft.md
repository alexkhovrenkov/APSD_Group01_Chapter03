# Part E – Generative AI for orientation optimisation (DRAFT)

> **Draft status (2026-12-04).** The computational pipeline is complete. It has been tested and run on the repository data. The AI sessions, Slicer Lab runs of AI candidates, human gates and final selection have **not** been carried out. Every finding that depends on them is marked **[PENDING]**. Do not replace these markers with expected results.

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

- **Engine:** [PENDING – provider, model and version string, dates; `AI/prompts_and_outputs/session_log.md`].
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

**Findings:**

- [PENDING] Initial response (`Mode_I/initial_response.md`).
- [PENDING] Corrections at G1/G2.
- [PENDING] AI-I slicing result.
- [PENDING] Feedback iteration and revision.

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

**Findings:**

- [PENDING] Initial response.
- [PENDING] Corrections.
- [PENDING] AI-II result; duplicate check against H0–H2 (`analyze_orientations.py` → `duplicate_status`).
- [PENDING] Feedback iteration.

## 5. Human-in-the-loop verification

The gates G1–G4 are tracked per mode in `AI/validation/approval_gates.csv`, and the events in `AI/revision_log.csv`.

**Items the pipeline raised for G1:**

1. The flange height is 75.00 mm in the STL and the team drawing, but 75.83 mm in the instructor reference drawing.
2. The cross-hole axis is 7.01 mm from the stem end. The "4" in the side view matches the 4 mm × 45° chamfer.
3. The drawing's title block says inches, while the values are in mm.
4. The functional-surface labels were proposed by the assistant and need verification in Onshape.

Gate outcomes, approving members, intervention counts and times: [PENDING – `approval_gates.csv`, `effort_log.csv`].

## 6. Quantitative comparison

`Slicing/comparison/orientation_comparison.csv/.md` holds Table 3.3. Time is the slicer estimate including heating, total mass comes from the slicer footer, and support mass from `;TYPE:SUPPORT` extrusion.

| Run | Rotation / contact | Layers | Time (min) | Total (g) | Support (g) | Score |
|---|---|---|---|---|---|---|
| 1 (H0) | none / arm tip | 375 | 184.3 | 29.85 | 4.68 | [PENDING] |
| 2 (H1) | Y / flange rear face | 250 | 122.4 | 23.51 | 0.055 | [PENDING] |
| 3 (H2) | X / flange rim | 250 | 156.2 | 26.74 | 1.48 | [PENDING] |
| AI-I | [PENDING] | | | | | |
| AI-II | [PENDING] | | | | | |
| Final | [PENDING] | | | | | |

**Independent checks.** For H0–H2 the layer counts, masses and times were re-derived from the G-code, and all match the team table (`Slicing/comparison/crosscheck.csv`). The predicted bed-contact footprints fall inside the G-code first-layer extents, which confirms that the rotation convention matches Slicer Lab's. The geometric support proxy ranks the human runs in the same order as the measured support.

**Quality scores.** `AI/validation/quality_rubric.md` is a PROPOSED rubric that awaits team approval. The Pareto plot (`support_vs_quality.png`) is generated only when approved scores exist [PENDING].

**Differences.** These are computed against the feasible human run with the lowest support, H1: [PENDING].

## 7. Final orientation selection

[PENDING – the decision, the approving member, and `Gcode/FINAL.gcode` regenerated and re-simulated.]

## 8. Limitations and lessons learned

**Known now:**

- The STL carries no units, tolerances or design intent.
- Surface types are inferred, and fillets remain UNKNOWN.
- The overhang and support proxy are facet-based predictions, not slicer support.
- Slicer Lab has no automation interface, so runs are manual.
- The functional-surface roles are partly assumed (FS2, U1).

Lessons learned: [PENDING].

### Q8 – effect of input representation

The answers to these questions are [PENDING]. Each must cite the response files, the G1/G2 records, the slicer evidence and the measured effort:

- feature-recognition accuracy;
- reproducibility of the rotation;
- reliability of the support/quality predictions;
- at least two concrete errors or limitations, with the evidence that resolved them;
- human corrections, time spent and final outcome per mode.

### Q9 – recommendation

[PENDING]

- Which orientation is recommended, and why?
- Did AI improve on H1? AI is not assumed to be better.
- What are the trade-offs between support, quality, strength and time? Use the charts in `Slicing/comparison/`.
