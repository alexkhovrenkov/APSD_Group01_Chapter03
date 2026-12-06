# Predicted-quality rubric for APSD-STEPPE orientations

**Status: APPROVED by the team on 2026-12-06 (Ezgi Kutlu and Alexei Khovrenkov). Proposed by Claude Code (assistant) on 2026-12-04.**
I found no quality-scoring method in the repository or in the exercise book. Book §3.7.4 / Table 3.3 asks for a "Score" column and Q9 asks for "predicted quality", but neither defines how to score. Until a team member approves this rubric (set `rubric_status` = `APPROVED` in `quality_scores.csv`, and record the approval in `approval_gates.csv`), `compare_orientations.py` reports every score as PENDING and does not draw the support-vs-quality plot.

## Scoring rules

- Five criteria. Each one gets 0, 1 or 2 points, so the total runs from 0 to 10.
- Score a run from its **evidence**: Slicer Lab preview/simulation screenshots, the checks screenshot, the G-code, and `AI/orientation_analysis/orientation_metrics.json`.
- Score every run (human and AI) the same way, ideally with two team members scoring independently. When they disagree, record both scores and the agreed value.
- Never adjust a score to make a candidate win.
- The score is a *prediction* of print quality. It is not a measured property of a physical print.

| # | Criterion | 2 points | 1 point | 0 points | Evidence |
|---|---|---|---|---|---|
| Q1 | Bed stability and first-layer adhesion | Planar contact; the centre of mass is inside the contact polygon | Small or line contact that support/skirt stabilises; no tipping warning | Point contact or tipping risk; first layer mostly support | `bed_stability`, first-layer screenshot (`*_2_preview_layer001.png`) |
| Q2 | Support accessibility and removability | No support, or only easily reached external support | Some support in recesses or holes, still removable | Support trapped in holes or enclosed regions, or support that cannot be removed | Preview screenshots, `;TYPE:SUPPORT` z-range from `analyze_gcode.py` |
| Q3 | Protection of functional surfaces FS1/FS2/U1 (verified labels only) | No support contact and no bed contact on FS1/FS2/U1; FS1 is built as a round contour (stem axis vertical) | Minor support or bed contact on FS1/FS2/U1, or FS1 axis horizontal (layer stair-stepping on the mating cylinder) | Support covers a large part of FS1, FS2 or U1 | `functional_surfaces_*` fields in `orientation_metrics.json` and the preview |
| Q4 | Hole printability (FS3 cross hole, FS4 axial hole) | Both hole axes vertical, or horizontal holes with clean bridging and no sagging in the preview | One hole horizontal with sagging, or internal support needed | Holes distorted or blocked by support | Transition-layer screenshots, sagging display |
| Q5 | Layer-dependent strength (stem/flange junction) | Layers parallel to the stem axis at the junction (bending load on the stem not carried across layer interfaces) | Mixed or oblique | Layer interfaces perpendicular to the stem axis exactly at the stem root, where the bending moment is largest | Build direction compared with the stem axis |

Q5 has a known trade-off with Q3: a vertical stem gives a round FS1 contour but puts layer interfaces across the stem root. The rubric records this conflict; it does not hide it.

## Approval record

| Field | Value |
|---|---|
| Approved by | Ezgi Kutlu and Alexei Khovrenkov |
| Date | 2026-12-06 |
| Changes made before approval | 2026-12-06: U1 added to Q3 after it was verified CRITICAL in Onshape (approved with the rubric) |
