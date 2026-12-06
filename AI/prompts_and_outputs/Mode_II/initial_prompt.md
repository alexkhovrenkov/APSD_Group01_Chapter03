<!--
MODE II - INITIAL PROMPT (structured CAD/mesh data). STATUS: DRAFT - PENDING G1.
Session rules: fresh session, SAME provider/model/version as Mode I, no memory/project files/custom
instructions, no web search if it can be switched off. Code execution may be used by the AI only if it
was also available (and recorded) in Mode I - record the setting in session_log.md.
Attach exactly ONE file: ../../geometry_payload/mode_II_input.json  (record its SHA-256 in session_log.md)
Do NOT attach or paste: the drawing image, the STL, facets.csv, orientation_analysis/*, orientation_runs.csv,
slicer screenshots, G-code, human rankings or any Mode I material.
-->

===== BEGIN MODE II PROMPT =====

[Paste the complete text between "BEGIN COMMON TASK BRIEF" and "END COMMON TASK BRIEF" from common_task_brief.md here, unchanged.]

## Mode-specific input and instructions (Mode II - structured geometry data)

**Your only geometric input** is the attached JSON file `mode_II_input.json`. It was produced by a Python parser from the validated STL mesh of APSD-STEPPE. It contains:

- units and the coordinate frame (identical to the part frame defined in the brief);
- the bounding box;
- mesh validation results;
- surface groups with stable IDs (S###): type, area, mean outward normal, plane offset or cylinder axis and diameter;
- the functional-surface labels matched to surface IDs;
- candidate bed-contact planes from the convex hull, with contact area and centre-of-mass stability margin;
- the overhang criterion;
- downward-facing regions in the export frame;
- a mirror-symmetry test.

Facet-level data is aggregated as described in the file. The geometric classification is automatic: treat any CURVED_OTHER group as an unknown feature type. Base your answer on the data. Do not assume features that are not in it.

In part (B) of your answer, address these points, numbered:

1. Your interpretation of the geometric features (stem, boss, flange, holes, chamfers, fillets), citing surface IDs.
2. Features the data cannot resolve unambiguously.
3. Your proposed printing orientation, and why.
4. The exact rotation: axes, angles and order in the stated convention, plus the equivalent Slicer Lab button clicks.
5. The proposed bed-contact surface, with the supporting surface IDs and contact data from the payload.
6. Predicted support regions, citing surface IDs and how you derived them from the normals and the overhang criterion.
7. Risks to the critical surfaces (FS1, FS2, U1) and to hole printability (FS3, FS4).
8. Expected quality and strength trade-offs, including layer orientation at the stem/flange junction.
9. Your uncertainties.
10. The human verification checks required before slicing.

Give exactly **one unambiguous primary candidate** in the JSON block. Alternatives are optional.

===== END MODE II PROMPT =====
