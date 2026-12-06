# Quality scoring worksheet (rubric Q1–Q5, approved 2026-12-06)

**How to use it**

1. Two team members score **separately**, each on their own copy or paper. Don't discuss until both are done.
2. For each criterion, read the evidence below, open the screenshots, and give **0, 1 or 2** using the rubric wording in `quality_rubric.md`.
3. Compare. Where you differ, agree on a value and note why.
4. Send both sets plus the agreed values to Claude Code. It fills in `quality_scores.csv`, and the Score column and support-vs-quality chart then appear.

AI-I and AI-II get the **same scores as H1**: their G-code is byte-identical, so it is the same print.

The evidence comes from `AI/orientation_analysis/orientation_metrics.json`, `AI/validation/gcode_validation.json`, `Slicing/orientation_runs.csv` and the screenshots in `Slicing/screenshots/H0|H1|H2/`. The assistant compiled the facts; **the scores are the team's judgement**.

---

## Q1: Bed stability and first-layer adhesion

*2 = planar contact, centre of mass inside · 1 = small/line contact that support or skirt stabilises · 0 = point contact or tipping risk; first layer mostly support*

| Run | Evidence | Look at | Score A | Score B |
|---|---|---|---|---|
| H0 | Contact 14 mm² on the arm tip (R10 arc); centre of mass outside the contact, so it relies on support and adhesion | `H0_2_preview_layer001.png`: how much of layer 1 is part vs support? | | |
| H1 | Planar contact 2,638 mm² (whole flange rear face); centre of mass inside with a 23.2 mm margin | `H1_2_preview_layer001.png` | | |
| H2 | Contact 20 mm² on the flange rim; centre of mass outside | `H2_2_preview_layer001.png` | | |

## Q2: Support accessibility and removability

*2 = no support, or only easily reached external support · 1 = some support in recesses or holes, still removable · 0 = trapped or unremovable support*

| Run | Evidence | Look at | Score A | Score B |
|---|---|---|---|---|
| H0 | 4.68 g support, z 0.2–52.2 mm (224 layers): a large external block under the stem and flange, **plus** support landing inside the horizontal blind hole FS4 (≈47 mm²; open at one end only) | `H0_3_preview_transition.png`, `H0_4_preview_layer375.png` | | |
| H1 | 0.055 g, only inside the through hole FS3 (z 41.4–44.8 mm), reachable from both ends; drilling removes it | `H1_3_preview_transition.png`, `Slicing/screenshots/AI-I/AI-I_3_preview_support_FS3.png` | | |
| H2 | 1.48 g, z 0.2–27.2 mm: external block under the stem and flange edge, **plus** support landing inside FS3 (≈37 mm²) and the blind FS4 (≈57 mm²) | `H2_3_preview_transition.png` | | |

## Q3: Protection of FS1 / FS2 / U1

*2 = no support or bed contact on them, and FS1 a round contour (stem vertical) · 1 = minor support/contact, or stem horizontal (stair-stepping) · 0 = support covers a large part of FS1, FS2 or U1*

| Run | Evidence (facet-proxy area needing support) | Look at | Score A | Score B |
|---|---|---|---|---|
| H0 | FS1 304 mm² (≈19 % of FS1), U1 191 mm² (≈19 % of U1), FS2 none; stem horizontal | `H0_3`, `H0_4` | | |
| H1 | FS1, FS2, U1: none; no bed contact; stem vertical (round FS1) | `H1_4_preview_layer250.png` | | |
| H2 | FS1 316 mm² (≈20 %), U1 191 mm² (≈19 %), FS2 none; stem horizontal | `H2_3`, `H2_4` | | |

## Q4: Hole printability (FS3 cross hole, FS4 axial hole)

*2 = both hole axes vertical, or horizontal holes with clean bridging, no sag · 1 = one hole horizontal with sag, or internal support needed · 0 = holes distorted or blocked by support*

| Run | Hole axes in this orientation | Support in holes | Look at | Score A | Score B |
|---|---|---|---|---|---|
| H0 | FS3 **vertical**, FS4 **horizontal** (blind) | in FS4 | transition screenshots, sagging display | | |
| H1 | FS4 **vertical** (open top), FS3 **horizontal** | small column in FS3 | `AI-I_3_preview_support_FS3.png` | | |
| H2 | FS3 **horizontal**, FS4 **horizontal** | in FS3 and FS4 | `H2_3_preview_transition.png` | | |

## Q5: Layer-dependent strength at the stem/flange junction

*2 = layers parallel to the stem axis at the junction · 1 = mixed or oblique · 0 = layer interfaces perpendicular to the stem axis at the stem root*

| Run | Build direction vs stem axis | Score A | Score B |
|---|---|---|---|
| H0 | Stem horizontal (build direction = part Z): layers run along the stem | | |
| H1 | Stem vertical: layer interfaces perpendicular to the stem, at the sharp FS1/FS2 corner (z = 20 mm) | | |
| H2 | Stem horizontal (build direction = part Y): layers run along the stem | | |

Q3 and Q5 pull in opposite directions (round FS1 vs strength). That is expected and is discussed in Q9.

---

## Result (filled in after both scorers are done)

| Run | Q1 | Q2 | Q3 | Q4 | Q5 | Total /10 | Scorer A | Scorer B | Notes on disagreements |
|---|---|---|---|---|---|---|---|---|---|
| H0 | 0 | 0 | 1 | 1 | 2 | **4** | first 0-0-2-1-2, final 0-0-1-1-2 | first 0-0-2-1-2, final 0-0-1-1-2 | Q3 corrected (first pass scored strength) |
| H1 (= AI-I = AI-II) | 2 | 1 | 2 | 1 | 0 | **6** | first 2-1-0-1-0, final 2-1-2-1-0 | first 2-1-0-1-0, final 2-1-2-1-0 | Q3 corrected (first pass scored strength) |
| H2 | 1 | 0 | 1 | 1 | 2 | **5** | first 1-0-2-1-2, final 1-0-1-1-2 | first 1-0-1-1-2, final 1-0-1-1-2 | Q3 first pass 2 vs 1; agreed 1 after correction |

Scored 2026-12-06 by Julissa (A) and Alexei Khovrenkov (B). First-pass totals: H0 5 / 5, H1 4 / 4, H2 6 / 5. The assistant pointed out that Q3 did not match the rubric wording and stated the values the wording implied; the scorers confirmed a mix-up and sent one joint correction (H0 1, H1 2, H2 1). This moved H1 from the lowest to the highest total.
