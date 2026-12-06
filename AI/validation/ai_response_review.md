# Review of the initial AI responses (G1 per mode, G2)

**Prepared by Claude Code (assistant) on 2026-12-06. STATUS: APPROVED by Mario and Julissa on 2026-12-06.** Every check below was made against repository data. A team member must confirm this review and sign the G1 (Mode I / Mode II) and G2 rows in `approval_gates.csv`. The assistant does not sign gates.

**Sources:**
- responses: `AI/prompts_and_outputs/Mode_I/initial_response.md` and `Mode_II/initial_response.md`, archived unedited in commit `c152c27`;
- geometry: `AI/geometry_payload/surface_groups.csv`, `geometry_manifest.json`;
- orientation analysis: `AI/orientation_analysis/orientation_metrics.json`;
- slicer evidence for the same orientation: `Gcode/H1.gcode` via `AI/validation/gcode_validation.json`.

## 1. Primary candidates (G2)

| | Mode I (drawing) | Mode II (mesh data) |
|---|---|---|
| Rotation | `[["y", 90]]`, one **Y** click | `[["y", 90]]`, one **Y** click |
| Stated down-facing part direction | [1, 0, 0] (NF1) | [1, 0, 0] (S001 = NF1) |
| Reproduced by `analyze_orientations.py` | yes: NF1 on the bed, stem up; size 75.0 × 50.0 × 50.0 mm; 250 layers; fits | same |
| Bed contact | 2,638.04 mm² planar, centre of mass inside (stable) | same; the AI quoted 2,638.04 mm² and +23.2 mm from the payload, both correct |
| Faces needing support (facet proxy) | FS3 only: 36.6 mm², support-volume proxy 128.6 mm³ | same |
| Profile unchanged | no change proposed; support kept ON | no change proposed; "do not switch support off" |
| Duplicate status | **GEOMETRICALLY EQUIVALENT to H1** | **GEOMETRICALLY EQUIVALENT to H1 and AI-I** |
| Confidence stated by the AI | medium | high |

**Consequence (`AI/slicer_lab_procedure.md`, step 1).** Neither AI candidate is a new experiment. Both reproduce human baseline H1 exactly, with the same click sequence. Record the duplication in `Slicing/orientation_runs.csv` and `revision_log.csv`, and reference the H1 evidence. A confirmation slice may still be run; label it as confirmation.

## 2. Support predictions compared with the slicer evidence for this orientation

H1, the identical orientation, has support markers in the G-code: 0.055 g (18.56 mm of filament) over 18 layers, at z = 41.4–44.8 mm.

| Prediction | Mode I | Mode II | Check |
|---|---|---|---|
| Support only inside FS3 | "Possibly a small support column inside the FS3 cross hole … whether the slicer generates it is uncertain" | Crown sector ±35°, about 36 mm² at z ≈ 44.6–45.0 mm, standing on the lower half of the hole; "or Slicer Lab may bridge it and generate none" | **Correct for both.** The slicer generated a small support inside FS3. The overhang band, computed from the payload as z 44.62–44.98, sits above the G-code support column (41.4–44.8). The difference matches the 1-layer Z gap and the column growing up from the lower hole wall |
| No support on FS1, FS2, U1 | yes | yes | Correct (facet proxy and G-code) |
| FS4 needs no support | yes (vertical, open at the top) | yes (drill-point floor faces up) | Correct |
| Conditional support (NF1 recesses, groove at the boss) | listed as conditional | ruled out from the data | No such features exist. NF1 flatness is 0.000 mm, and S015 is a blend, not an undercut. Mode I correctly marked these as unknowns, not as facts |

## 3. Feature recognition (G1 per mode)

### Mode I (drawing only)

| Claim | Check | Verdict |
|---|---|---|
| FS1–FS4, U1, NF1 located on the drawing | Matches the labels confirmed at G1 | correct |
| Ring around FS4: "possibly a chamfer or counterbore" | It is the 4 mm × 45° chamfer on the stem's outer edge (S013), Ø19.9 → Ø11.9. There is no counterbore | partly correct; the ambiguity was correctly flagged |
| "Concentric rings between boss and flange": fillet, step, ring or groove? | S015 is a concave blend (R2 fillet by area) | ambiguity correctly flagged; not resolved |
| FS3 through or blind? Does it intersect FS4? | Through (spans z ±9.95), and it intersects FS4 | not resolvable from the drawing; correctly listed as uncertain |
| FS4 depth unknown | 20 mm blind hole, 118° drill point | correctly listed as uncertain |
| Fillet at the stem root unknown | None: S003 area 883.28 mm², full annulus 883.57 mm² | correctly listed as uncertain |
| Wall around FS4 "about 7.5 mm" | (19.9 − 5) / 2 = 7.45 mm | correct |
| After Y: flange tip → world −X, flange long axis along the 250 mm axis | R_y(90°) maps part (0, 0, −50) to (−50, 0, 0) | correct |
| No overall dimensions readable (drawing not to scale) | True for the provided input | correct limitation |

### Mode II (structured data)

| Claim | Check | Verdict |
|---|---|---|
| Feature map S001–S016 (teardrop flange, Ø39 boss, Ø19.9 stem, chamfer, blind Ø5 hole, through Ø3.98 hole crossing FS4) | Matches `surface_groups.csv` | correct |
| S015 ≈ R2 concave fillet (399.3 vs 399.15 mm²), S016 ≈ R1 convex edge blend (≈303.7 mm²) | Areas from the payload: 399.15 and 303.68 mm² | consistent; inferred, correctly called "not classified" |
| No fillet at the stem root (S003 full annulus 883.6 mm²) | 883.28 mm² measured, 883.57 mm² theoretical | correct |
| Drill point 118°, 1.5 mm deep | Half-angle 58.99°, 2.5 / tan 59° = 1.50 mm | correct |
| Export-frame overhang 671 mm² | H0 (export frame): 671.07 mm² | correct |
| FS2 at z = 20.0 mm = layer 100 | 0.2 × 100 = 20.0 | correct |
| Alternative candidate (stem end down, Y Y Y): support in the FS4 drill-point cone that cannot be removed | Cone at 59° from vertical > 55° | correct reasoning |
| **"flange tip (part +Z) → world +X"** and "flange tip toward +X" in the human checks | The flange tip is at **part −Z** (brief and payload), so after Y it points to **world −X**. Part +Z → world +X is the rounded R25 end | **ERROR.** It affects only the footprint direction in the check list. Support, contact and layer count are unchanged, because the part is mirror-symmetric about y = 0 and a yaw does not change support. Return it as a correction in the feedback iteration |
| "Payload marks labels VERIFIED but its limitations say PROPOSED until G1" | The limitation sentence is conditional ("until verified at G1 they are PROPOSED"), while the label status is VERIFIED | The AI read a conditional sentence as a contradiction. The wording is a payload weakness: make it status-dependent for future runs. The payload sent in this experiment stays unchanged |

## 4. Observations for Q8 (input representation)

- **Same decision, different confidence and evidence.** Both modes chose the same orientation. Mode I hedged on hidden features (confidence medium); Mode II resolved them from the data (confidence high) and quantified area, contact and support band.
- **Hidden-feature resolution.** Mode II resolved every item that Mode I listed as uncertain: through/blind holes, the hole intersection, the stem-root fillet, the rear-face flatness, and the boss/flange blend.
- **Concrete errors:**
  - Mode II: wrong flange-tip direction after rotation (sign error from mislabelling the tip as part +Z).
  - Mode I: a counterbore offered as an alternative reading of the stem-end chamfer.
  - Neither error changed the recommendation.
- **Agreement with the human baseline.** Both modes independently reproduced the best human run (H1). Neither improved on it, and AI is not assumed to be better.

## 5. Gate status after this review

| Gate | Mode I | Mode II |
|---|---|---|
| G1 per mode (feature recognition checked) | PASS (Mario and Julissa) | PASS (Mario and Julissa); return the tip-direction correction |
| G2 (rotation, envelope, contact, overhang, duplicates) | PASS (Mario and Julissa); duplicate of H1 | PASS (Mario and Julissa); duplicate of H1 |
| G3 (slice, simulate, feedback iteration) | next: confirmation slice, then a feedback prompt with the corrections and this candidate's own slicer results | same |

## 6. Mode I revised response (feedback iteration 1, 2026-12-06)

| Item | Result |
|---|---|
| Orientation | Unchanged: one Y click (still AI-I, so no new run) |
| Confidence | medium → high |
| Use of the feedback | All 8 corrections were taken up. It dropped both conditional support regions and quoted the observed support correctly (0.055 g, z 41.4–44.8 mm, FS3 only) |
| New content | The FS3 → FS4 → FS3 drilling order (debris from FS3 falls into blind FS4); a warning about the thin wall between the FS3 crown and the chamfer; root-fillet mitigation with a matching chamfer on APSD-MILLING |
| Claims checked | FS3 axis at z = 50 − 7.01 ≈ 43.0 mm, correct; the wall at the chamfered end, (11.9 − 5)/2 = 3.45 mm, correct; "Y then Z" gives the same support, correct (yaw only) |
| Still open in its answer | Whether FS4 reaches below the FS2 plane. From the geometry: FS2 is at z = 20 mm and the FS4 drill tip at z = 28.5 mm, so FS4 ends 8.5 mm above the stem root and the root section is solid. This was not supplied in the feedback; it was only answerable from the drawing with dimensions |
| Context | The feedback message said "sliced and simulated" although only slicing and the preview had been done (revision log R012) |

## 7. Mode II revised response (feedback iteration 1, 2026-12-06)

| Item | Result |
|---|---|
| Orientation | Unchanged: one Y click (still AI-II, so no new run) |
| Confidence | high → high |
| Use of the feedback | All 3 corrections were taken up. The flange-tip direction is now correct (R10 tip → world −X, R25 end → +X), and the human check is corrected. It dropped the label-status doubt and the load-escalation gate, but still states the stem-root risk |
| Prediction vs observation | It compared its facet prediction (FS3 crown band z 44.6–45.0, two segments of about 7.4 mm) with the observed support (z 41.4–44.8, 0.055 g) and called it a match. It checked the observed mass itself: 18.6 mm of filament ≈ 44.7 mm³ ≈ 0.055 g at 1.24 g/cm³, which is correct |
| New content | The initial pose as the only orientation family that makes FS3 vertical. It is rejected: line contact on the R10 tip, with the centre of mass 3.7 mm outside it (correct: −9 − (−12.70) = 3.70 mm), and 671 mm² of overhang including FS1, U1 and FS4 |
| Claims checked | Stem axis 25 mm from the +X edge of the footprint, correct; FS2 at z = 20.0 (layer 100), correct |
| Remaining errors | none found |

