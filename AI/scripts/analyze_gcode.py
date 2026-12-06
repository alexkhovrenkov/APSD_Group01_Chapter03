#!/usr/bin/env python3
"""Independent validation and metric extraction from exported G-code.

Reads the original files read-only. Handles G90/G91, M82/M83, G92 E resets,
retractions (E < 0 without XY motion), unretractions/primes (E > 0 without XY
motion) and extrusion moves (E > 0 with XY motion).

Reported quantities and their authority:
  * print time       -> slicer-reported (footer / M73). No independent time
                        model is implemented; Slicer Lab's estimate is authoritative.
  * filament length  -> net E sum computed here AND the slicer footer value.
  * filament mass    -> length * pi*(d/2)^2 * density, d and density taken
                        from Slicing/profile.csv (refuses to guess if missing).
  * support filament -> sum of deposition E inside ';TYPE:SUPPORT' blocks;
                        UNKNOWN if the file has no ';TYPE:' feature markers.

Usage:
  python AI/scripts/analyze_gcode.py                       # every Gcode/*.gcode
  python AI/scripts/analyze_gcode.py Gcode/H1.gcode Gcode/AI-I.gcode
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import project as pj  # noqa: E402

SCRIPT_VERSION = "1.0.0"
WORD = re.compile(r"([A-Za-z])\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)")
FOOTER = {
    "filament used [mm]": "footer_filament_mm",
    "filament used [g]": "footer_filament_g",
    "total filament cost": "footer_cost",
    "estimated printing time (normal mode)": "footer_time_normal",
    "estimated total time incl. heating and homing": "footer_time_total",
}


def hms_to_min(text):
    if text is None:
        return None
    h = re.search(r"(\d+)\s*h", text)
    m = re.search(r"(\d+)\s*m(?!s)", text)
    s = re.search(r"(\d+)\s*s", text)
    if not (h or m or s):
        return None
    return round((int(h.group(1)) if h else 0) * 60 + (int(m.group(1)) if m else 0) +
                 (int(s.group(1)) if s else 0) / 60, 2)


def parse(path, filament_d=None, density=None):
    sha = hashlib.sha256()
    body = hashlib.sha256()
    abs_xyz, abs_e = True, True  # firmware defaults (Marlin: absolute E until M83)
    x = y = z = 0.0
    e = 0.0
    typ = None
    pos_modes, ext_modes = Counter(), Counter()
    g92 = 0
    net_e = 0.0
    dep = defaultdict(float)  # deposition E per feature type
    retract_n = retract_mm = unretract_mm = 0.0
    zs_dep = Counter()
    temps = {"M104": [], "M109": [], "M140": [], "M190": []}
    fans = []
    homing, levelling = [], []
    footer = {}
    layer_count_marker = None
    m73_first = None
    first_extrusion_line = last_extrusion_line = None
    first_layer_z = None
    first_layer_bbox = [math.inf, math.inf, -math.inf, -math.inf]
    part_bbox = [math.inf, math.inf, math.inf, -math.inf, -math.inf, -math.inf]
    sup_z = []
    has_type_markers = False
    end_cmds = []
    lines = 0
    with open(path, "rb") as fh:
        for raw in fh:
            sha.update(raw)
            lines += 1
            ln = lines
            line = raw.decode("utf-8", "replace").rstrip("\r\n")
            code, _, comment = line.partition(";")
            code = code.strip()
            if code:
                body.update(re.sub(r"\s+", " ", code).encode() + b"\n")
            s = line.strip()
            if s.startswith(";TYPE:"):
                typ = s[6:].strip()
                has_type_markers = True
            elif s.startswith(";LAYER_COUNT:"):
                layer_count_marker = int(s.split(":")[1])
            elif s.startswith(";") and "=" in s:
                k, _, v = s[1:].partition("=")
                k = k.strip()
                if k in FOOTER:
                    footer[FOOTER[k]] = v.strip()
            if not code:
                continue
            words = WORD.findall(code)
            if not words:
                continue
            cmd = (words[0][0] + str(int(float(words[0][1])))).upper()
            args = {k.upper(): float(v) for k, v in words[1:]}
            if cmd == "G90":
                abs_xyz = True
                pos_modes["G90"] += 1
            elif cmd == "G91":
                abs_xyz = False
                pos_modes["G91"] += 1
            elif cmd == "M82":
                abs_e = True
                ext_modes["M82"] += 1
            elif cmd == "M83":
                abs_e = False
                ext_modes["M83"] += 1
            elif cmd == "G92":
                if "E" in args:
                    e = args["E"]
                    g92 += 1
                if "X" in args: x = args["X"]
                if "Y" in args: y = args["Y"]
                if "Z" in args: z = args["Z"]
            elif cmd in temps:
                temps[cmd].append((ln, args.get("S", args.get("R"))))
            elif cmd in ("M106", "M107"):
                fans.append((ln, cmd, args.get("S")))
            elif cmd == "G28":
                homing.append(ln)
            elif cmd in ("G29", "G80"):
                levelling.append(ln)
            elif cmd == "M73" and m73_first is None and "R" in args:
                m73_first = args["R"]
            elif cmd in ("M84", "M18"):
                end_cmds.append((ln, cmd))
            elif cmd in ("G0", "G1"):
                nx, ny, nz = x, y, z
                if "X" in args: nx = args["X"] if abs_xyz else x + args["X"]
                if "Y" in args: ny = args["Y"] if abs_xyz else y + args["Y"]
                if "Z" in args: nz = args["Z"] if abs_xyz else z + args["Z"]
                de = 0.0
                if "E" in args:
                    de = args["E"] - e if abs_e else args["E"]
                    e = args["E"] if abs_e else e + args["E"]
                net_e += de
                moved_xy = (nx != x) or (ny != y)
                if de > 0 and moved_xy:
                    dep[typ or "UNTYPED (before first ;TYPE:)"] += de
                    zr = round(nz, 4)
                    if typ is not None:
                        zs_dep[zr] += 1
                        if first_extrusion_line is None:
                            first_extrusion_line = ln
                            first_layer_z = zr
                        last_extrusion_line = ln
                        for px, py in ((x, y), (nx, ny)):
                            part_bbox[0] = min(part_bbox[0], px); part_bbox[3] = max(part_bbox[3], px)
                            part_bbox[1] = min(part_bbox[1], py); part_bbox[4] = max(part_bbox[4], py)
                        part_bbox[2] = min(part_bbox[2], nz); part_bbox[5] = max(part_bbox[5], nz)
                        if zr == first_layer_z and typ.upper() not in ("SKIRT", "BRIM"):
                            for px, py in ((x, y), (nx, ny)):
                                first_layer_bbox[0] = min(first_layer_bbox[0], px)
                                first_layer_bbox[1] = min(first_layer_bbox[1], py)
                                first_layer_bbox[2] = max(first_layer_bbox[2], px)
                                first_layer_bbox[3] = max(first_layer_bbox[3], py)
                        if typ.upper().startswith("SUPPORT"):
                            sup_z.append(zr)
                elif de < 0:
                    retract_n += 1
                    retract_mm += -de
                elif de > 0:
                    unretract_mm += de
                x, y, z = nx, ny, nz
    zs = sorted(zs_dep)
    dz = [round(b - a, 4) for a, b in zip(zs, zs[1:])]
    normal_h = Counter(dz).most_common(1)[0][0] if dz else None
    area = math.pi * (filament_d / 2) ** 2 if filament_d else None

    def grams(mm):
        if area is None or density is None or mm is None:
            return None
        return round(mm * area * density / 1000.0, 3)

    deposited = sum(dep.values())
    support_mm = sum(v for k, v in dep.items() if k.upper().startswith("SUPPORT")) if has_type_markers else None
    ff = footer.get("footer_filament_mm")
    res = {
        "file": pj.rel(path) if os.path.abspath(path).startswith(pj.REPO) else path,
        "run_id": os.path.splitext(os.path.basename(path))[0],
        "sha256": sha.hexdigest(),
        "body_sha256_no_comments": body.hexdigest(),
        "bytes": os.path.getsize(path),
        "lines": lines,
        "positioning_modes": dict(pos_modes),
        "extrusion_modes": dict(ext_modes),
        "final_extrusion_mode": "absolute (M82)" if abs_e else "relative (M83)",
        "g92_e_resets": g92,
        "layer_count_header": layer_count_marker,
        "layer_count_extrusion_z": len(zs),
        "first_layer_height_mm": zs[0] if zs else None,
        "normal_layer_height_mm": normal_h,
        "variable_layer_steps": sorted(set(dz) - {normal_h}) if dz else [],
        "max_extrusion_z_mm": zs[-1] if zs else None,
        "filament_net_e_mm": round(net_e, 2),
        "filament_deposited_mm": round(deposited, 2),
        "filament_footer_mm": float(ff) if ff else None,
        "net_e_vs_footer_rel_diff": (round(abs(net_e - float(ff)) / float(ff), 5) if ff else None),
        "filament_mass_net_e_g": grams(net_e),
        "filament_mass_footer_g": float(footer["footer_filament_g"]) if "footer_filament_g" in footer else None,
        "mass_inputs": {"filament_diameter_mm": filament_d, "density_g_cm3": density,
                        "source": "Slicing/profile.csv"},
        "deposition_by_type_mm": {k: round(v, 2) for k, v in sorted(dep.items(), key=lambda kv: -kv[1])},
        "support_markers_present": has_type_markers,
        "support_filament_mm": round(support_mm, 2) if support_mm is not None else "UNKNOWN (no ;TYPE: markers)",
        "support_filament_g": grams(support_mm) if support_mm is not None else "UNKNOWN",
        "support_z_range_mm": [min(sup_z), max(sup_z)] if sup_z else None,
        "support_layers": len(set(sup_z)),
        "retractions": int(retract_n),
        "retracted_mm": round(retract_mm, 2),
        "unretract_or_prime_mm": round(unretract_mm, 2),
        "nozzle_temps": sorted({t for _, t in temps["M104"] + temps["M109"] if t is not None}),
        "bed_temps": sorted({t for _, t in temps["M140"] + temps["M190"] if t is not None}),
        "temperature_commands": {k: v[:6] for k, v in temps.items()},
        "fan_commands": fans[:8],
        "fan_command_count": len(fans),
        "homing_lines": homing,
        "levelling_lines": levelling,
        "first_extrusion_line": first_extrusion_line,
        "last_extrusion_line": last_extrusion_line,
        "first_layer_bbox_xy_excl_skirt_mm": [round(v, 3) for v in first_layer_bbox] if first_extrusion_line else None,
        "part_bbox_mm": [round(v, 3) for v in part_bbox] if first_extrusion_line else None,
        "startup_ok": bool(homing and temps["M109"] and temps["M190"] and pos_modes and ext_modes and
                           first_extrusion_line and homing[0] < first_extrusion_line),
        "end_sequence": {
            "heaters_off": any(t == 0 and ln > (last_extrusion_line or 0) for ln, t in temps["M104"]) and
                           any(t == 0 and ln > (last_extrusion_line or 0) for ln, t in temps["M140"]),
            "fan_off_after_print": any(c == "M107" and ln > (last_extrusion_line or 0) for ln, c, _ in fans),
            "motors_off": any(ln > (last_extrusion_line or 0) for ln, _ in end_cmds),
        },
        "slicer_time_normal_min": hms_to_min(footer.get("footer_time_normal")),
        "slicer_time_total_incl_heating_min": hms_to_min(footer.get("footer_time_total")),
        "m73_initial_remaining_min": m73_first,
        "time_authority": "slicer-reported (no independent time model implemented)",
        "footer": footer,
    }
    res["complete"] = bool(res["startup_ok"] and all(res["end_sequence"].values()))
    return res


def analyse(paths):
    prof = pj.load_profile()
    d, rho = prof.filament_diameter_mm, prof.density_g_cm3
    results = [parse(p, d, rho) for p in paths]
    for r in results:
        r["byte_identical_to"] = [o["run_id"] for o in results if o is not r and o["sha256"] == r["sha256"]]
        r["same_program_body_as"] = [o["run_id"] for o in results
                                     if o is not r and o["body_sha256_no_comments"] == r["body_sha256_no_comments"]]
    return prof, results


CSV_FIELDS = ["run_id", "file", "sha256", "lines", "bytes", "complete", "positioning_modes", "extrusion_modes",
              "g92_e_resets", "layer_count_header", "layer_count_extrusion_z", "first_layer_height_mm",
              "normal_layer_height_mm", "max_extrusion_z_mm", "filament_net_e_mm", "filament_footer_mm",
              "net_e_vs_footer_rel_diff", "filament_mass_net_e_g", "filament_mass_footer_g", "support_filament_mm",
              "support_filament_g", "support_z_range_mm", "support_layers", "retractions", "nozzle_temps",
              "bed_temps", "fan_command_count", "homing_lines", "slicer_time_normal_min",
              "slicer_time_total_incl_heating_min", "m73_initial_remaining_min", "first_layer_bbox_xy_excl_skirt_mm",
              "byte_identical_to", "same_program_body_as"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--out", default=pj.VALIDATION_DIR)
    a = ap.parse_args(argv)
    paths = a.files or sorted(glob.glob(os.path.join(pj.GCODE_DIR, "*.gcode")))
    if not paths:
        print("no G-code files found")
        return 1
    prof, results = analyse(paths)
    rows = []
    for r in results:
        rows.append({k: (json.dumps(r[k]) if isinstance(r.get(k), (list, dict)) else r.get(k)) for k in CSV_FIELDS})
    pj.write_csv(os.path.join(a.out, "gcode_validation.csv"), rows, CSV_FIELDS)
    with open(os.path.join(a.out, "gcode_validation.json"), "w") as fh:
        json.dump({"generated_by": f"AI/scripts/analyze_gcode.py v{SCRIPT_VERSION}",
                   "profile_inputs": {"filament_diameter_mm": prof.filament_diameter_mm,
                                      "density_g_cm3": prof.density_g_cm3}, "results": results}, fh, indent=2)
        fh.write("\n")
    for r in results:
        print(f"{r['run_id']:6s} lines={r['lines']} sha={r['sha256'][:12]} complete={r['complete']} "
              f"modes={r['positioning_modes']}/{r['extrusion_modes']} layers={r['layer_count_extrusion_z']} "
              f"(header {r['layer_count_header']}) h1={r['first_layer_height_mm']} h={r['normal_layer_height_mm']}")
        print(f"       filament net {r['filament_net_e_mm']} mm (footer {r['filament_footer_mm']}) = "
              f"{r['filament_mass_net_e_g']} g (footer {r['filament_mass_footer_g']}); support "
              f"{r['support_filament_mm']} mm = {r['support_filament_g']} g; time {r['slicer_time_normal_min']} / "
              f"{r['slicer_time_total_incl_heating_min']} min; dup={r['byte_identical_to'] or '-'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
