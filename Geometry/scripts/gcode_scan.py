"""Scan Slicer Lab G-code: per-feature extrusion, support layers. Usage: python gcode_scan.py file.gcode"""
import sys, re, math
f = sys.argv[1]
area = math.pi * (1.75 / 2) ** 2; rho = 1.24
E = {}; typ = None; layer = None; sup_layers = []; sup_z = []
z = 0.0
for i, line in enumerate(open(f), 1):
    if line.startswith(";LAYER:"): layer = int(line[7:])
    elif line.startswith(";Z:"): z = float(line[3:])
    elif line.startswith(";TYPE:"):
        typ = line[6:].strip()
        if typ == "SUPPORT": sup_layers.append(layer); sup_z.append(z)
    elif line.startswith("G1") and " E" in line and typ:
        m = re.search(r" E(-?[\d.]+)", line)
        if m and float(m.group(1)) > 0 and (" X" in line or " Y" in line):
            E[typ] = E.get(typ, 0) + float(m.group(1))
tot = sum(E.values())
print(f, "total extruded (excl. intro/retracts) %.0f mm = %.2f g" % (tot, tot*area*rho/1000))
for k, v in sorted(E.items(), key=lambda x: -x[1]):
    print(f"  {k:12s} {v:9.1f} mm  {v*area*rho/1000:6.2f} g  {100*v/tot:5.1f} %")
if sup_layers:
    print("  support in layers", min(sup_layers), "-", max(sup_layers), f"(Z {min(sup_z)}-{max(sup_z)} mm), sections:", len(sup_layers))
