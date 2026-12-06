<!--
MODE I - INITIAL PROMPT (drawing-based). STATUS: DRAFT - PENDING G1 (functional labels, brief frozen).
Session rules: fresh session, same provider/model/version as Mode II, no memory/project files/custom
instructions, no web search or code tools if they can be switched off.
Attach exactly ONE file: drawing_input/STEPPE_isometric_labelled.png
Do NOT attach or paste: any STL, geometry_payload/*, CAD feature tables, orientation_runs.csv, slicer
screenshots, G-code, human rankings or any Mode II material.
Message = the text between the BEGIN/END markers below, with the common brief pasted in where indicated.
-->

===== BEGIN MODE I PROMPT =====

[Paste the complete text between "BEGIN COMMON TASK BRIEF" and "END COMMON TASK BRIEF" from common_task_brief.md here, unchanged.]

## Mode-specific input and instructions (Mode I - drawing interpretation)

**Your only geometric input** is the attached labelled isometric drawing of APSD-STEPPE. It is not to scale. You have no 3D model, no dimensions table and no slicer results. Do not assume any information that is not visible in the drawing or stated in the brief. Say explicitly when something is uncertain.

In part (B) of your answer, address these ten points, numbered:

1. The visible geometric features you identify, mapped to the labels FS1–FS4, U1 and NF1 where possible.
2. Hidden, ambiguous or insufficiently defined features: depths, through/blind holes, rear-face details, fillets, chamfers, dimensions you cannot read.
3. Your proposed printing orientation, and why.
4. The exact rotation: axes, angles and rotation order in the stated convention, plus the equivalent Slicer Lab button clicks.
5. The expected bed-contact surface(s).
6. Predicted support locations.
7. Risks to the functional and mating surfaces (FS1, FS2, U1).
8. Expected printability of the holes (FS3, FS4) and any internal features.
9. Potential layer-dependent strength risks, especially at the stem/flange junction.
10. Your uncertainties, and the checks a human should make before slicing.

Give exactly **one unambiguous primary candidate** in the JSON block. Alternatives are optional.

===== END MODE I PROMPT =====
