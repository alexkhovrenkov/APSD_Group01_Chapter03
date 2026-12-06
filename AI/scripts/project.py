"""Repository paths and printer-profile loading for the Part E pipeline.

The printer profile is read from the team's existing Slicing/profile.csv
(Part C configuration register). Nothing is hard-coded: a missing or
unparsable value is returned as None and listed in `missing`, so downstream
checks report NOT VERIFIED / UNAVAILABLE instead of silently using a default.
"""
from __future__ import annotations

import csv
import os
import re
import subprocess
from dataclasses import dataclass, field

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
AI_DIR = os.path.dirname(SCRIPTS)
REPO = os.path.dirname(AI_DIR)

MESH = os.path.join(REPO, "Mesh", "validated.stl")
MESH_REPORT = os.path.join(REPO, "Mesh", "mesh_report.csv")
PROFILE = os.path.join(REPO, "Slicing", "profile.csv")
ORIENTATION_RUNS = os.path.join(REPO, "Slicing", "orientation_runs.csv")
GCODE_DIR = os.path.join(REPO, "Gcode")
PAYLOAD_DIR = os.path.join(AI_DIR, "geometry_payload")
ORIENT_DIR = os.path.join(AI_DIR, "orientation_analysis")
VALIDATION_DIR = os.path.join(AI_DIR, "validation")
PROMPTS_DIR = os.path.join(AI_DIR, "prompts_and_outputs")
COMPARISON_DIR = os.path.join(REPO, "Slicing", "comparison")
CONFIG_DIR = os.path.join(SCRIPTS, "config")


def rel(path: str) -> str:
    return os.path.relpath(path, REPO)


def git(*args) -> str | None:
    try:
        return subprocess.run(["git", "-C", REPO, *args], capture_output=True, text=True,
                              check=True).stdout.strip() or None
    except Exception:
        return None


def git_commit() -> str | None:
    return git("rev-parse", "HEAD")


def git_dirty() -> bool | None:
    out = git("status", "--porcelain")
    return None if out is None and git_commit() is None else bool(out)


def last_commit_for(path: str) -> str | None:
    return git("log", "-1", "--format=%H %cI", "--", rel(path))


@dataclass
class PrinterProfile:
    source: str
    printer: str | None = None
    build_volume_mm: tuple | None = None
    nozzle_mm: float | None = None
    filament_diameter_mm: float | None = None
    density_g_cm3: float | None = None
    layer_height_mm: float | None = None
    first_layer_height_mm: float | None = None
    support_enabled: bool | None = None
    support_angle_deg: float | None = None
    support_angle_convention: str | None = None
    support_placement: str | None = None
    raw: dict = field(default_factory=dict)
    missing: list = field(default_factory=list)

    def require(self, *names):
        """Raise a clear error if a value needed for a calculation is unavailable."""
        absent = [n for n in names if getattr(self, n) is None]
        if absent:
            raise ProfileValueUnavailable(absent, self.source)

    def as_dict(self):
        d = {k: v for k, v in self.__dict__.items() if k != "raw"}
        if self.build_volume_mm:
            d["build_volume_mm"] = list(self.build_volume_mm)
        return d


class ProfileValueUnavailable(RuntimeError):
    def __init__(self, names, source):
        super().__init__(f"profile value(s) unavailable in {source}: {', '.join(names)}")
        self.names = names


def _num(text):
    m = re.search(r"-?\d+(?:[.,]\d+)?", text or "")
    return float(m.group(0).replace(",", ".")) if m else None


def load_profile(path: str = PROFILE) -> PrinterProfile:
    prof = PrinterProfile(source=rel(path) if os.path.isabs(path) and path.startswith(REPO) else path)
    if not os.path.exists(path):
        prof.missing = ["<profile file missing>"]
        return prof
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    raw = {(r.get("parameter") or "").strip().lower(): (r.get("value") or "").strip() for r in rows}
    just = {(r.get("parameter") or "").strip().lower(): (r.get("justification") or "").strip() for r in rows}
    prof.raw = raw

    def get(key):
        v = raw.get(key)
        return v if v not in (None, "") else None

    prof.printer = get("printer")
    bv = get("build volume (x x y x z)")
    if bv:
        nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", bv)]
        prof.build_volume_mm = tuple(nums[:3]) if len(nums) >= 3 else None
    prof.nozzle_mm = _num(get("nozzle diameter"))
    prof.filament_diameter_mm = _num(get("filament diameter"))
    prof.density_g_cm3 = _num(get("material density"))
    prof.layer_height_mm = _num(get("layer height"))
    prof.first_layer_height_mm = _num(get("first layer height"))
    gs = get("generate support")
    prof.support_enabled = None if gs is None else gs.strip().lower().startswith(("on", "yes", "true"))
    prof.support_angle_deg = _num(get("overhang angle threshold"))
    conv = just.get("overhang angle threshold", "")
    if "from vertical" in conv.lower():
        prof.support_angle_convention = "from_vertical"
    elif "from horizontal" in conv.lower():
        prof.support_angle_convention = "from_horizontal"
    prof.support_placement = get("support placement")
    for k in ("printer", "build_volume_mm", "nozzle_mm", "filament_diameter_mm", "density_g_cm3",
              "layer_height_mm", "first_layer_height_mm", "support_enabled", "support_angle_deg",
              "support_angle_convention"):
        if getattr(prof, k) is None:
            prof.missing.append(k)
    return prof


def support_angle_from_vertical(prof: PrinterProfile) -> float:
    """Normalise the configured threshold to the from-vertical convention used
    by geom_core. Refuses to guess if the convention is not documented."""
    prof.require("support_angle_deg", "support_angle_convention")
    if prof.support_angle_convention == "from_vertical":
        return prof.support_angle_deg
    return 90.0 - prof.support_angle_deg


def read_csv(path: str) -> list:
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path: str, rows: list, fieldnames: list | None = None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if fieldnames is None:
        fieldnames = []
        for r in rows:
            for k in r:
                if k not in fieldnames:
                    fieldnames.append(k)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
