<!--
COMMON TASK BRIEF - identical text for Mode I and Mode II (book §3.7.1/§3.7.2).
Version: 1.1 (2026-12-06): FS2/U1/NF1 roles verified in Onshape. Prepared by Claude Code (assistant). STATUS: FROZEN after G1 (2026-12-06). Commit hash recorded in session_log.md. Do not edit.
Before use: the team verifies the functional-surface labels (G1) and the profile values, then
freezes this file (record the git commit hash in session_log.md). Do not edit it between the
two sessions. Everything between the BEGIN/END markers is pasted verbatim into both sessions.
-->

===== BEGIN COMMON TASK BRIEF =====

## Task

You are assisting with the additive-manufacturing process planning of a single part, **APSD-STEPPE**. It is item 3 of a three-part assembly with APSD-LATHE and APSD-MILLING. The part will be printed by FDM (filament deposition) in the teaching slicer "Slicer Lab". Please recommend a **build orientation**.

**Engineering objective:**
1. Minimise sacrificial support filament.
2. While doing so, protect the functional surfaces listed below, assembly compatibility and the expected print quality.

Material use and print time are secondary criteria. Turning support off where it is needed is **not** an acceptable way to save material.

## Fixed printer and material configuration (do not change)

| Item | Value |
|---|---|
| Printer profile | Prusa i3 MK3S+ (Slicer Lab), build volume 250 x 210 x 210 mm |
| Material | PLA, filament diameter 1.75 mm, density 1.24 g/cm3 |
| Nozzle and line width | Nozzle 0.4 mm; line width 0.45 mm (first layer 0.42 mm) |
| Layers | Layer height 0.20 mm; first layer 0.20 mm |
| Walls | 3 walls; 5 top layers; 4 bottom layers |
| Infill | 20 % gyroid |
| Temperatures | Nozzle 215 °C; bed 60 °C |
| Cooling | Fan 100 % from layer 2 |
| Support | Support ON, placement "Everywhere", density 15 %, 2 roof layers, XY gap 0.7 mm, Z gap 1 layer |
| Overhang threshold | **55° measured from vertical** (0° = vertical wall, 90° = horizontal ceiling). Surfaces leaning more than 55° from vertical are supported; this equals 35° from horizontal. |
| Bed adhesion | Skirt, 1 line, 2 mm distance (no brim, no raft) |
| Scale | 100 % (the part is modelled in millimetres) |

## Coordinate convention (part frame = the frame in which the part is first loaded into the slicer)

- Right-handed X, Y, Z frame. **+Z is up**, i.e. the build direction away from the bed.
- In the initial, unrotated pose:
  - the stem axis is horizontal and lies along X;
  - the stem end (with the axial hole) points towards −X;
  - the flat flange rear face faces +X;
  - the long axis of the flange runs along Z, with the narrow flange tip pointing down (−Z);
  - Y completes the right-handed frame.
- **Available rotations in Slicer Lab:** the buttons "Rotate 90°: X / Y / Z".
  - Each click rotates the part by +90° about the **fixed** world axis (right-handed; positive means counter-clockwise when you look from the positive end of the axis towards the origin).
  - Clicks are applied in the order made (extrinsic sequence).
  - After every rotation Slicer Lab centres the part on the bed and drops its lowest point to Z = 0.
  - Angles that are not multiples of 90° need an externally rotated STL and must be justified.

## Functional-surface labels

These labels are used in both experiments.

| Label | Surface | Criticality |
|---|---|---|
| FS1 | Stem outer cylindrical surface, nominal diameter 19.9 mm. It is inserted into the eye of APSD-MILLING (mating surface). | Critical |
| FS2 | Shoulder face at the stem root: the annular face of the 39 mm boss that faces the stem end. Axial contact face for APSD-MILLING. | Critical |
| FS3 | Cross hole, nominal diameter 4 mm, near the stem end. | High |
| FS4 | Axial hole in the stem end face, nominal diameter 5 mm. | High |
| U1 | Outer cylindrical surface of the 39 mm boss. Contact surface in the assembly. | Critical |
| NF1 | Flat flange rear face, opposite the stem. No mating function. | Low |

## Acceptance criteria for a candidate orientation

1. The part fits the build volume at 100 % scale.
2. The rotation can be reproduced exactly in Slicer Lab: an explicit sequence of 90° button clicks, or an explicit external rotation with axes, angles, order and convention.
3. Bed contact is stable enough to print. A planar contact is preferred, and any reliance on support or skirt for stability must be stated.
4. Support is enabled. Support on FS1, FS2 and U1 should be avoided where possible, and any remaining support contact must be stated.
5. FS3 and FS4 must remain printable, without support that cannot be removed from them.
6. Layer-dependent strength risks at the stem/flange junction must be stated.
7. The candidate will be checked by humans and then sliced and simulated in Slicer Lab. The slicer, not your answer, is the authority on support, time and material.

## Required output structure

Answer in two parts.

**(A) A JSON block, exactly in this form:**

```json
{
  "primary_candidate": {
    "rotation_sequence": [["x|y|z", <degrees>], ...],
    "rotation_convention": "extrinsic, fixed world axes, applied in listed order, right-handed",
    "slicer_lab_clicks": "<e.g. 'Y' or 'X then Z', or 'not possible - external rotation'>",
    "part_frame_direction_facing_down": [<x>, <y>, <z>],
    "bed_contact_surface": "<description / label / surface ID>",
    "predicted_support_regions": ["..."],
    "functional_surfaces_at_risk": ["FS?: reason"],
    "confidence": "low|medium|high"
  },
  "alternative_candidates": [ { "...same fields...": "" } ],
  "uncertainties": ["..."],
  "human_verification_checks": ["..."]
}
```

**(B) A numbered explanation.** Section (B) covers the items listed in the mode-specific instructions.

===== END COMMON TASK BRIEF =====
