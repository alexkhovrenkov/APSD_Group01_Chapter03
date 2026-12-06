#!/usr/bin/env python3
"""Build the Table 3.3 comparison matrix and comparison charts.

Inputs (read-only):
  Slicing/orientation_runs.csv            team-recorded run data (human + AI rows)
  AI/validation/gcode_validation.json     analyze_gcode.py output (G-code-derived metrics)
  AI/orientation_analysis/orientation_metrics.json  analyze_orientations.py output (geometric prediction)
  AI/validation/quality_scores.csv        team quality scores (only used when rubric_status = APPROVED)
  AI/validation/approval_gates.csv, AI/revision_log.csv, AI/validation/effort_log.csv

Outputs:
  Slicing/comparison/orientation_comparison.csv / .md
  Slicing/comparison/crosscheck.csv        team table vs G-code
  Slicing/comparison/printing_time_comparison.png
  Slicing/comparison/material_comparison.png
  Slicing/comparison/support_vs_quality.png   ONLY when approved quality scores exist

Rules: unavailable values stay "N/A"/"PENDING" and are left out of the plots (never
plotted as zero). AI is not assumed to be better: the baseline for the differences is
the feasible human run with the lowest measured support filament.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import project as pj  # noqa: E402

SCRIPT_VERSION = "1.0.0"
TABLE_RUN_LABEL = {"H0": "1", "H1": "2", "H2": "3"}
SOURCE_STYLE = {  # validated categorical slots 1-3 (dataviz palette), plus marker shape
    "Human": ("#257de0", "o"),
    "AI Mode I": ("#f47230", "s"),
    "AI Mode II": ("#00b894", "^"),
}


def num(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.match(r"\s*(-?\d+(?:\.\d+)?)", str(v))
    return float(m.group(1)) if m else None


def norm_source(s, run_id):
    s = (s or "").lower()
    if run_id.startswith("AI-II") or "cad" in s or "mode ii" in s:
        return "AI Mode II"
    if run_id.startswith("AI-I") or "drawing" in s or "mode i" in s:
        return "AI Mode I"
    if run_id.upper().startswith("H") or "human" in s:
        return "Human"
    return s or "UNKNOWN"


def load_json(path):
    return json.load(open(path)) if os.path.exists(path) else None


def build(args):
    runs = pj.read_csv(pj.ORIENTATION_RUNS)
    gj = load_json(os.path.join(pj.VALIDATION_DIR, "gcode_validation.json")) or {"results": []}
    gc_by = {r["run_id"]: r for r in gj["results"]}
    oj = load_json(os.path.join(pj.ORIENT_DIR, "orientation_metrics.json")) or {"results": [], "meta": {}}
    or_by = {r["run_id"]: r for r in oj["results"]}
    qs = {r["run_id"]: r for r in pj.read_csv(os.path.join(pj.VALIDATION_DIR, "quality_scores.csv"))}
    gates = pj.read_csv(os.path.join(pj.VALIDATION_DIR, "approval_gates.csv"))
    revlog = pj.read_csv(os.path.join(pj.AI_DIR, "revision_log.csv"))
    effort = pj.read_csv(os.path.join(pj.VALIDATION_DIR, "effort_log.csv"))
    mesh_sha = (oj.get("meta") or {}).get("mesh_sha256", "")
    ids = [r["run_id"] for r in runs]
    for extra in list(gc_by) + list(or_by):
        if extra not in ids:
            ids.append(extra)
    team = {r["run_id"]: r for r in runs}

    rows, cross = [], []
    for rid in ids:
        t = team.get(rid, {})
        g = gc_by.get(rid)
        o = or_by.get(rid)
        q = qs.get(rid, {})
        src = norm_source(t.get("source"), rid) if rid != "FINAL" else (t.get("source") or "FINAL (see selection)")
        has_data = bool(g or (t.get("layers") or "").strip())
        layers = g["layer_count_extrusion_z"] if g else num(t.get("layers"))
        time_min = g["slicer_time_total_incl_heating_min"] if g else num(t.get("print_time_min"))
        total_g = g["filament_mass_footer_g"] if g else num(t.get("total_filament_g"))
        sup = g.get("support_filament_g") if g else num(t.get("support_filament_g"))
        sup_avail = ("measured from ;TYPE:SUPPORT in G-code" if g and isinstance(sup, float) else
                     "team-reported (no G-code)" if sup is not None else "N/A")
        if isinstance(sup, str):
            sup, sup_avail = None, "UNKNOWN (no feature markers)"
        score = num(q.get("total_0_10")) if q.get("rubric_status", "").upper() == "APPROVED" else None
        feas = (t.get("feasible") or "").strip() or ("PENDING" if not has_data else "NOT RECORDED")
        dup = (o or {}).get("duplicate_status", "") if o else ""
        if g and g.get("byte_identical_to"):
            dup = (dup + "; " if dup else "") + "G-code byte-identical to " + ",".join(g["byte_identical_to"])
        approval = "PENDING"
        if rid == "FINAL":
            g4 = [x for x in gates if x["gate"] == "G4"]
            approval = "APPROVED" if g4 and all(x["status"].upper() == "PASS" for x in g4) else "PENDING"
        elif src.startswith("AI"):
            mode = "Mode I" if src == "AI Mode I" else "Mode II"
            gs = [x for x in gates if x["mode"] == mode]
            approval = "ALL GATES PASS" if gs and all(x["status"].upper() == "PASS" for x in gs) else \
                "PENDING (" + ", ".join(sorted({x["gate"] for x in gs if x["status"].upper() != "PASS"})) + ")"
        elif src == "Human":
            approval = "human baseline (Part C/D)"
        screenshots = os.path.join("Slicing", "screenshots", rid)
        rows.append({
            "table_run": TABLE_RUN_LABEL.get(rid, rid),
            "run_id": rid,
            "source": src,
            "rotation": t.get("rotation") or (json.dumps(o["rotation"]) if o else "PENDING"),
            "rotation_order": ("extrinsic, fixed world axes, listed order (= Slicer Lab button order)"
                               if o else ("PENDING" if not has_data else "see rotation")),
            "bed_contact_surface": t.get("contact_face") or "PENDING",
            "predicted_contact_groups": json.dumps(list((o or {}).get("bed_contact_area_by_surface_group_mm2", {}).keys())) if o else "",
            "layers": layers if layers is not None else "PENDING",
            "time_min": time_min if time_min is not None else "PENDING",
            "total_g": total_g if total_g is not None else "PENDING",
            "support_g": sup if sup is not None else "N/A",
            "support_data_availability": sup_avail,
            "predicted_quality_score": score if score is not None else "PENDING (rubric not approved)" if
            q.get("rubric_status", "PENDING").upper() != "APPROVED" else "PENDING",
            "feasible": feas,
            "functional_surface_observations": "; ".join(filter(None, [
                ("FS needing support (pred.): " + json.dumps(o.get("functional_surfaces_needing_support_mm2"))) if o else "",
                (t.get("observations") or "")[:300]])),
            "geometric_support_proxy_mm3": o["support_volume_proxy_mm3"] if o else "",
            "duplicate_reference": dup or ("" if o else "not evaluated"),
            "mesh_sha256": mesh_sha[:16] if o or g else "",
            "profile_id": "Slicing/profile.csv (Prusa i3 MK3S+, PLA, 0.2 mm, 3 walls, 20% gyroid, support 55° from vertical)" if g else "",
            "gcode_path": g["file"] if g else "PENDING",
            "gcode_sha256": g["sha256"][:16] if g else "",
            "screenshot_dir": screenshots if os.path.isdir(os.path.join(pj.REPO, screenshots)) else "PENDING",
            "human_approval_status": approval,
        })
        if g and t:
            for fld, team_v, g_v, tol in (("layers", num(t.get("layers")), g["layer_count_extrusion_z"], 0),
                                          ("total_g", num(t.get("total_filament_g")), g["filament_mass_footer_g"], 0.06),
                                          ("support_g", num(t.get("support_filament_g")),
                                           g["support_filament_g"] if isinstance(g["support_filament_g"], float) else None, 0.01),
                                          ("time_min", num(t.get("print_time_min")), g["slicer_time_total_incl_heating_min"], 1.0)):
                if team_v is None or g_v is None:
                    status = "N/A"
                else:
                    status = "MATCH" if abs(team_v - g_v) <= tol else "MISMATCH"
                cross.append({"run_id": rid, "field": fld, "orientation_runs_csv": team_v, "gcode_derived": g_v,
                              "tolerance": tol, "status": status})
            if o and g.get("first_layer_bbox_xy_excl_skirt_mm") and o.get("contact_bbox_xy_mm"):
                gb = g["first_layer_bbox_xy_excl_skirt_mm"]
                (cx0, cy0), (cx1, cy1) = o["contact_bbox_xy_mm"]
                inside = gb[0] - 0.5 <= cx0 + 0.3 and gb[1] - 0.5 <= cy0 + 0.3 and cx1 - 0.3 <= gb[2] + 0.5 and cy1 - 0.3 <= gb[3] + 0.5
                cross.append({"run_id": rid, "field": "predicted bed-contact bbox inside G-code first-layer bbox",
                              "orientation_runs_csv": json.dumps(o["contact_bbox_xy_mm"]), "gcode_derived": json.dumps(gb),
                              "tolerance": "0.3 mm inset + 0.5 mm", "status": "CONSISTENT" if inside else "INCONSISTENT"})

    # derived differences vs best feasible human baseline (lowest measured support)
    human = [r for r in rows if r["source"] == "Human" and str(r["feasible"]).lower().startswith("yes")
             and isinstance(r["support_g"], float)]
    base = min(human, key=lambda r: r["support_g"]) if human else None
    for r in rows:
        r["baseline_for_differences"] = base["run_id"] if base else "N/A"
        for k in ("support_reduction_pct_vs_baseline", "total_g_diff_vs_baseline", "time_min_diff_vs_baseline",
                  "quality_diff_vs_baseline"):
            r[k] = ""
        if not base or r is base or r["source"] == "Human":
            continue
        if isinstance(r["support_g"], float) and base["support_g"] > 0:
            r["support_reduction_pct_vs_baseline"] = round(100 * (base["support_g"] - r["support_g"]) / base["support_g"], 1)
        if isinstance(r["total_g"], float):
            r["total_g_diff_vs_baseline"] = round(r["total_g"] - base["total_g"], 2)
        if isinstance(r["time_min"], float):
            r["time_min_diff_vs_baseline"] = round(r["time_min"] - base["time_min"], 1)
        if isinstance(r["predicted_quality_score"], float) and isinstance(base["predicted_quality_score"], float):
            r["quality_diff_vs_baseline"] = round(r["predicted_quality_score"] - base["predicted_quality_score"], 1)

    effort_summary = {}
    for m in ("Mode I", "Mode II", "Common"):
        mins = [num(e.get("duration_min")) for e in effort if e.get("mode") == m and
                (e.get("measured_or_estimated") or "").lower() == "measured" and num(e.get("duration_min")) is not None]
        corr = [x for x in revlog if x.get("mode") == m and (x.get("human_intervention") or "").lower() == "yes"]
        effort_summary[m] = {"measured_minutes": sum(mins) if mins else "NOT RECORDED",
                             "human_interventions_logged": len(corr)}
    return rows, cross, base, effort_summary


def write_md(path, rows, cross, base, effort):
    cols = ["table_run", "run_id", "source", "rotation", "bed_contact_surface", "layers", "time_min", "total_g",
            "support_g", "predicted_quality_score", "feasible", "duplicate_reference", "human_approval_status"]
    with open(path, "w") as f:
        f.write("# APSD-STEPPE orientation comparison (Table 3.3)\n\n")
        f.write("Generated by `AI/scripts/compare_orientations.py`; do not edit by hand. Time = Slicer Lab estimate "
                "incl. heating and homing (min); masses from the slicer footer (total) and from `;TYPE:SUPPORT` "
                "extrusion in the G-code (support). PENDING / N/A values are not available yet and are never "
                "replaced by zero.\n\n")
        f.write("| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n")
        for r in rows:
            f.write("| " + " | ".join(str(r[c]).replace("|", "/") for c in cols) + " |\n")
        f.write(f"\nReference baseline for differences: **{base['run_id'] if base else 'N/A'}** (feasible human run "
                "with the lowest measured support filament).\n\n## Cross-check: team table vs G-code\n\n")
        f.write("| run | field | orientation_runs.csv | G-code | status |\n|---|---|---|---|---|\n")
        for c in cross:
            f.write(f"| {c['run_id']} | {c['field']} | {c['orientation_runs_csv']} | {c['gcode_derived']} | {c['status']} |\n")
        f.write("\n## Recorded effort and human interventions\n\n")
        for m, v in effort.items():
            f.write(f"- {m}: measured minutes = {v['measured_minutes']}; logged human interventions = "
                    f"{v['human_interventions_logged']}\n")


def plots(rows, out_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#9c9c9c", "axes.labelcolor": "#333333", "xtick.color": "#555555",
                         "ytick.color": "#555555"})
    made, omitted = [], {}

    def style(r):
        return SOURCE_STYLE.get(r["source"], ("#8a8a8a", "D"))

    def bars(ax, key, ylabel, fmt):
        data = [r for r in rows if isinstance(r[key], float)]
        omitted[key] = [r["run_id"] for r in rows if not isinstance(r[key], float)]
        xs = range(len(data))
        for i, r in enumerate(data):
            c, _ = style(r)
            ax.bar(i, r[key], width=0.6, color=c, linewidth=0,
                   hatch="//" if str(r["feasible"]).lower().startswith("no") else None)
            lab = fmt.format(r[key])
            if r["duplicate_reference"].startswith("GEOMETRICALLY"):
                lab += "\n(duplicate)"
            ax.annotate(lab, (i, r[key]), ha="center", va="bottom", xytext=(0, 3), textcoords="offset points",
                        color="#333333")
        ax.set_xticks(list(xs), [f"{r['run_id']}" for r in data])
        if data:
            ax.set_ylim(0, max(r[key] for r in data) * 1.18)
        ax.set_ylabel(ylabel)
        ax.grid(axis="y", color="#e6e6e6", linewidth=0.8)
        ax.set_axisbelow(True)
        return data

    def legend(fig, data):
        from matplotlib.patches import Patch
        srcs = []
        for r in data:
            if r["source"] not in srcs:
                srcs.append(r["source"])
        fig.legend(handles=[Patch(color=style({"source": s})[0], label=s) for s in srcs],
                   loc="upper right", frameon=False, ncol=len(srcs))

    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    d = bars(ax, "time_min", "Estimated print time incl. heating (min)", "{:.0f}")
    ax.set_title("Slicer Lab estimated printing time", loc="left", fontsize=10)
    legend(fig, d)
    if omitted["time_min"]:
        fig.text(0.01, 0.01, "Not plotted (no data yet): " + ", ".join(omitted["time_min"]), fontsize=7, color="#666666")
    fig.tight_layout(rect=(0, 0.04, 1, 0.92))
    fig.savefig(os.path.join(out_dir, "printing_time_comparison.png"), dpi=200)
    plt.close(fig)
    made.append("printing_time_comparison.png")

    fig, axs = plt.subplots(1, 2, figsize=(8.4, 3.6))
    d1 = bars(axs[0], "total_g", "Total filament (g)", "{:.1f}")
    axs[0].set_title("Total filament (slicer)", loc="left", fontsize=10)
    d2 = bars(axs[1], "support_g", "Support filament (g)", "{:.2f}")
    axs[1].set_title("Support filament (G-code ;TYPE:SUPPORT)", loc="left", fontsize=10)
    legend(fig, d1 + d2)
    om = sorted(set(omitted["total_g"]) | set(omitted["support_g"]))
    if om:
        fig.text(0.01, 0.01, "Not plotted where no data yet: " + ", ".join(om), fontsize=7, color="#666666")
    fig.tight_layout(rect=(0, 0.04, 1, 0.92))
    fig.savefig(os.path.join(out_dir, "material_comparison.png"), dpi=200)
    plt.close(fig)
    made.append("material_comparison.png")

    scored = [r for r in rows if isinstance(r["predicted_quality_score"], float) and isinstance(r["support_g"], float)]
    note = os.path.join(out_dir, "support_vs_quality_STATUS.txt")
    if not scored:
        with open(note, "w") as f:
            f.write("support_vs_quality.png NOT GENERATED: no run has an approved predicted-quality score yet "
                    "(AI/validation/quality_scores.csv, rubric AI/validation/quality_rubric.md).\n")
        return made
    if os.path.exists(note):
        os.remove(note)
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    from matplotlib.transforms import offset_copy
    groups = {}  # runs at the same (support, score) point, e.g. byte-identical G-code, are drawn side by side
    for r in scored:
        groups.setdefault((round(r["support_g"], 4), r["predicted_quality_score"]), []).append(r)
    for (xg, yg), grp in groups.items():
        n = len(grp)
        for i, r in enumerate(grp):
            c, mk = style(r)
            infeasible = str(r["feasible"]).lower().startswith("no")
            dup = r["duplicate_reference"].startswith("GEOMETRICALLY")
            tr = offset_copy(ax.transData, fig=fig, x=(i - (n - 1) / 2) * 11, y=0, units="points")
            ax.scatter(xg, yg, s=70, marker=mk, transform=tr,
                       facecolor="white" if (infeasible or dup) else c, edgecolor=c, linewidth=2, zorder=3)
        ids = [r["run_id"] + (" (infeasible)" if str(r["feasible"]).lower().startswith("no") else "") for r in grp]
        lab = " = ".join(ids) + (f"\n(identical G-code, all at {xg:g} g; markers spread for visibility)" if n > 1 else "")
        ax.annotate(lab, (xg, yg), xytext=((n - 1) / 2 * 11 + 9, 6), textcoords="offset points", color="#333333",
                    fontsize=8.5)
    # Pareto front: minimise support, maximise quality (feasible, non-duplicate only)
    cand = sorted([r for r in scored if not str(r["feasible"]).lower().startswith("no")],
                  key=lambda r: (r["support_g"], -r["predicted_quality_score"]))
    front, best = [], -1
    for r in cand:
        if r["predicted_quality_score"] > best:
            front.append(r)
            best = r["predicted_quality_score"]
    if len(front) > 1:
        ax.plot([r["support_g"] for r in front], [r["predicted_quality_score"] for r in front], color="#9c9c9c",
                linewidth=1.2, linestyle="--", zorder=2, label="Pareto front (feasible)")
    from matplotlib.lines import Line2D
    hs = [Line2D([], [], marker=SOURCE_STYLE[s][1], color=SOURCE_STYLE[s][0], linestyle="", markersize=7, label=s)
          for s in SOURCE_STYLE if any(r["source"] == s for r in scored)]
    hs.append(Line2D([], [], marker="o", markerfacecolor="white", markeredgecolor="#555555", linestyle="",
                     label="hollow = infeasible or duplicate"))
    ax.legend(handles=hs, frameon=False, fontsize=8, loc="upper right")
    ax.set_ylim(0, 10)
    ax.set_xlim(-0.25, max(r["support_g"] for r in scored) * 1.15 + 0.1)
    ax.set_xlabel("Support filament (g, from G-code)")
    ax.set_ylabel("Predicted quality score (0-10, approved rubric)")
    ax.set_title("Support demand vs predicted quality", loc="left", fontsize=10)
    ax.grid(color="#e6e6e6", linewidth=0.8)
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "support_vs_quality.png"), dpi=200)
    plt.close(fig)
    made.append("support_vs_quality.png")
    return made


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=pj.COMPARISON_DIR)
    ap.add_argument("--no-plots", action="store_true")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    rows, cross, base, effort = build(a)
    pj.write_csv(os.path.join(a.out, "orientation_comparison.csv"), rows)
    pj.write_csv(os.path.join(a.out, "crosscheck.csv"), cross,
                 ["run_id", "field", "orientation_runs_csv", "gcode_derived", "tolerance", "status"])
    write_md(os.path.join(a.out, "orientation_comparison.md"), rows, cross, base, effort)
    made = [] if a.no_plots else plots(rows, a.out)
    for r in rows:
        print(f"{r['table_run']:>5} {r['run_id']:6s} {r['source']:10s} layers={r['layers']} time={r['time_min']} "
              f"total={r['total_g']} support={r['support_g']} score={r['predicted_quality_score']} "
              f"feasible={r['feasible']}")
    bad = [c for c in cross if c["status"] in ("MISMATCH", "INCONSISTENT")]
    print("cross-check:", "all consistent" if not bad else bad)
    print("charts:", made)
    return 0


if __name__ == "__main__":
    sys.exit(main())
