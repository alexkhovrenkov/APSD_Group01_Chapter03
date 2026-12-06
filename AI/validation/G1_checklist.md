# Gate G1 checklist (before any AI session)

**Status: PASSED 2026-12-06 (Ezgi Kutlu and Alexei Khovrenkov).** A team member works through this list in Onshape (`CAD/Onshape_link.txt`) and records the result. No AI session may start until every item is ticked or a documented decision is recorded against it.

Most measurements use Onshape's **Measure** tool (select two faces or an edge). All values are in mm. "Our value" is what the pipeline extracted from `Mesh/validated.stl`.

## A. Functional-surface labels (`AI/geometry_payload/functional_surfaces.json`)

For each label, check two things: (a) it is the right surface, and (b) the role and criticality are right. Open the assembly and look at how APSD-MILLING sits on STEPPE.

| ✓ | Label | Surface | Our value | Check in Onshape | Role to confirm or correct |
|---|---|---|---|---|---|
| ☑ | FS1 | Stem outer cylinder | Ø19.900, x −46…−20 | Diameter of the stem | Mates with the APSD-MILLING eye? (assumed CRITICAL) |
| ☑ | FS2 | Shoulder face at the stem root (boss face towards the stem end) | plane x = −20 | Does APSD-MILLING touch this face in the assembly? | **Assumed** CRITICAL. If nothing touches it, downgrade it |
| ☑ | FS3 | Cross hole | Ø3.98, axis 7.01 mm from the stem end | Diameter; distance from the stem end face to the hole axis | Purpose (pin? fastener?). Keep HIGH or change |
| ☑ | FS4 | Axial hole in the stem end | Ø5.0, 20 mm deep (blind, drill point) | Diameter, depth, blind or through | Keep HIGH or change |
| ☑ | U1 | Ø39 boss outer cylinder | Ø39.0 | Does anything touch it in the assembly? | Currently UNKNOWN. Set CRITICAL / LOW |
| ☑ | NF1 | Flange rear face | plane x = 0, 2,638 mm² | Does anything mate with it? | Assumed LOW (no mating function) |

Also check the leader lines on the labelled drawing for Mode I (`AI/prompts_and_outputs/Mode_I/drawing_input/STEPPE_isometric_labelled.png`): each label must point at the correct surface. ☑

## B. Units, frame and dimensional discrepancies

| ✓ | Item | Decision to record |
|---|---|---|
| ☑ | Units are mm (part is 75 × 50 × 50 mm, 46.69 cm³) | Confirm |
| ☑ | Flange height: STL and team drawing give **75.00**, instructor reference drawing gives **75.83** | Which one is the design intent? If the CAD is wrong, the STL must be re-exported **before** the AI sessions, and Parts A–D are affected |
| ☑ | Cross-hole axis **7.01 mm** from the stem end (section A-A), while the "4" in the side view matches the 4 mm × 45° chamfer | Confirm 7.01 is intended |
| ☑ | Title block of `CAD/STEPPE_drawing.pdf` says "inches" although all values are mm | Note as a drawing error (does not change the STL), or fix the drawing |
| ☑ | Brief's starting pose matches the slicer: stem along X, stem end towards −X, flange tip down (−Z) | Load `Mesh/validated.stl` in Slicer Lab, press Reset, and confirm visually |

**Recorded 2026-12-06:** all dimensions match; flange 75.00 (STL kept); FS2 CRITICAL, U1 CRITICAL, NF1 LOW; title block "inches" noted as a drawing error; drawing leader lines correct; Slicer Lab start pose matches the brief.

## C. Quality rubric (`AI/validation/quality_rubric.md`)

| ✓ | Item |
|---|---|
| ☑ | Read the five criteria Q1–Q5. Approve them as written, or write down the changes |

**Recorded 2026-12-06:** rubric approved as written (U1 included in Q3).

## D. How to record the result

Either tell Claude Code the outcome in one message, for example *"G1 approved by <name>; FS2 is CRITICAL, U1 is LOW, 75.00 is correct, rubric approved as written"*, and it updates the files. Or edit the files yourself:

1. `functional_surfaces.json`: correct the roles and criticality; set `"status": "VERIFIED"`, `verified_by` and `verified_date`.
2. `AI/validation/approval_gates.csv`: fill in status, approver and date for the five `G1,Common` rows.
3. `AI/validation/quality_scores.csv`: set `rubric_status` to `APPROVED`, and fill in the approval record in `quality_rubric.md`.
4. Log the minutes spent in `AI/validation/effort_log.csv`.
5. Run `python AI/scripts/run_pipeline.py --tests`. This regenerates the payload and the session packets; the "do not use" markers disappear once the labels are VERIFIED.
6. Commit. That commit hash is the frozen brief to record in `session_log.md`.

If a label's **wording** changes, edit the table in `AI/prompts_and_outputs/common_task_brief.md` to match **before** step 5.
