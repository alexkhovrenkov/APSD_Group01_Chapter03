#!/usr/bin/env python3
"""Run the complete Part E computational workflow and archive logs.

Steps: Mode I drawing input -> geometry extraction -> surface analysis / Mode II
payload -> session packets -> orientation analysis -> G-code validation -> comparison -> (tests).
Logs, dependency versions, Git commit and mesh hashes go to AI/validation/logs/.

Usage: python AI/scripts/run_pipeline.py [--tests] [--skip-drawing]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom_core as gc  # noqa: E402
import project as pj  # noqa: E402

STEPS = [
    ("prepare_mode_I_drawing", ["prepare_mode_I_drawing.py"]),
    ("extract_geometry", ["extract_geometry.py"]),
    ("analyze_surfaces", ["analyze_surfaces.py"]),
    ("build_session_packets", ["build_session_packets.py"]),
    ("analyze_orientations", ["analyze_orientations.py"]),
    ("analyze_gcode", ["analyze_gcode.py"]),
    ("compare_orientations", ["compare_orientations.py"]),
]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tests", action="store_true", help="also run pytest and archive test_results.txt")
    ap.add_argument("--skip-drawing", action="store_true")
    a = ap.parse_args(argv)
    logs = os.path.join(pj.VALIDATION_DIR, "logs")
    os.makedirs(logs, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = os.path.join(logs, f"pipeline_{stamp}.log")
    mesh_before = gc.sha256_file(pj.MESH)
    freeze = subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True).stdout
    env = {"timestamp": dt.datetime.now().isoformat(timespec="seconds"), "python": sys.version,
           "platform": platform.platform(), "git_commit": pj.git_commit(), "git_worktree_dirty": pj.git_dirty(),
           "mesh": pj.rel(pj.MESH), "mesh_sha256_before": mesh_before, "pip_freeze": freeze.splitlines()}
    ok = True
    with open(log_path, "w") as log:
        log.write(json.dumps({k: v for k, v in env.items() if k != "pip_freeze"}, indent=2) + "\n")
        for name, cmd in STEPS:
            if a.skip_drawing and name == "prepare_mode_I_drawing":
                continue
            log.write(f"\n===== {name} =====\n")
            p = subprocess.run([sys.executable, "-W", "ignore", os.path.join(pj.SCRIPTS, cmd[0]), *cmd[1:]],
                               capture_output=True, text=True, cwd=pj.REPO)
            log.write(p.stdout + p.stderr)
            print(f"[{'OK' if p.returncode == 0 else 'FAIL'}] {name}")
            if p.returncode != 0:
                ok = False
                print(p.stdout[-2000:], p.stderr[-2000:])
                break
        if ok and a.tests:
            log.write("\n===== pytest =====\n")
            p = subprocess.run([sys.executable, "-m", "pytest", os.path.join(pj.SCRIPTS, "tests"), "-v",
                                "-p", "no:cacheprovider"], capture_output=True, text=True, cwd=pj.REPO)
            res = os.path.join(pj.VALIDATION_DIR, "test_results.txt")
            with open(res, "w") as fh:
                fh.write(f"# pytest run {env['timestamp']}  commit {env['git_commit']}  "
                         f"dirty={env['git_worktree_dirty']}\n# python {sys.version.split()[0]}\n")
                fh.write(p.stdout + p.stderr)
            log.write(p.stdout[-3000:])
            print(f"[{'OK' if p.returncode == 0 else 'FAIL'}] pytest -> {pj.rel(res)}")
            print(p.stdout.strip().splitlines()[-1])
            ok = ok and p.returncode == 0
        mesh_after = gc.sha256_file(pj.MESH)
        log.write(f"\nmesh_sha256_after: {mesh_after}  unchanged={mesh_after == mesh_before}\n")
    env["mesh_sha256_after"] = mesh_after
    with open(os.path.join(logs, "environment.json"), "w") as fh:
        json.dump(env, fh, indent=2)
        fh.write("\n")
    print("log:", pj.rel(log_path), "| mesh unchanged:", mesh_after == mesh_before)
    return 0 if ok and mesh_after == mesh_before else 1


if __name__ == "__main__":
    sys.exit(main())
