# Orientation analysis (geometric prediction): DO NOT SHARE WITH INITIAL AI SESSIONS

`analyze_orientations.py` writes these files. They hold the comparative geometric analysis of the human baselines and of the AI candidates once those have been added. Giving them to a Mode I or Mode II session would break experimental isolation.

All quantities are **geometric predictions** computed from facet normals:

- overhang area;
- support-volume proxy;
- bed-contact area;
- stability margin.

They are **not** Slicer Lab output. They must never be reported as support filament consumption. Measured support filament comes only from the G-code (`;TYPE:SUPPORT`, see `AI/validation/gcode_validation.csv`).

| File | Content |
|---|---|
| `orientation_metrics.json` | Full results per orientation, with method metadata |
| `orientation_metrics.csv` | Flat summary |
| `overhang_height_distribution.csv` | Projected overhang area per 5 mm height band |
