"""Part B figures for APSD-STEPPE (Chapter 3), built from the team's own STL exports.

Usage: python3 make_figs.py <coarse.stl> <validated.stl> <out_dir>
"""
import sys, os, math, json
import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

coarse_p, fine_p, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "figure.dpi": 150,
                     "savefig.bbox": "tight", "font.family": "DejaVu Sans"})
BLUE, ORANGE, GREEN, RED, GREY = "#2f6db5", "#e07b28", "#3a9a5b", "#c8372d", "#888888"

coarse = trimesh.load(coarse_p, process=False)
fine = trimesh.load(fine_p, process=False)
R = 19.9 / 2
results = {}


# ---------------------------------------------------------------- Figure B1
def shade(mesh, light=np.array([-0.4, -0.6, 0.7])):
    light = light / np.linalg.norm(light)
    d = np.clip(mesh.face_normals @ light, 0, 1)
    base = np.array([0.55, 0.70, 0.90])
    return np.c_[np.outer(0.35 + 0.65 * d, base), np.ones(len(d))]


def draw(ax, mesh, lw, title):
    pc = Poly3DCollection(mesh.triangles, facecolors=shade(mesh),
                          edgecolors=(0.1, 0.1, 0.2, 0.55), linewidths=lw)
    ax.add_collection3d(pc)
    ax.set_xlim(-50, 0); ax.set_ylim(-25, 25); ax.set_zlim(-50, 25)
    ax.set_box_aspect((50, 50, 75))
    ax.view_init(elev=22, azim=-125)
    ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)"); ax.set_zlabel("z (mm)")
    ax.set_title(title)


fig = plt.figure(figsize=(12, 6.2))
a1 = fig.add_subplot(1, 2, 1, projection="3d")
draw(a1, coarse, 0.35, f"coarse.stl (Onshape 'Coarse')\n{len(coarse.faces):,} triangles · 82.7 KB")
a2 = fig.add_subplot(1, 2, 2, projection="3d")
draw(a2, fine, 0.08, f"validated.stl (Onshape 'Fine')\n{len(fine.faces):,} triangles · 1,275.7 KB")
fig.suptitle("Figure B1 – The same APSD-STEPPE solid at two tessellation resolutions", fontsize=13, y=0.98)
fig.text(0.5, 0.03, "Both meshes: watertight, 1 body, 0 degenerate facets, consistent outward normals "
         "(mesh_report.csv). Flat faces use few triangles in both; curved stem, holes and R10/R25 profile "
         "are where the extra triangles go.", ha="center", fontsize=9, color="#333")
fig.savefig(f"{out}/B1_coarse_vs_fine_mesh.png"); plt.close(fig)


# ---------------------------------------------------------------- Figure B2
def stem_section(mesh, x=-30.0):
    s = mesh.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0])
    loops = [s.vertices[e.points][:, 1:] for e in s.entities]
    outer = max(loops, key=lambda L: np.hypot(L[:, 0], L[:, 1]).mean())
    ang = np.arctan2(outer[:, 1], outer[:, 0])
    order = np.argsort(ang)
    pts = outer[order]
    ang = np.unique(np.round(ang[order], 9))
    return pts, ang


fig, axs = plt.subplots(1, 2, figsize=(14, 5.4), gridspec_kw=dict(width_ratios=[1.35, 1]))
ax = axs[0]
for mesh, name, col in [(coarse, "coarse.stl", ORANGE), (fine, "validated.stl", BLUE)]:
    vv = mesh.vertices; rr = np.hypot(vv[:, 1], vv[:, 2])
    sel = (np.abs(rr - R) < 0.003) & (np.abs(vv[:, 0] + 20) < 0.01)   # ring of vertices at x = -20
    a = np.unique(np.round(np.arctan2(vv[sel, 2], vv[sel, 1]), 7))
    steps = np.diff(np.r_[a, a[0] + 2 * np.pi])
    eps = R * (1 - np.cos(steps / 2))
    phi_all, dev_all = [], []
    for ai, st in zip(a, steps):
        phi = np.linspace(ai, ai + st, 40); b = st / 2
        r_poly = R * np.cos(b) / np.cos(phi - (ai + b))
        phi_all.append(phi); dev_all.append(R - r_poly)
    phi_all = np.degrees(np.concatenate(phi_all)) % 360; dev_all = np.concatenate(dev_all)
    o = np.argsort(phi_all)
    ax.plot(phi_all[o], dev_all[o], color=col, lw=1.3,
            label=f"{name}: {len(a)} ring vertices, max gap {np.degrees(steps.max()):.2f}°, max error {eps.max():.4f} mm")
    results[name] = dict(ring_vertices=int(len(a)), max_step_deg=float(np.degrees(steps.max())),
                         max_chord_error_mm=float(eps.max()))
ax.axhline(0.05, color=RED, ls="--", lw=1.2, label="exercise limit 0.05 mm")
ax.set_xlim(0, 360); ax.set_ylim(0, 0.072); ax.set_xticks(range(0, 361, 45))
ax.set_xlabel("angle around stem axis (deg)"); ax.set_ylabel("gap between ideal circle and mesh (mm)")
ax.set_title("Measured on your meshes: radial gap around the Ø19.9 stem\n(each arch = one chord; arch height = chord error)", fontsize=10)
ax.legend(fontsize=8.3, loc="upper left", frameon=True, framealpha=0.95)
ax.grid(alpha=0.25)

ax = axs[1]
n = np.arange(8, 161)
ax.plot(n, R * (1 - np.cos(np.pi / n)), color="#222", lw=1.6, label=r"$\varepsilon_{max}=r(1-\cos\frac{\pi}{n})$, r = 9.95 mm")
ax.axhline(0.05, color=RED, ls="--", lw=1.2, label="exercise limit 0.05 mm")
ax.set_yscale("log"); ax.set_xlabel("number of equal chord segments n"); ax.set_ylabel("max radial error (mm)")
ax.set_ylim(0.0012, 1.2)
e31 = R * (1 - math.cos(math.pi / 31)); e32 = R * (1 - math.cos(math.pi / 32))
ax.plot(31, e31, "o", color=RED, ms=6); ax.plot(32, e32, "o", color=GREEN, ms=6)
ax.annotate("n = 31 → 0.0511 mm (too few)", (31, e31), (68, 0.068), fontsize=8.5, color=RED, arrowprops=dict(arrowstyle="-", color=RED))
ax.annotate("n_min = 32 → 0.0479 mm ✓", (32, e32), (60, 0.020), fontsize=8.5, color=GREEN, arrowprops=dict(arrowstyle="-", color=GREEN))
ec = results["coarse.stl"]["max_chord_error_mm"]; ef = results["validated.stl"]["max_chord_error_mm"]
ax.plot(29, ec, "s", color=ORANGE, ms=7)
ax.annotate(f"coarse.stl: worst gap ≈ 29 equal segs\n→ {ec:.4f} mm (fails)", (29, ec), (48, 0.25), fontsize=8.5,
            color=ORANGE, arrowprops=dict(arrowstyle="-", color=ORANGE))
ax.plot(144, ef, "s", color=BLUE, ms=7)
ax.annotate(f"validated.stl: 144 segs\n→ {ef:.4f} mm ✓", (144, ef), (95, 0.006), fontsize=8.5, color=BLUE,
            arrowprops=dict(arrowstyle="-", color=BLUE))
ax.set_title("Q2: theory vs. your two exports", fontsize=10)
ax.legend(fontsize=8, loc="lower left", frameon=False); ax.grid(alpha=0.25, which="both")
fig.suptitle("Figure B2 – How well each mesh approximates the Ø19.9 mm stem (Q2)", fontsize=13, y=1.01)
fig.savefig(f"{out}/B2_stem_chord_error.png"); plt.close(fig)


# ------------------------------------------------- Figure B3 (chord geometry)
fig, ax = plt.subplots(figsize=(6.4, 5.2))
nn = 8  # exaggerated for legibility
th = np.linspace(0, 2 * np.pi, 400)
ax.plot(np.cos(th), np.sin(th), color=GREY)
v = np.array([[math.cos(2 * math.pi * k / nn), math.sin(2 * math.pi * k / nn)] for k in range(nn + 1)])
ax.plot(v[:, 0], v[:, 1], color=BLUE, lw=1.6); ax.plot(v[:-1, 0], v[:-1, 1], "o", color=BLUE, ms=4)
ax.plot([0, v[0, 0]], [0, v[0, 1]], color="#444", lw=1); ax.plot([0, v[1, 0]], [0, v[1, 1]], color="#444", lw=1)
mid = (v[0] + v[1]) / 2; ma = math.pi / nn
ax.plot([0, math.cos(ma)], [0, math.sin(ma)], ":", color="#444")
ax.plot([mid[0], math.cos(ma)], [mid[1], math.sin(ma)], color=RED, lw=3)
ax.annotate(r"$\varepsilon_{max}$", (math.cos(ma), math.sin(ma)), (1.12, 0.62), color=RED, fontsize=13,
            arrowprops=dict(arrowstyle="->", color=RED))
ax.text(0.30, 0.03, r"$\pi/n$", fontsize=12); ax.text(0.45, -0.12, "r", fontsize=12)
ax.text(0.22 * math.cos(ma) + 0.02, 0.22 * math.sin(ma) + 0.02, "", fontsize=10)
ax.text(0.36, 0.30, r"$r\cos(\pi/n)$", fontsize=11, color="#444", rotation=math.degrees(ma))
ax.text(0.40, 0.42, "r", fontsize=12)
ax.set_aspect("equal"); ax.axis("off")
ax.set_title("Figure B3 – Where the chord formula comes from\n"
             r"(n = 8 drawn for legibility; your stem needs n ≥ 32)", fontsize=11)
ax.text(0, -1.3, r"$\varepsilon_{max} = r - r\cos(\pi/n) = r\,(1-\cos(\pi/n))$", ha="center", fontsize=12)
fig.savefig(f"{out}/B3_chord_formula_sketch.png"); plt.close(fig)


# ----------------------------------------------- Figure B4 (Q3 facet / plane)
ZP = 5.0
F = 2836
tri = fine.triangles[F]; nrm = fine.face_normals[F]
names = ["P1", "P2", "P3"]
z = tri[:, 2]
crossings = []
for i, j in [(0, 1), (1, 2), (2, 0)]:
    zi, zj = z[i], z[j]
    if (min(zi, zj) < ZP < max(zi, zj)):
        alpha = (ZP - zj) / (zi - zj)
        p = alpha * tri[i] + (1 - alpha) * tri[j]
        crossings.append(dict(edge=f"{names[i]}{names[j]}", i=names[i], j=names[j], alpha=float(alpha),
                              point=[float(c) for c in p]))
results["Q3"] = dict(file="validated.stl", facet_index_0based=F, zp=ZP,
                     vertices={n_: [float(c) for c in tri[k]] for k, n_ in enumerate(names)},
                     normal=[float(c) for c in nrm], crossings=crossings)
A, B = np.array(crossings[0]["point"]), np.array(crossings[1]["point"])

fig = plt.figure(figsize=(16, 5.6))
# (a) 3D context
ax = fig.add_subplot(1, 3, 1, projection="3d")
TT = fine.triangles; stem_mask = (TT[:, :, 0].max(1) < -19.99) & (np.hypot(TT[:, :, 1], TT[:, :, 2]).max(1) < 10.1)
pc = Poly3DCollection(fine.triangles[stem_mask], facecolors=shade(fine)[stem_mask], edgecolors=(0, 0, 0, 0.15), linewidths=0.05)
ax.add_collection3d(pc)
ax.add_collection3d(Poly3DCollection([tri + 0.08 * nrm], facecolors=RED, edgecolors=RED, linewidths=2.5))
ax.plot([A[0], B[0]], [A[1], B[1]], [ZP, ZP], color="#0b5d2a", lw=2.5)
xx, yy = np.meshgrid([-52, -18], [-13, 13])
ax.plot_surface(xx, yy, np.full_like(xx, ZP, dtype=float), color=GREEN, alpha=0.25)
ax.set_xlim(-52, -18); ax.set_ylim(-13, 13); ax.set_zlim(-13, 13); ax.set_box_aspect((34, 26, 26))
ax.view_init(elev=28, azim=70)
ax.set_xlabel("x"); ax.set_ylabel("y"); ax.set_zlabel("z")
ax.set_title(f"(a) Facet #{F} (red sliver) on the stem,\nslicing plane z = {ZP} mm (green)", fontsize=10)

# (b) facet in its own x–z view
ax = fig.add_subplot(1, 3, 2)
T = np.vstack([tri, tri[0]])
ax.fill(T[:, 0], T[:, 2], color=RED, alpha=0.15); ax.plot(T[:, 0], T[:, 2], color=RED, lw=1.5)
ax.axhline(ZP, color=GREEN, lw=1.5, ls="--"); ax.text(-19.2, ZP + 0.008, f"z_p = {ZP:.1f}", color=GREEN)
for k, n_ in enumerate(names):
    off = {"P1": (0.3, -0.022), "P2": (0.5, 0.0), "P3": (-11.5, -0.038)}[n_]
    ax.plot(tri[k, 0], tri[k, 2], "ko", ms=4)
    ax.text(tri[k, 0] + off[0], tri[k, 2] + off[1], f"{n_} ({tri[k,0]:.3f}, {tri[k,1]:.4f}, {tri[k,2]:.4f})", fontsize=7.5)
for c, P_, lab, dx in [(crossings[0], A, "A", 0.5), (crossings[1], B, "B", -10.5)]:
    ax.plot(P_[0], P_[2], "o", color=GREEN, ms=7, mec="k")
    ax.text(P_[0] + dx, P_[2] + 0.015, f"{lab} on {c['edge']}, α = {c['alpha']:.4f}", fontsize=8, color="#145a2c")
ax.plot([A[0], B[0]], [A[2], B[2]], color=GREEN, lw=3)
ax.set_xlabel("x (mm)"); ax.set_ylabel("z (mm)  [stretched]")
ax.set_xlim(-48, -13); ax.set_ylim(4.925, 5.42)
ax.set_title("(b) The facet seen along y; segment AB is where the plane cuts it", fontsize=10)
ax.text(-30, 5.27, f"outward normal n = ({nrm[0]:.4f}, {nrm[1]:.4f}, {nrm[2]:.4f})\n"
        f"edge P3P1: both ends at z = {z[0]:.4f}\n→ entirely below plane, not crossed", fontsize=8)

# (c) full contour at z = zp
ax = fig.add_subplot(1, 3, 3)
s = fine.section(plane_origin=[0, 0, ZP], plane_normal=[0, 0, 1])
for e in s.entities:
    L = s.vertices[e.points]
    ax.plot(L[:, 0], L[:, 1], color=BLUE, lw=1.1)
ax.plot([A[0], B[0]], [A[1], B[1]], color=RED, lw=4, solid_capstyle="butt", label="segment AB from facet #%d" % F)
ax.set_aspect("equal"); ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)")
ax.legend(loc="lower left", fontsize=8, frameon=False)
ax.set_title(f"(c) All facet segments at z = {ZP} chained into closed contours\n"
             f"({len(s.entities)} closed loop(s) in this slice)", fontsize=10)
fig.suptitle("Figure B4 – Q3: intersecting one STL facet with a horizontal slicing plane", fontsize=13, y=1.01)
fig.savefig(f"{out}/B4_facet_plane_intersection.png"); plt.close(fig)


# ----------------------------------------------- Figure B5 (Q4 layers, H1)
h, H = 0.20, float(fine.bounds[1, 0] - fine.bounds[0, 0])  # H1: rotate 90° about Y, flange back face (x=0) on bed
N = math.ceil(round(H / h, 6))
picks = [(25, "teardrop flange body\n(R25 / R10 outline)"), (80, "Ø39 collar"), (215, "stem crossing the Ø4 cross-hole\n(ring splits into 2 islands)")]
fig = plt.figure(figsize=(17, 5.6))
gs = fig.add_gridspec(1, 4, width_ratios=[1.15, 1, 1, 1], wspace=0.38)
ax = fig.add_subplot(gs[0])
# side silhouette in build frame: z' = -x, horizontal = z (original)
for xs in np.linspace(-49.9, -0.1, 250):
    pass
prof = []
for zb in np.arange(0.1, H, 0.2):
    sec = fine.section(plane_origin=[-zb, 0, 0], plane_normal=[1, 0, 0])
    if sec is None: continue
    zz = sec.vertices[:, 2]; prof.append((zb, zz.min(), zz.max()))
prof = np.array(prof)
ax.fill_betweenx(prof[:, 0], prof[:, 1], prof[:, 2], color="#cfdcef")
ax.plot(prof[:, 1], prof[:, 0], color=BLUE, lw=1); ax.plot(prof[:, 2], prof[:, 0], color=BLUE, lw=1)
ax.axhline(0, color="k", lw=2); ax.text(-48, -2.2, "build plate (flange back face down)", fontsize=8)
for k, lab in picks:
    zk = (k - 0.5) * h
    ax.axhline(zk, color=RED, lw=1.2, ls="--"); ax.text(27, zk, f" layer {k}\n z' = {zk:.1f}", fontsize=8, color=RED, va="center")
ax.set_xlim(-52, 40); ax.set_ylim(-4, 53)
ax.set_xlabel("original z (mm)"); ax.set_ylabel("build height z' (mm)")
ax.set_title(f"H1 orientation (rotate 90° about Y)\nH = {H:.1f} mm, h = {h:.2f} mm → N = ⌈H/h⌉ = {N}\nSlicer Lab reported: 250 layers", fontsize=10)
results["Q4"] = dict(run="H1", H_mm=H, h_mm=h, N_est=N, N_reported=250, layers={})
for g, (k, lab) in enumerate(picks, start=1):
    ax = fig.add_subplot(gs[g]); zk = (k - 0.5) * h
    sec = fine.section(plane_origin=[-zk, 0, 0], plane_normal=[1, 0, 0])
    from shapely.geometry import Polygon
    loops = [Polygon(sec.vertices[e.points][:, 1:]) for e in sec.entities]
    loops.sort(key=lambda p: -p.area)
    area = 0.0; islands = 0
    for i, p in enumerate(loops):
        inside = any(q.contains(p.representative_point()) for q in loops[:i] if q.area > p.area)
        xy = np.array(p.exterior.coords)
        if inside:
            ax.fill(xy[:, 0], xy[:, 1], color="white", ec=BLUE, lw=1.0); area -= p.area
        else:
            ax.fill(xy[:, 0], xy[:, 1], color="#cfdcef", ec=BLUE, lw=1.2); area += p.area; islands += 1
    ax.set_aspect("equal"); ax.set_xlim(-27, 27); ax.set_ylim(-52, 27)
    ax.set_xlabel("y (mm)"); ax.set_ylabel("original z (mm)")
    ax.set_title(f"Layer {k} (z' = {zk:.1f} mm): {lab}\nsection area ≈ {area:.0f} mm²", fontsize=9.5)
    results["Q4"]["layers"][k] = dict(z_build=zk, area_mm2=float(area), islands=islands)
fig.suptitle("Figure B5 – Q4: layer count and three representative layers for the H1 baseline", fontsize=13, y=1.02)
fig.savefig(f"{out}/B5_layers_H1.png"); plt.close(fig)

with open(f"{out}/partB_figure_values.json", "w") as f:
    json.dump(results, f, indent=2)
print(json.dumps(results, indent=2))
