"""Slice Bath Toy Boat for Bambu Lab A1 mini via Bambu Studio CLI and render G-code toolpath & color previews.

1. Wraps the 3 PIP bodies in cad/out/bath_boat_pip.3mf into a single parent assembly <object id="99">
   while keeping all <basematerials> and face color indices intact.
2. Runs Bambu Studio CLI headless slicing (--orient 0 --arrange 1 --slice 0) across 3 A1 mini profiles:
   - std_020: 0.20mm Standard @BBL A1M (2 walls, 15% infill)
   - draft_024_3w: 0.24mm Draft @BBL A1M (3 walls, 15% infill)
   - watertight_020_3w: 0.20mm Standard @BBL A1M (3 walls, 20% gyroid infill)
3. Parses real extruded G-code paths from watertight_020_3w/plate_1.gcode (both G1 and G2/G3 arcs).
4. Renders 3 diagnostic figures in cad/slicer/:
   - slicer_a1m_overview.png (3D G-code preview on 180x180 A1 mini bed + feature time bars + table)
   - slicer_a1m_layers.png (Z=5, 16, 22, 36 mm toolpaths + 0.424 mm PIP clearance zoom inset)
   - slicer_a1m_colors.png (AMS lite 4-color preview vs Z-height swap vs comparison & Z=22 mm color slice)
"""
import json
import math
import pathlib
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

THREEMF_NS = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
ET.register_namespace("", THREEMF_NS)

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.collections import LineCollection
from matplotlib.patches import FancyBboxPatch, Patch, Rectangle
from mpl_toolkits.mplot3d.art3d import Line3DCollection
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
CAD_OUT = ROOT / "cad" / "out"
STL_PATH = CAD_OUT / "bath_boat.stl"
THREEMF_PATH = CAD_OUT / "bath_boat_pip.3mf"
SLICER_DIR = ROOT / "cad" / "slicer"

BAMBU_EXE = pathlib.Path(r"C:\Users\makim\AppData\Local\Programs\Bambu Studio\bambu-studio.exe")
BBL_DIR = pathlib.Path(r"C:\Users\makim\AppData\Local\Programs\Bambu Studio\resources\profiles\BBL")

# CAD total solid volume in cm^3 (from cad/out/eval.json)
CAD_TOTAL_VOL_CM3 = 174.35392
DOWNFLOOD_LIMIT_MASS_G = 181.0


def setup_font():
    font_path = pathlib.Path("C:/Windows/Fonts/YuGothM.ttc")
    if font_path.exists():
        font_manager.fontManager.addfont(str(font_path))
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=str(font_path)).get_name()
    plt.rcParams["axes.unicode_minus"] = False


def _tag(name: str) -> str:
    return f"{{{THREEMF_NS}}}{name}"


def _rewrite_3mf_model(src_3mf: pathlib.Path, dst_3mf: pathlib.Path, transform_fn) -> bool:
    """Safely parse, transform, and rewrite 3D/3dmodel.model inside a 3MF archive via ElementTree."""
    with zipfile.ZipFile(src_3mf, "r") as zin:
        entries = [(info, zin.read(info.filename)) for info in zin.infolist()]
    root = ET.fromstring(dict((i.filename, d) for i, d in entries)["3D/3dmodel.model"])
    changed = transform_fn(root)
    if src_3mf == dst_3mf and changed is False:
        return False
    xml_out = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    target = dst_3mf.with_suffix(".3mf.tmp") if src_3mf == dst_3mf else dst_3mf
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zout:
        for info, data in entries:
            zout.writestr(info, xml_out if info.filename == "3D/3dmodel.model" else data)
    if target != dst_3mf:
        shutil.move(str(target), str(dst_3mf))
    return True


def wrap_3mf_as_single_assembly(p3mf: pathlib.Path) -> bool:
    """Wrap object ids 2, 3, 4 into one parent assembly object id='99' so auto-arrange keeps PIP bodies locked."""

    def _xform(root):
        res = root.find(_tag("resources"))
        build = root.find(_tag("build"))
        existing = [o for o in res.findall(_tag("object")) if o.attrib.get("id") == "99"]
        if existing:
            return False
        obj_ids = [o.attrib["id"] for o in res.findall(_tag("object")) if o.attrib.get("type") == "model"]
        asm = ET.SubElement(res, _tag("object"), {"id": "99", "name": "BathBoat_PIP", "type": "model"})
        comps = ET.SubElement(asm, _tag("components"))
        for oid in obj_ids:
            ET.SubElement(comps, _tag("component"), {"objectid": oid})
        for item in list(build):
            build.remove(item)
        ET.SubElement(build, _tag("item"), {"objectid": "99"})
        return True

    return _rewrite_3mf_model(p3mf, p3mf, _xform)


def load_flat_profile(subdir: str, name: str) -> dict:
    p = BBL_DIR / subdir / f"{name}.json"
    if not p.exists():
        for cand in (BBL_DIR / subdir).glob("*.json"):
            try:
                d = json.loads(cand.read_text(encoding="utf-8"))
                if d.get("name") == name:
                    p = cand
                    break
            except Exception:
                pass
    d = json.loads(p.read_text(encoding="utf-8"))
    inh = d.get("inherits")
    if inh:
        base = load_flat_profile(subdir, inh)
        base.update(d)
        base.pop("inherits", None)
        return base
    return d


def slice_case(case_id: str, proc_name: str, overrides: dict, disable_arc: bool = True) -> dict:
    out_case = SLICER_DIR / case_id
    if out_case.exists():
        shutil.rmtree(out_case)
    out_case.mkdir(parents=True, exist_ok=True)

    m = load_flat_profile("machine", "Bambu Lab A1 mini 0.4 nozzle")
    p = load_flat_profile("process", proc_name)
    f = load_flat_profile("filament", "Bambu PLA Basic @BBL A1M")
    p["enable_support"] = "0"
    if disable_arc:
        p["enable_arc_fitting"] = "0"
    for k, v in overrides.items():
        p[k] = v

    mp = out_case / "machine.json"
    pp = out_case / "process.json"
    fp = out_case / "filament.json"
    mp.write_text(json.dumps(m, indent=2), encoding="utf-8")
    pp.write_text(json.dumps(p, indent=2), encoding="utf-8")
    fp.write_text(json.dumps(f, indent=2), encoding="utf-8")

    cmd = [
        str(BAMBU_EXE),
        "--orient",
        "0",
        "--arrange",
        "1",
        "--load-settings",
        f"{mp};{pp}",
        "--load-filaments",
        str(fp),
        "--slice",
        "0",
        "--outputdir",
        str(out_case),
        str(STL_PATH),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if r.returncode != 0 or not (out_case / "plate_1.gcode").exists():
        if disable_arc:
            return slice_case(case_id, proc_name, overrides, disable_arc=False)
        raise RuntimeError(f"Slicing failed for {case_id}: exit={r.returncode}, stderr={r.stderr[-300:]}")

    res = json.loads((out_case / "result.json").read_text(encoding="utf-8"))
    gcode_lines = (out_case / "plate_1.gcode").read_text(encoding="utf-8", errors="ignore").splitlines()
    hdr = "\n".join(gcode_lines[:40])

    def _m(pat, default=None):
        mm = re.search(pat, hdr)
        return mm.group(1) if mm else default

    total_time_str = _m(r"total estimated time:\s*([^\r\n;]+)", "")
    model_time_str = _m(r"model printing time:\s*([^;]+)", "").strip()
    total_layers = int(_m(r"total layer number:\s*(\d+)", "0"))
    len_mm = float(_m(r"total filament length \[mm\]\s*:\s*([0-9.]+)", "0"))
    vol_cm3 = float(_m(r"total filament volume \[cm\^3\]\s*:\s*([0-9.]+)", "0"))
    weight_g = float(_m(r"total filament weight \[g\]\s*:\s*([0-9.]+)", "0"))

    # Parse total seconds
    def _sec(s):
        h = int(m.group(1)) if (m := re.search(r"(\d+)h", s)) else 0
        mn = int(m.group(1)) if (m := re.search(r"(\d+)m", s)) else 0
        sc = int(m.group(1)) if (m := re.search(r"(\d+)s", s)) else 0
        return h * 3600 + mn * 60 + sc

    eff_rho = weight_g / CAD_TOTAL_VOL_CM3
    # Approx equilibrium draft interpolated between 0.50->8.43mm, 0.75->12.53mm, 0.90->15.05mm
    est_draft = float(np.interp(eff_rho, [0.50, 0.75, 0.90], [8.43, 12.53, 15.05]))

    return {
        "case_id": case_id,
        "process_profile": proc_name,
        "overrides": overrides,
        "model_time_str": model_time_str,
        "total_time_str": total_time_str,
        "total_time_s": _sec(total_time_str),
        "total_layers": total_layers,
        "filament_length_m": round(len_mm / 1000.0, 2),
        "filament_weight_g": round(weight_g, 2),
        "effective_density_g_cm3": round(eff_rho, 3),
        "estimated_draft_mm": round(est_draft, 1),
        "downflood_limit_mm": 17.5,
        "feature_type_times": res["sliced_plates"][0]["feature_type_times"],
        "gcode_path": str(out_case / "plate_1.gcode"),
    }


def _interp_arc(x0, y0, x1, y1, i_off, j_off, cw: bool, step_mm: float = 0.35):
    cx = x0 + i_off
    cy = y0 + j_off
    r = math.hypot(x0 - cx, y0 - cy)
    if r < 1e-6:
        return [(x0, y0, x1, y1)]
    a0 = math.atan2(y0 - cy, x0 - cx)
    a1 = math.atan2(y1 - cy, x1 - cx)
    da = a1 - a0
    if cw:
        if da >= 0:
            da -= 2.0 * math.pi
        if abs(da) < 1e-6 and math.hypot(x1 - x0, y1 - y0) < 1e-4:
            da = -2.0 * math.pi
    else:
        if da <= 0:
            da += 2.0 * math.pi
        if abs(da) < 1e-6 and math.hypot(x1 - x0, y1 - y0) < 1e-4:
            da = 2.0 * math.pi
    arc_len = abs(da) * r
    n_seg = max(4, min(64, int(math.ceil(arc_len / step_mm))))
    segs = []
    px, py = x0, y0
    for k in range(1, n_seg + 1):
        ang = a0 + da * (k / n_seg)
        nx = cx + r * math.cos(ang)
        ny = cy + r * math.sin(ang)
        segs.append((px, py, nx, ny))
        px, py = nx, ny
    return segs


def parse_gcode_layers(gcode_path: pathlib.Path):
    """Parse real extruded XY segments grouped by layer Z height and feature type."""
    lines = gcode_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    started = False
    cur_z = 0.0
    cur_feat = "Custom"
    x = y = z = 0.0
    layers = []
    cur_layer_segs = []  # (x0, y0, x1, y1, feat_group)

    def map_feat(raw: str) -> str:
        r = raw.strip()
        if r == "Outer wall":
            return "Outer wall"
        if r == "Inner wall":
            return "Inner wall"
        if r in ("Sparse infill", "Gap infill"):
            return "Sparse infill"
        if r in ("Internal solid infill", "Top surface", "Bottom surface", "Solid infill"):
            return "Solid/Surface"
        if r in ("Bridge", "Overhang wall"):
            return "Bridge"
        return "Other"

    num_re = re.compile(r"([XYZEFGIJ])([-+]?\d*\.?\d+)")

    for line in lines:
        if not started:
            if "; MACHINE_START_GCODE_END" in line:
                started = True
            continue
        if line.startswith("; filament end gcode"):
            break
        if line.startswith(";"):
            if line.startswith("; Z_HEIGHT:"):
                val = float(line.split(":", 1)[1].strip())
                if cur_layer_segs:
                    layers.append((cur_z, cur_layer_segs))
                    cur_layer_segs = []
                cur_z = val
            elif line.startswith("; FEATURE:"):
                cur_feat = map_feat(line.split(":", 1)[1])
            continue

        code = line.split(";", 1)[0].strip()
        if not code:
            continue
        if not (code.startswith("G0 ") or code.startswith("G1 ") or code.startswith("G2 ") or code.startswith("G3 ")):
            continue
        cmd = code[:2]
        vals = {}
        for k, v in num_re.findall(code[2:]):
            vals[k] = float(v)
        nx = vals.get("X", x)
        ny = vals.get("Y", y)
        nz = vals.get("Z", z)
        e_val = vals.get("E", 0.0)
        if e_val > 0.0 and (nx != x or ny != y or "I" in vals or "J" in vals) and cur_z > 0.0:
            if cur_feat != "Other":
                if cmd in ("G2", "G3"):
                    i_off = vals.get("I", 0.0)
                    j_off = vals.get("J", 0.0)
                    for sx0, sy0, sx1, sy1 in _interp_arc(x, y, nx, ny, i_off, j_off, cw=(cmd == "G2")):
                        cur_layer_segs.append((sx0, sy0, sx1, sy1, cur_feat))
                else:
                    cur_layer_segs.append((x, y, nx, ny, cur_feat))
        x, y, z = nx, ny, nz

    if cur_layer_segs:
        layers.append((cur_z, cur_layer_segs))

    # Find exact boat XY center from layer around Z=5.0 mm
    mid_layers = [segs for zv, segs in layers if 4.5 <= zv <= 5.5]
    pts_x = [s[0] for segs in mid_layers for s in segs] + [s[2] for segs in mid_layers for s in segs]
    pts_y = [s[1] for segs in mid_layers for s in segs] + [s[3] for segs in mid_layers for s in segs]
    cx = 0.5 * (min(pts_x) + max(pts_x))
    cy = 0.5 * (min(pts_y) + max(pts_y))
    return layers, cx, cy


FEAT_COLORS = {
    "Outer wall": "#ff7b29",
    "Inner wall": "#38bdf8",
    "Sparse infill": "#a855f7",
    "Solid/Surface": "#2dd4bf",
    "Bridge": "#facc15",
}

FEAT_LABELS_JA = {
    "Outer wall": "外周壁 (Outer wall)",
    "Inner wall": "内周壁 (Inner wall)",
    "Sparse infill": "インフィル (Sparse infill)",
    "Solid/Surface": "天面・底面ソリッド (Surface)",
    "Bridge": "ブリッジ・オーバーハング (Bridge)",
}

AMS_COLORS = {
    1: "#FF5A36",  # Coral Orange-Red (Hull)
    2: "#FFF5E4",  # Cream White (Cabin Roof Dome)
    3: "#FFD13B",  # Sunshine Yellow (Water Wheel, Lifebuoys, Chimney Ring)
    4: "#2EC4B6",  # Teal Green (Periscope Spinner)
}


def classify_ams_slot(x_rel: float, y_rel: float, z: float) -> int:
    """Classify extruded point into AMS lite Slot 1..4 matching cad/out/bath_boat_pip.3mf colors."""
    # Slot 4: Periscope_Spinner centered at (+12, 0)
    d_spin = math.hypot(x_rel - 12.0, y_rel)
    if (z <= 41.5 and d_spin <= 5.5) or (41.3 <= z <= 50.4 and d_spin <= 12.2):
        return 4
    # Slot 3: Chimney top yellow ring
    if z >= 54.8:
        return 3
    # Slot 3: Side lifebuoys at [-27..-9], |Y| >= 20.5, Z in [9.0..17.0]
    if 9.0 <= z <= 17.0 and -27.5 <= x_rel <= -8.5 and abs(y_rel) >= 20.5:
        return 3
    # Slot 3: Water_Wheel at (-48, 0) -> shaft/hub (|y|<=13.8 for z>16.6; spindle r<=5.6 for z<=16.6)
    if -62.0 <= x_rel <= -34.0:
        if z > 16.6 and z <= 29.3 and abs(y_rel) <= 13.8:
            return 3
        if z <= 16.6 and math.hypot(x_rel + 48.0, y_rel) <= 5.6:
            return 3
    # Slot 2: Cabin roof dome centered around X=-2..32 (|Y|<=22, Z in [36.6..40.4])
    if 36.6 <= z <= 40.4 and -4.0 <= x_rel <= 34.0 and abs(y_rel) <= 22.0:
        return 2
    # Slot 1: Main Coral Hull
    return 1


def classify_z_band_color(z: float) -> str:
    if z < 29.0:
        return AMS_COLORS[1]  # Coral Red (Hull + wheel)
    if z < 40.0:
        return AMS_COLORS[2]  # Cream White (Cabin dome & bow rim)
    if z < 55.0:
        return AMS_COLORS[4]  # Teal Green (Helm knob & chimney)
    return AMS_COLORS[3]      # Sunshine Yellow (Chimney crown ring)


def _closest_layer(layers, target_z: float):
    return min(layers, key=lambda item: abs(item[0] - target_z))


def _shade_hex(hex_col: str, x0: float, y0: float, x1: float, y1: float, zv: float) -> tuple:
    """Apply subtle directional + height shading to RGBA so 3D walls, cavities, and floors read clearly."""
    h = hex_col.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    dx = x1 - x0
    dy = y1 - y0
    seg_len = math.hypot(dx, dy) + 1e-9
    # Outward-ish edge normal dot light vector (-0.6, -0.7) + gentle Z height boost
    dir_shade = 0.84 + 0.14 * ((dy / seg_len) * (-0.55) + (-dx / seg_len) * (-0.65))
    z_shade = 0.78 + 0.22 * min(1.0, max(0.0, zv / 55.0))
    f = min(1.0, max(0.58, dir_shade * z_shade))
    return (r * f, g * f, b * f, 0.94)


def render_overview(summary: list, layers: list, cx: float, cy: float, out_path: pathlib.Path):
    paper = "#181b20"
    card_bg = "#20242b"
    ink = "#f1f5f9"
    muted = "#94a3b8"

    fig = plt.figure(figsize=(15.6, 8.6), dpi=150, facecolor=paper)
    fig.text(
        0.03,
        0.955,
        "Bambu Studio (A1 mini 0.4mmノズル) 実スライス結果 & ツールパス可視化",
        fontsize=15,
        fontweight="bold",
        color=ink,
    )
    fig.text(
        0.03,
        0.922,
        "対象モデル: bath_boat.stl (148×82×60 mm / 3ボディPIP配置)  |  ビルドプレート: Bambu Lab A1 mini (180×180×180 mm)  |  サポート: なし (45°自己支持)",
        fontsize=10.2,
        color=muted,
    )

    # Left: 3D Isometric G-code toolpath on A1 mini build plate (elev=46 lets us look down into the hollow hull tub)
    ax3d = fig.add_axes([0.015, 0.09, 0.50, 0.79], projection="3d", facecolor=paper)
    ax3d.computed_zorder = False
    ax3d.set_box_aspect([180, 180, 92])
    ax3d.view_init(elev=46, azim=-56)
    ax3d.set_xlim(0, 180)
    ax3d.set_ylim(0, 180)
    ax3d.set_zlim(0, 82)
    ax3d.axis("off")

    # Draw 180x180 A1 mini textured PEI bed grid strictly behind the boat (zorder=1)
    grid_segs = []
    for v in range(0, 181, 15):
        grid_segs.append([(0, v, 0), (180, v, 0)])
        grid_segs.append([(v, 0, 0), (v, 180, 0)])
    bed_col = Line3DCollection(grid_segs, colors="#334155", linewidths=0.55, alpha=0.75)
    bed_col.set_zorder(1)
    ax3d.add_collection3d(bed_col)
    border = [[(0, 0, 0), (180, 0, 0)], [(180, 0, 0), (180, 180, 0)], [(180, 180, 0), (0, 180, 0)], [(0, 180, 0), (0, 0, 0)]]
    border_col = Line3DCollection(border, colors="#64748b", linewidths=1.3)
    border_col.set_zorder(1)
    ax3d.add_collection3d(border_col)
    ax3d.text(12, 8, 1.0, "A1 mini Bed (180×180 mm)", color="#cbd5e1", fontsize=8.5, fontweight="bold", zorder=1)

    # Combine all boat 3D segments into ONE Line3DCollection so mplot3d depth-sorts segment-by-segment in true 3D!
    all_segs = []
    all_cols = []
    for li, (zv, segs) in enumerate(layers):
        is_surface_key = (3.3 <= zv <= 3.7) or (16.3 <= zv <= 16.7) or (zv >= 59.7)
        keep_dense = (li % 3 == 0) or is_surface_key
        for x0, y0, x1, y1, ft in segs:
            if ft in ("Outer wall", "Bridge") or (ft == "Solid/Surface" and keep_dense) or (li % 5 == 0):
                all_segs.append([(x0, y0, zv), (x1, y1, zv)])
                all_cols.append(_shade_hex(FEAT_COLORS[ft], x0, y0, x1, y1, zv))

    boat_col = Line3DCollection(all_segs, colors=all_cols, linewidths=0.68)
    boat_col.set_zorder(2)
    ax3d.add_collection3d(boat_col)

    ax3d.set_title("③ 水密強化プロファイル (0.20mm / 壁3周 / Gyroid 20%) 3Dツールパスプレビュー", fontsize=11, color=ink, pad=2)
    handles = [Patch(facecolor=FEAT_COLORS[k], label=FEAT_LABELS_JA[k]) for k in ["Outer wall", "Inner wall", "Sparse infill", "Solid/Surface", "Bridge"]]
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.03, 0.025), fontsize=8.0, frameon=True, facecolor=card_bg, edgecolor="#334155", labelcolor=ink, ncol=3)

    # Top-right: Feature print time breakdown stacked horizontal bar chart
    ax_bar = fig.add_axes([0.55, 0.50, 0.42, 0.31], facecolor=card_bg)
    ax_bar.spines[["top", "right"]].set_visible(False)
    ax_bar.spines["left"].set_color("#475569")
    ax_bar.spines["bottom"].set_color("#475569")

    case_labels = [
        "① 0.20mm 標準\n(壁2周・15%)",
        "② 0.24mm 高速水密\n(壁3周・15%)",
        "③ 0.20mm 水密強化\n(壁3周・Gyroid 20%)",
    ]
    cats = [
        ("Outer wall", ["Outer wall", "Overhang wall"], FEAT_COLORS["Outer wall"], "外周壁+OH"),
        ("Inner wall", ["Inner wall"], FEAT_COLORS["Inner wall"], "内周壁"),
        ("Infill", ["Sparse infill", "Gap infill"], FEAT_COLORS["Sparse infill"], "インフィル"),
        ("Surface", ["Top surface", "Bottom surface", "Internal solid infill"], FEAT_COLORS["Solid/Surface"], "天・底・ソリッド"),
        ("Bridge", ["Bridge"], FEAT_COLORS["Bridge"], "ブリッジ"),
        ("Travel/Prep", ["Travel", "Skirt", "Brim", "Custom"], "#64748b", "移動・準備"),
    ]
    y_pos = np.arange(len(summary))
    left_m = np.zeros(len(summary))
    for _, raw_keys, col, lbl in cats:
        vals_min = np.array([sum(c["feature_type_times"].get(rk, 0.0) for rk in raw_keys) / 60.0 for c in summary])
        ax_bar.barh(y_pos, vals_min, left=left_m, height=0.52, color=col, edgecolor="#181b20", linewidth=0.6, label=lbl)
        left_m += vals_min

    for idx, c in enumerate(summary):
        ax_bar.text(left_m[idx] + 4.0, y_pos[idx], f"{c['total_time_str']} ({c['filament_weight_g']:.1f} g)", va="center", fontsize=8.8, color=ink, fontweight="bold")

    ax_bar.set_yticks(y_pos)
    ax_bar.set_yticklabels(case_labels, fontsize=8.8, color=ink)
    ax_bar.invert_yaxis()
    ax_bar.set_xlim(0, max(left_m) * 1.42)
    ax_bar.set_xlabel("特徴別の実造形所要時間 [分] (Bambu Studio result.json 実測)", fontsize=8.8, color=muted)
    ax_bar.tick_params(colors=muted, labelsize=8.5)
    ax_bar.grid(axis="x", color="#334155", ls="--", alpha=0.5)
    ax_bar.set_title("A1 mini プロファイル別 工程内訳・総時間比較", fontsize=11, color=ink, loc="left", pad=34)
    ax_bar.legend(loc="lower left", bbox_to_anchor=(0.0, 1.01), fontsize=7.6, frameon=True, facecolor=paper, edgecolor="#334155", labelcolor=ink, ncol=6)

    # Bottom-right: Summary table card
    ax_tbl = fig.add_axes([0.55, 0.04, 0.42, 0.38], facecolor=card_bg)
    ax_tbl.axis("off")
    ax_tbl.add_patch(FancyBboxPatch((0.0, 0.0), 1.0, 1.0, boxstyle="round,pad=0.02,rounding_size=0.03", facecolor=card_bg, edgecolor="#334155", linewidth=1.2, transform=ax_tbl.transAxes))
    ax_tbl.text(0.03, 0.90, "A1 mini 実スライス諸元・浮力余裕サマリー (浸水限界 181.0 g / Z=17.5 mm)", fontsize=10.0, fontweight="bold", color=ink, transform=ax_tbl.transAxes)

    cols_x = [0.03, 0.31, 0.43, 0.56, 0.70, 0.85]
    headers = ["設定名", "層数", "重量 / 長さ", "見かけ密度", "平衡喫水", "予想時間"]
    for xh, htxt in zip(cols_x, headers):
        ax_tbl.text(xh, 0.77, htxt, fontsize=8.5, fontweight="bold", color="#38bdf8", transform=ax_tbl.transAxes)
    ax_tbl.plot([0.02, 0.98], [0.73, 0.73], color="#475569", lw=1.0, transform=ax_tbl.transAxes)

    short_names = [
        "① 0.20mm 標準 (壁2・15%)",
        "② 0.24mm 高速 (壁3・15%)",
        "③ 0.20mm 水密 (壁3・20%)",
    ]
    row_ys = [0.60, 0.43, 0.26]
    for sname, c, ry in zip(short_names, summary, row_ys):
        ax_tbl.text(cols_x[0], ry, sname, fontsize=8.3, color=ink, transform=ax_tbl.transAxes)
        ax_tbl.text(cols_x[1], ry, f"{c['total_layers']} 層", fontsize=8.3, color=ink, transform=ax_tbl.transAxes)
        ax_tbl.text(cols_x[2], ry, f"{c['filament_weight_g']:.1f}g / {c['filament_length_m']:.1f}m", fontsize=8.3, color=ink, transform=ax_tbl.transAxes)
        ax_tbl.text(cols_x[3], ry, f"{c['effective_density_g_cm3']:.2f} g/cm³", fontsize=8.3, color=ink, transform=ax_tbl.transAxes)
        ax_tbl.text(cols_x[4], ry, f"{c['estimated_draft_mm']:.1f} mm (浮)", fontsize=8.3, color="#2dd4bf", fontweight="bold", transform=ax_tbl.transAxes)
        ax_tbl.text(cols_x[5], ry, f"{c['total_time_str']}", fontsize=8.3, color="#ff7b29", fontweight="bold", transform=ax_tbl.transAxes)
        ax_tbl.plot([0.02, 0.98], [ry - 0.07, ry - 0.07], color="#334155", lw=0.6, transform=ax_tbl.transAxes)

    note = (
        f"• サポート材なし (enable_support=0)：全300層 (0.20mm) が 45° 軸受とオーバーハングで完結。\n"
        f"• 推奨は壁3周の ② ({summary[1]['total_time_str']}) または ③ ({summary[2]['total_time_str']}、円弧G2/G3有効時 約3時間30分)。"
    )
    ax_tbl.text(0.03, 0.045, note, fontsize=8.0, color=muted, transform=ax_tbl.transAxes)

    fig.savefig(out_path, facecolor=paper)
    plt.close(fig)


def _draw_layer_panel(ax, z_actual: float, segs: list, cx: float, cy: float, title: str, lw: float = 1.0):
    ax.set_facecolor("#1e2024")
    ax.set_aspect("equal")
    ax.set_xlim(-82, 82)
    ax.set_ylim(-48, 48)
    ax.spines[["top", "right", "bottom", "left"]].set_color("#334155")
    ax.tick_params(colors="#64748b", labelsize=7.5)
    ax.grid(color="#2d333d", ls="-", lw=0.5)

    for ft in ["Sparse infill", "Solid/Surface", "Inner wall", "Bridge", "Outer wall"]:
        pts = [[(x0 - cx, y0 - cy), (x1 - cx, y1 - cy)] for x0, y0, x1, y1, f in segs if f == ft]
        if pts:
            ax.add_collection(LineCollection(pts, colors=FEAT_COLORS[ft], linewidths=lw, alpha=0.92))
    ax.set_title(title, fontsize=10.2, fontweight="bold", color="#f1f5f9", loc="left", pad=6)


def render_layers(layers: list, cx: float, cy: float, out_path: pathlib.Path):
    paper = "#181b20"
    ink = "#f1f5f9"
    muted = "#94a3b8"

    fig = plt.figure(figsize=(15.4, 9.0), dpi=150, facecolor=paper)
    fig.text(
        0.03,
        0.955,
        "Bambu Studio A1 mini 実Gコード レイヤー断面レビュー (③ 水密強化・壁3周・Gyroid 20%・サポートなし)",
        fontsize=14.5,
        fontweight="bold",
        color=ink,
    )
    fig.text(
        0.03,
        0.923,
        "G1セグメント化された実際の押出パスを描画  |  赤橙=外周壁 / 青=内周壁 / 紫=Gyroidインフィル / 緑青=ソリッド面 / 黄=ブリッジ",
        fontsize=9.8,
        color=muted,
    )

    specs = [
        (5.0, [0.04, 0.50, 0.44, 0.37], "Layer Z = 5.0 mm：下部船体 (壁3周・Gyroid 20%・PIP軸隙間)"),
        (16.0, [0.53, 0.50, 0.44, 0.37], "Layer Z = 16.0 mm：水密スタンドパイプ & 90°ジェット流路 & 乾いた空間"),
        (22.0, [0.04, 0.06, 0.44, 0.37], "Layer Z = 22.0 mm：高床スピルウェイ内 4枚羽根水車 & 側面救命浮き輪"),
        (36.0, [0.53, 0.06, 0.44, 0.37], "Layer Z = 36.0 mm：45°自己支持ドーム屋根 & スピナー支柱・煙突"),
    ]

    for idx, (tz, rect, ttl) in enumerate(specs):
        z_act, segs = _closest_layer(layers, tz)
        ax = fig.add_axes(rect)
        _draw_layer_panel(ax, z_act, segs, cx, cy, f"{ttl} [実Z={z_act:.1f}mm]", lw=1.15)
        ax.set_xlabel("X_rel [mm]", fontsize=8.0, color=muted)
        ax.set_ylabel("Y_rel [mm]", fontsize=8.0, color=muted)

        # Add zoomed inset on Layer Z = 5.0 mm around Periscope_Spinner (+12, 0)
        if idx == 0:
            axin = ax.inset_axes([0.64, 0.07, 0.34, 0.46])
            axin.set_facecolor("#111317")
            axin.set_aspect("equal")
            axin.set_xlim(1.0, 23.0)
            axin.set_ylim(-11.0, 11.0)
            for ft in ["Sparse infill", "Solid/Surface", "Inner wall", "Bridge", "Outer wall"]:
                pts = [
                    [(x0 - cx, y0 - cy), (x1 - cx, y1 - cy)]
                    for x0, y0, x1, y1, f in segs
                    if f == ft and (-2 <= x0 - cx <= 26 or -2 <= x1 - cx <= 26)
                ]
                if pts:
                    axin.add_collection(LineCollection(pts, colors=FEAT_COLORS[ft], linewidths=1.35))
            axin.set_xticks([])
            axin.set_yticks([])
            for sp in axin.spines.values():
                sp.set_edgecolor("#facc15")
                sp.set_linewidth(1.3)
            axin.set_title("PIP 軸隙間拡大 (0.424mm)", fontsize=7.8, color="#facc15", pad=3, bbox=dict(facecolor="#111317", edgecolor="none", pad=1.5))
            ax.indicate_inset_zoom(axin, edgecolor="#facc15", lw=1.0)

        # Add zoomed inset on Layer Z = 22.0 mm around Water_Wheel (-48, 0)
        if idx == 2:
            axin2 = ax.inset_axes([0.64, 0.50, 0.34, 0.45])
            axin2.set_facecolor("#111317")
            axin2.set_aspect("equal")
            axin2.set_xlim(-63.0, -33.0)
            axin2.set_ylim(-16.0, 16.0)
            for ft in ["Sparse infill", "Solid/Surface", "Inner wall", "Bridge", "Outer wall"]:
                pts = [
                    [(x0 - cx, y0 - cy), (x1 - cx, y1 - cy)]
                    for x0, y0, x1, y1, f in segs
                    if f == ft and (-65 <= x0 - cx <= -31 or -65 <= x1 - cx <= -31)
                ]
                if pts:
                    axin2.add_collection(LineCollection(pts, colors=FEAT_COLORS[ft], linewidths=1.35))
            axin2.set_xticks([])
            axin2.set_yticks([])
            for sp in axin2.spines.values():
                sp.set_edgecolor("#2dd4bf")
                sp.set_linewidth(1.3)
            axin2.set_title("船尾パドル水車パス拡大", fontsize=7.8, color="#2dd4bf", pad=3, bbox=dict(facecolor="#111317", edgecolor="none", pad=1.5))
            ax.indicate_inset_zoom(axin2, edgecolor="#2dd4bf", lw=1.0)

    fig.savefig(out_path, facecolor=paper)
    plt.close(fig)


def render_colors(layers: list, cx: float, cy: float, base_time_s: int, base_weight_g: float, out_path: pathlib.Path):
    paper = "#181b20"
    card_bg = "#20242b"
    ink = "#f1f5f9"
    muted = "#94a3b8"

    # Count exact per-layer active AMS slots across the 300 real sliced layers
    total_swaps = 0
    prev_last_slot = None
    ams_all_segs = []
    ams_all_cols = []
    zband_all_segs = []
    zband_all_cols = []

    for li, (zv, segs) in enumerate(layers):
        layer_slots = set()
        is_color_cap = (14.6 <= zv <= 15.8) or (39.6 <= zv <= 40.3) or (zv >= 59.6)
        keep_layer = (li % 2 == 0) or is_color_cap or (li == len(layers) - 1)
        for x0, y0, x1, y1, ft in segs:
            mx = 0.5 * (x0 + x1) - cx
            my = 0.5 * (y0 + y1) - cy
            sl = classify_ams_slot(mx, my, zv)
            layer_slots.add(sl)
            if ft in ("Outer wall", "Bridge") or (ft == "Solid/Surface" and (is_color_cap or li % 3 == 0)) or (li % 5 == 0):
                ams_all_segs.append([(x0, y0, zv), (x1, y1, zv)])
                ams_all_cols.append(_shade_hex(AMS_COLORS[sl], x0, y0, x1, y1, zv))
                zband_all_segs.append([(x0, y0, zv), (x1, y1, zv)])
                zband_all_cols.append(_shade_hex(classify_z_band_color(zv), x0, y0, x1, y1, zv))
        # Bambu minimizes swaps per layer by keeping previous extruder first when present
        if prev_last_slot is not None and len(layer_slots) > 0:
            if len(layer_slots) == 1:
                only = next(iter(layer_slots))
                if only != prev_last_slot:
                    total_swaps += 1
                prev_last_slot = only
            else:
                if prev_last_slot in layer_slots:
                    total_swaps += len(layer_slots) - 1
                    other = [s for s in sorted(layer_slots) if s != prev_last_slot]
                    prev_last_slot = other[-1]
                else:
                    total_swaps += len(layer_slots)
                    prev_last_slot = sorted(layer_slots)[-1]
        elif len(layer_slots) > 0:
            prev_last_slot = sorted(layer_slots)[-1]
            total_swaps += max(0, len(layer_slots) - 1)

    # Estimate time and purge for AMS lite full 4-color (approx 50s/swap + ~0.38g/swap flush+tower)
    ams_extra_s = total_swaps * 50
    ams_total_s = base_time_s + ams_extra_s
    ams_purge_g = round(total_swaps * 0.38, 1)
    ams_total_g = round(base_weight_g + ams_purge_g, 1)

    def _fmt_hms(sec: int) -> str:
        h = sec // 3600
        m = (sec % 3600) // 60
        return f"{h}時間{m:02d}分"

    fig = plt.figure(figsize=(15.6, 8.8), dpi=150, facecolor=paper)
    fig.text(
        0.03,
        0.955,
        "A1 mini 造形時の「色」の選択肢：単色 / 高さレイヤー色替え / AMS lite 4色フルマルチカラー",
        fontsize=14.8,
        fontweight="bold",
        color=ink,
    )
    fig.text(
        0.03,
        0.922,
        "cad/out/bath_boat_pip.3mf には4色が設定済み  |  180×180mm A1 mini プレート上の実ツールパスに対して各色分け方式の仕上がり・時間・廃材を比較",
        fontsize=10.0,
        color=muted,
    )

    bed_segs = []
    for v in range(20, 161, 20):
        bed_segs.append([(20, v, 0), (160, v, 0)])
        bed_segs.append([(v, 20, 0), (v, 160, 0)])

    # Panel 1 (Left): AMS lite 4-color full multi-color 3D preview (elev=46 reveals deck, dome, spinner, wheel, buoys)
    ax1 = fig.add_axes([0.015, 0.14, 0.32, 0.74], projection="3d", facecolor=paper)
    ax1.computed_zorder = False
    ax1.set_box_aspect([180, 180, 92])
    ax1.view_init(elev=46, azim=-56)
    ax1.set_xlim(10, 170)
    ax1.set_ylim(20, 160)
    ax1.set_zlim(0, 76)
    ax1.axis("off")

    bed1 = Line3DCollection(bed_segs, colors="#334155", linewidths=0.5, alpha=0.65)
    bed1.set_zorder(1)
    ax1.add_collection3d(bed1)
    col1 = Line3DCollection(ams_all_segs, colors=ams_all_cols, linewidths=0.68)
    col1.set_zorder(2)
    ax1.add_collection3d(col1)
    ax1.set_title(f"③ AMS lite 4色フルカラー\n(3MFパーツ別完全再現 / 交換約{total_swaps}回)", fontsize=10.8, color=ink, pad=4)

    # Panel 2 (Center): Z-height 4-color swap mode 3D preview
    ax2 = fig.add_axes([0.345, 0.14, 0.32, 0.74], projection="3d", facecolor=paper)
    ax2.computed_zorder = False
    ax2.set_box_aspect([180, 180, 92])
    ax2.view_init(elev=46, azim=-56)
    ax2.set_xlim(10, 170)
    ax2.set_ylim(20, 160)
    ax2.set_zlim(0, 76)
    ax2.axis("off")

    bed2 = Line3DCollection(bed_segs, colors="#334155", linewidths=0.5, alpha=0.65)
    bed2.set_zorder(1)
    ax2.add_collection3d(bed2)
    col2 = Line3DCollection(zband_all_segs, colors=zband_all_cols, linewidths=0.68)
    col2.set_zorder(2)
    ax2.add_collection3d(col2)
    ax2.set_title("② 高さ(Z層) 4色切り替え (おすすめ)\n(Z=29 / 40 / 55mmで交換計3回のみ！)", fontsize=10.8, color="#2dd4bf", pad=4)

    # Shared AMS 4-slot color legend along bottom-left/center
    slot_handles = [
        Patch(facecolor=AMS_COLORS[1], label="Slot 1: コーラルレッド (Hull船体)"),
        Patch(facecolor=AMS_COLORS[2], label="Slot 2: クリーム白 (キャビン屋根 / Z29-40層)"),
        Patch(facecolor=AMS_COLORS[3], label="Slot 3: イエロー (水車・浮き輪・煙突先端)"),
        Patch(facecolor=AMS_COLORS[4], label="Slot 4: ティール (舵輪スピナー)"),
    ]
    fig.legend(handles=slot_handles, loc="lower left", bbox_to_anchor=(0.03, 0.025), fontsize=8.4, frameon=True, facecolor=card_bg, edgecolor="#334155", labelcolor=ink, ncol=2)

    # Right top: Z=22.0 mm AMS lite 4-color slice inset showing hull, waterwheel, spinner colored cleanly
    ax_z22 = fig.add_axes([0.68, 0.50, 0.295, 0.37], facecolor="#1e2024")
    ax_z22.set_aspect("equal")
    ax_z22.set_xlim(-80, 80)
    ax_z22.set_ylim(-46, 46)
    ax_z22.spines[["top", "right", "bottom", "left"]].set_color("#334155")
    ax_z22.tick_params(colors=muted, labelsize=7.5)
    ax_z22.grid(color="#2d333d", lw=0.5)
    z22_act, z22_segs = _closest_layer(layers, 22.0)
    by_slot = {1: [], 2: [], 3: [], 4: []}
    for x0, y0, x1, y1, ft in z22_segs:
        sl = classify_ams_slot(0.5 * (x0 + x1) - cx, 0.5 * (y0 + y1) - cy, z22_act)
        by_slot[sl].append([(x0 - cx, y0 - cy), (x1 - cx, y1 - cy)])
    for sl in [1, 2, 3, 4]:
        if by_slot[sl]:
            ax_z22.add_collection(LineCollection(by_slot[sl], colors=AMS_COLORS[sl], linewidths=1.1, alpha=0.95))
    ax_z22.set_title(f"AMS 4色割り当て実スライス断面 (Z={z22_act:.1f} mm)", fontsize=10.0, fontweight="bold", color=ink, loc="left", pad=6)
    ax_z22.text(-48, 22, "水車: Slot3(黄)", fontsize=7.8, color=AMS_COLORS[3], ha="center", fontweight="bold")
    ax_z22.text(12, 20, "スピナー: Slot4(緑)", fontsize=7.8, color=AMS_COLORS[4], ha="center", fontweight="bold")
    ax_z22.text(62, -37, "船体: Slot1(赤)", fontsize=7.8, color=AMS_COLORS[1], ha="center", fontweight="bold", bbox=dict(facecolor="#1e2024", edgecolor="none", pad=1.0))

    # Right bottom: 3-mode comparison card
    ax_cmp = fig.add_axes([0.68, 0.04, 0.295, 0.41], facecolor=card_bg)
    ax_cmp.axis("off")
    ax_cmp.add_patch(FancyBboxPatch((0.0, 0.0), 1.0, 1.0, boxstyle="round,pad=0.02,rounding_size=0.03", facecolor=card_bg, edgecolor="#334155", linewidth=1.2, transform=ax_cmp.transAxes))
    ax_cmp.text(0.04, 0.89, "3つの色分けモード比較 (③ 0.20mm / 壁3周基準)", fontsize=9.8, fontweight="bold", color=ink, transform=ax_cmp.transAxes)

    modes = [
        (
            "① 単色造形 (AMSなし / STLそのまま)",
            f"時間: {_fmt_hms(base_time_s)} (0.24mm高速なら約2時間40分)\n消費: {base_weight_g:.1f} g (廃材 0 g)  |  交換: 0回  |  完成重: {base_weight_g:.1f} g (浮く)",
            0.66,
            ink,
        ),
        (
            "② 高さ(Z層)色替え (一押し・廃材極少)",
            f"時間: 約{_fmt_hms(base_time_s + 270)}  |  消費: 約{base_weight_g + 3.0:.1f} g (廃材 ~3 g)\n交換: 3回 (Z=29/40/55mmでpause/AMS切替) | 船重: {base_weight_g:.1f} g",
            0.40,
            "#2dd4bf",
        ),
        (
            "③ AMS lite 4色フルマルチカラー (3MF色維持)",
            f"推定時間: 約{_fmt_hms(ams_total_s)} (交換約{total_swaps}回)\n総消費: 約{ams_total_g} g (廃材+タワー 約{ams_purge_g} g) | 船重: {base_weight_g:.1f} g(浮)",
            0.13,
            "#ffd13b",
        ),
    ]
    for title_m, desc_m, yy, col_m in modes:
        ax_cmp.text(0.04, yy + 0.11, title_m, fontsize=8.8, fontweight="bold", color=col_m, transform=ax_cmp.transAxes)
        ax_cmp.text(0.05, yy - 0.02, desc_m, fontsize=7.9, color=muted, transform=ax_cmp.transAxes)
        if yy > 0.2:
            ax_cmp.plot([0.03, 0.97], [yy - 0.05, yy - 0.05], color="#334155", lw=0.7, transform=ax_cmp.transAxes)

    fig.savefig(out_path, facecolor=paper)
    plt.close(fig)
    return {"ams_layer_swaps": total_swaps, "ams_est_time": _fmt_hms(ams_total_s), "ams_est_purge_g": ams_purge_g, "ams_est_total_g": ams_total_g}


def export_color_variant_3mf(src_3mf: pathlib.Path, dst_3mf: pathlib.Path, mode: str):
    """Export 1-color, 2-color, or 3-color grouped 3MF variants from the wrapped 4-color 3MF."""
    color_maps = {
        "1color": lambda name: "#FF5A36",
        "2color": lambda name: "#FF5A36" if name in ("Hull", "Hull face 1") else "#FFD13B",
        "3color": lambda name: "#FF5A36" if name == "Hull" else ("#2EC4B6" if name in ("Hull face 1", "Periscope_Spinner") else "#FFD13B"),
    }
    mapper = color_maps[mode]

    def _xform(root):
        for base in root.findall(f".//{_tag('basematerials')}/{_tag('base')}"):
            base.attrib["displaycolor"] = mapper(base.attrib.get("name", ""))
        return True

    _rewrite_3mf_model(src_3mf, dst_3mf, _xform)


def classify_2color_ams_slot(x_rel: float, y_rel: float, z: float) -> int:
    sl = classify_ams_slot(x_rel, y_rel, z)
    return 3 if sl in (3, 4) else 1


def classify_3color_ams_slot(x_rel: float, y_rel: float, z: float) -> int:
    sl = classify_ams_slot(x_rel, y_rel, z)
    if sl in (2, 4):
        return 4
    if sl == 3:
        return 3
    return 1


def count_layer_swaps(layers: list, cx: float, cy: float, slot_fn) -> int:
    total_swaps = 0
    prev_last = None
    for zv, segs in layers:
        layer_slots = set()
        for x0, y0, x1, y1, _ in segs:
            layer_slots.add(slot_fn(0.5 * (x0 + x1) - cx, 0.5 * (y0 + y1) - cy, zv))
        if not layer_slots:
            continue
        if prev_last is None:
            prev_last = sorted(layer_slots)[-1]
            total_swaps += len(layer_slots) - 1
        elif len(layer_slots) == 1:
            only = next(iter(layer_slots))
            if only != prev_last:
                total_swaps += 1
            prev_last = only
        else:
            if prev_last in layer_slots:
                total_swaps += len(layer_slots) - 1
                others = [s for s in sorted(layer_slots) if s != prev_last]
                prev_last = others[-1]
            else:
                total_swaps += len(layer_slots)
                prev_last = sorted(layer_slots)[-1]
    return total_swaps


def _fmt_hm(sec: int) -> str:
    h = sec // 3600
    m = (sec % 3600) // 60
    return f"{h}h{m:02d}m"


def render_123colors(
    layers_020: list,
    layers_024: list,
    cx: float,
    cy: float,
    c2_024: dict,
    c3_020: dict,
    out_path: pathlib.Path,
) -> dict:
    paper = "#181b20"
    card_bg = "#20242b"
    ink = "#f1f5f9"
    muted = "#94a3b8"

    # Build 4 3D previews from watertight_020 layers
    p_1c_segs, p_1c_cols = [], []
    p_2c_segs, p_2c_cols = [], []
    p_3c_segs, p_3c_cols = [], []
    p_z3_segs, p_z3_cols = [], []

    for li, (zv, segs) in enumerate(layers_020):
        is_cap = (14.6 <= zv <= 15.8) or (39.6 <= zv <= 40.3) or (zv >= 59.6)
        for x0, y0, x1, y1, ft in segs:
            if not (ft in ("Outer wall", "Bridge") or (ft == "Solid/Surface" and (is_cap or li % 3 == 0)) or (li % 5 == 0)):
                continue
            mx = 0.5 * (x0 + x1) - cx
            my = 0.5 * (y0 + y1) - cy
            s2 = classify_2color_ams_slot(mx, my, zv)
            s3 = classify_3color_ams_slot(mx, my, zv)
            z_col = AMS_COLORS[1] if zv < 29.0 else (AMS_COLORS[3] if zv < 40.0 else AMS_COLORS[4])

            seg3d = [(x0, y0, zv), (x1, y1, zv)]
            p_1c_segs.append(seg3d)
            p_1c_cols.append(_shade_hex(AMS_COLORS[1], x0, y0, x1, y1, zv))
            p_2c_segs.append(seg3d)
            p_2c_cols.append(_shade_hex(AMS_COLORS[s2], x0, y0, x1, y1, zv))
            p_3c_segs.append(seg3d)
            p_3c_cols.append(_shade_hex(AMS_COLORS[s3], x0, y0, x1, y1, zv))
            p_z3_segs.append(seg3d)
            p_z3_cols.append(_shade_hex(z_col, x0, y0, x1, y1, zv))

    # Count exact filament swaps on both 0.24mm (250 layers) and 0.20mm (300 layers)
    swaps_2c_024 = count_layer_swaps(layers_024, cx, cy, classify_2color_ams_slot)
    swaps_2c_020 = count_layer_swaps(layers_020, cx, cy, classify_2color_ams_slot)
    swaps_3c_024 = count_layer_swaps(layers_024, cx, cy, classify_3color_ams_slot)
    swaps_3c_020 = count_layer_swaps(layers_020, cx, cy, classify_3color_ams_slot)

    # Native Bambu arc-ON reference base times (verified earlier with Bambu Studio CLI):
    # draft_024_3w arc-ON = 2h 35m 20s (9320 s), watertight_020_3w arc-ON = 3h 30m 17s (12617 s)
    base_024_arc, base_024_g1 = 9320, int(c2_024["total_time_s"])
    base_020_arc, base_020_g1 = 12617, int(c3_020["total_time_s"])
    w_024, w_020 = float(c2_024["filament_weight_g"]), float(c3_020["filament_weight_g"])

    def _entry(label, method, colors_used, sw024, sw020, sec_per_sw, g_per_sw):
        t024_arc = base_024_arc + sw024 * sec_per_sw
        t024_g1 = base_024_g1 + sw024 * sec_per_sw
        t020_arc = base_020_arc + sw020 * sec_per_sw
        t020_g1 = base_020_g1 + sw020 * sec_per_sw
        p024 = round(sw024 * g_per_sw, 1)
        p020 = round(sw020 * g_per_sw, 1)
        return {
            "label": label,
            "method": method,
            "colors": colors_used,
            "swaps_024mm": sw024,
            "swaps_020mm": sw020,
            "time_024mm_arc_s": t024_arc,
            "time_024mm_g1_s": t024_g1,
            "time_024mm_range": f"{_fmt_hm(t024_arc)}~{_fmt_hm(t024_g1)}",
            "time_020mm_arc_s": t020_arc,
            "time_020mm_g1_s": t020_g1,
            "time_020mm_range": f"{_fmt_hm(t020_arc)}~{_fmt_hm(t020_g1)}",
            "purge_024mm_g": p024,
            "purge_020mm_g": p020,
            "total_024mm_g": round(w_024 + p024, 1),
            "total_020mm_g": round(w_020 + p020, 1),
            "boat_weight_020mm_g": round(w_020, 1),
            "draft_mm": f"{c2_024['estimated_draft_mm']}~{c3_020['estimated_draft_mm']}",
        }

    patterns = [
        _entry("① 1色 (単色)", "STL / 1color.3mf", 1, 0, 0, 0, 0.0),
        _entry("②-A 2色 (高さZ層)", "Z=29mm 切替", 2, 1, 1, 90, 1.0),
        _entry("③-A 3色 (高さZ層)", "Z=29/40mm 切替", 3, 2, 2, 90, 1.0),
        _entry("②-B 2色 (AMSパーツ)", "2color.3mf", 2, swaps_2c_024, swaps_2c_020, 50, 0.38),
        _entry("③-B 3色 (AMSパーツ)", "3color.3mf", 3, swaps_3c_024, swaps_3c_020, 50, 0.38),
    ]

    fig = plt.figure(figsize=(16.0, 9.4), dpi=150, facecolor=paper)
    fig.text(
        0.025,
        0.958,
        "A1 mini 1色・2色・3色パターン比較（見た目プレビュー・交換回数・印刷時間・浮力確認）",
        fontsize=15.0,
        fontweight="bold",
        color=ink,
    )
    fig.text(
        0.025,
        0.927,
        "出力3MF: bath_boat_pip_1color.3mf / _2color.3mf / _3color.3mf  |  壁3周 水密仕様 (0.24mm 高速 112.3 g vs 0.20mm 高精細 116.1 g / 浸水限界 181.0 g)",
        fontsize=10.0,
        color=muted,
    )

    bed_segs = []
    for v in range(20, 161, 20):
        bed_segs.append([(20, v, 0), (160, v, 0)])
        bed_segs.append([(v, 20, 0), (v, 160, 0)])

    panels_3d = [
        ([0.01, 0.49, 0.24, 0.335], p_1c_segs, p_1c_cols, f"① 1色パターン (単色)\n0.24mm {patterns[0]['time_024mm_range']}\n0.20mm {patterns[0]['time_020mm_range']}", ink),
        ([0.255, 0.49, 0.24, 0.335], p_2c_segs, p_2c_cols, f"②-B 2色 (AMSパーツ別)\n赤船体＋黄(水車/舵輪/浮輪/煙突)\n交換 {swaps_2c_024} / {swaps_2c_020}回", "#FFD13B"),
        ([0.50, 0.49, 0.24, 0.335], p_3c_segs, p_3c_cols, f"③-B 3色 (AMSパーツ別)\n＋ティール(舵輪・屋根)追加\n交換 {swaps_3c_024} / {swaps_3c_020}回", "#38bdf8"),
        ([0.745, 0.49, 0.24, 0.335], p_z3_segs, p_z3_cols, "②-A / ③-A 高さZ層切替\nZ=29/40mm 交換1〜2回のみ\n廃材 1〜2g (推奨!)", "#2dd4bf"),
    ]
    for rect, s3d, c3d, ttl, tcol in panels_3d:
        ax = fig.add_axes(rect, projection="3d", facecolor=paper)
        ax.computed_zorder = False
        ax.set_box_aspect([180, 180, 92])
        ax.view_init(elev=46, azim=-56)
        ax.set_xlim(15, 165)
        ax.set_ylim(25, 155)
        ax.set_zlim(0, 76)
        ax.axis("off")
        bc = Line3DCollection(bed_segs, colors="#334155", linewidths=0.45, alpha=0.65)
        bc.set_zorder(1)
        ax.add_collection3d(bc)
        mc = Line3DCollection(s3d, colors=c3d, linewidths=0.62)
        mc.set_zorder(2)
        ax.add_collection3d(mc)
        ax.set_title(ttl, fontsize=9.2, fontweight="bold", color=tcol, pad=6)

    # Bottom-left: Print time horizontal bar chart (0.24mm vs 0.20mm)
    ax_b = fig.add_axes([0.13, 0.08, 0.36, 0.35], facecolor=card_bg)
    ax_b.spines[["top", "right"]].set_visible(False)
    ax_b.spines["left"].set_color("#475569")
    ax_b.spines["bottom"].set_color("#475569")

    y_idx = np.arange(len(patterns))
    h024 = np.array([p["time_024mm_g1_s"] / 3600.0 for p in patterns])
    h020 = np.array([p["time_020mm_g1_s"] / 3600.0 for p in patterns])

    ax_b.barh(y_idx - 0.18, h024, height=0.33, color="#2dd4bf", label="0.24mm 高速水密 (壁3周・250層)")
    ax_b.barh(y_idx + 0.18, h020, height=0.33, color="#ff7b29", label="0.20mm 水密強化 (壁3周・300層)")
    for i, p in enumerate(patterns):
        ax_b.text(h024[i] + 0.12, y_idx[i] - 0.18, _fmt_hm(p["time_024mm_arc_s"]) + "~" + _fmt_hm(p["time_024mm_g1_s"]), va="center", fontsize=7.6, color="#2dd4bf", fontweight="bold")
        ax_b.text(h020[i] + 0.12, y_idx[i] + 0.18, _fmt_hm(p["time_020mm_arc_s"]) + "~" + _fmt_hm(p["time_020mm_g1_s"]), va="center", fontsize=7.6, color="#ff7b29", fontweight="bold")

    ax_b.set_yticks(y_idx)
    ax_b.set_yticklabels([p["label"] for p in patterns], fontsize=8.4, color=ink)
    ax_b.invert_yaxis()
    ax_b.set_xlim(0, max(h020) * 1.42)
    ax_b.set_xlabel("推定印刷時間 [時間] (円弧ON基準 〜 G1分割実測)", fontsize=8.5, color=muted)
    ax_b.tick_params(colors=muted, labelsize=8.0)
    ax_b.grid(axis="x", color="#334155", ls="--", alpha=0.5)
    ax_b.set_title("色パターン別の推定印刷時間比較 (A1 mini)", fontsize=10.5, fontweight="bold", color=ink, loc="left", pad=26)
    ax_b.legend(loc="lower left", bbox_to_anchor=(0.0, 1.01), fontsize=7.6, frameon=True, facecolor=paper, edgecolor="#334155", labelcolor=ink, ncol=2)

    # Bottom-right: Detailed comparison table card
    ax_t = fig.add_axes([0.525, 0.05, 0.46, 0.40], facecolor=card_bg)
    ax_t.axis("off")
    ax_t.add_patch(FancyBboxPatch((0.0, 0.0), 1.0, 1.0, boxstyle="round,pad=0.02,rounding_size=0.03", facecolor=card_bg, edgecolor="#334155", linewidth=1.2, transform=ax_t.transAxes))
    ax_t.text(0.025, 0.90, "1・2・3色パターン別 印刷時間 & フィラメント消費一覧 (すべて船重112〜116gで浮く)", fontsize=9.4, fontweight="bold", color=ink, transform=ax_t.transAxes)

    xs_c = [0.025, 0.25, 0.39, 0.59, 0.79]
    hdrs = ["パターン", "交換(24/20)", "0.24mm 高速", "0.20mm 水密", "総消費 0.20(廃材)"]
    for xh, ht in zip(xs_c, hdrs):
        ax_t.text(xh, 0.78, ht, fontsize=8.1, fontweight="bold", color="#38bdf8", transform=ax_t.transAxes)
    ax_t.plot([0.02, 0.98], [0.74, 0.74], color="#475569", lw=1.0, transform=ax_t.transAxes)

    ry_list = [0.63, 0.50, 0.37, 0.24, 0.11]
    row_cols = [ink, "#2dd4bf", "#2dd4bf", "#FFD13B", "#38bdf8"]
    for p, ry, rc in zip(patterns, ry_list, row_cols):
        sw_txt = f"{p['swaps_024mm']} / {p['swaps_020mm']}回"
        ax_t.text(xs_c[0], ry, p["label"], fontsize=8.0, fontweight="bold", color=rc, transform=ax_t.transAxes)
        ax_t.text(xs_c[1], ry, sw_txt, fontsize=7.9, color=ink, transform=ax_t.transAxes)
        ax_t.text(xs_c[2], ry, p["time_024mm_range"], fontsize=7.9, color="#2dd4bf", transform=ax_t.transAxes)
        ax_t.text(xs_c[3], ry, p["time_020mm_range"], fontsize=7.9, color="#ff7b29", transform=ax_t.transAxes)
        ax_t.text(xs_c[4], ry, f"{p['total_020mm_g']}g ({p['purge_020mm_g']}g)", fontsize=7.9, color=muted, transform=ax_t.transAxes)
        if ry > 0.15:
            ax_t.plot([0.02, 0.98], [ry - 0.055, ry - 0.055], color="#334155", lw=0.6, transform=ax_t.transAxes)

    ax_t.text(0.025, 0.02, "※ 浮き輪と舵輪まで色分けする②-B/③-Bは交換増のため時間増。時短＆色分けなら②-A/③-A(高さ切替)が最適。", fontsize=7.6, color=muted, transform=ax_t.transAxes)

    fig.savefig(out_path, facecolor=paper)
    plt.close(fig)
    return patterns


def export_optimized_4color_3mf(src_3mf: pathlib.Path, dst_3mf: pathlib.Path, mode: str) -> dict:
    """Reassign per-triangle material indices (p1) via ElementTree DOM to eliminate swaps in hidden internal shafts."""
    counts = {0: 0, 1: 0, 2: 0, 8: 0, 9: 0}

    def _xform(root):
        res = root.find(_tag("resources"))
        for obj in res.findall(_tag("object")):
            oid = obj.attrib.get("id", "")
            mesh = obj.find(_tag("mesh"))
            if mesh is None:
                continue
            verts_z = [float(v.attrib["z"]) for v in mesh.findall(f"{_tag('vertices')}/{_tag('vertex')}")]
            for tri in mesh.findall(f"{_tag('triangles')}/{_tag('triangle')}"):
                v1, v2, v3 = int(tri.attrib["v1"]), int(tri.attrib["v2"]), int(tri.attrib["v3"])
                zc = (verts_z[v1] + verts_z[v2] + verts_z[v3]) / 3.0
                if mode == "smart":
                    if oid == "2":
                        idx_val = int(tri.attrib.get("p1", "0"))
                        counts[idx_val if idx_val in counts else 2] += 1
                        continue
                    new_p1 = (0 if zc < 40.4 else 8) if oid == "3" else (0 if zc < 16.5 else 9)
                elif mode == "fast":  # fast
                    if oid == "4":
                        new_p1 = 0 if zc < 16.5 else 9
                    elif 36.6 <= zc <= 40.4:
                        new_p1 = 1
                    elif 40.4 < zc <= 50.2:
                        new_p1 = 8
                    elif zc >= 54.8:
                        new_p1 = 2
                    else:
                        new_p1 = 0
                else:  # zband (Pattern 4)
                    if zc < 29.0:
                        new_p1 = 0
                    elif zc < 40.0:
                        new_p1 = 1
                    elif zc < 50.5:
                        new_p1 = 8
                    elif zc < 54.8:
                        new_p1 = 0
                    else:
                        new_p1 = 2
                tri.attrib["pid"] = "1"
                tri.attrib["p1"] = str(new_p1)
                counts[new_p1] += 1
        return True

    _rewrite_3mf_model(src_3mf, dst_3mf, _xform)
    return counts


def classify_smart_4color_slot(x_rel: float, y_rel: float, z: float) -> int:
    # Visible Periscope_Spinner helm knob only above cream roof (z >= 40.4 mm)
    if z >= 40.4 and math.hypot(x_rel - 12.0, y_rel) <= 12.2 and z <= 50.4:
        return 4
    # Chimney top yellow crown
    if z >= 54.8:
        return 3
    # Side lifebuoys
    if 9.0 <= z <= 16.4 and -27.5 <= x_rel <= -8.5 and abs(y_rel) >= 20.5:
        return 3
    # Visible Water_Wheel above stern spillway floor (z >= 16.5 mm)
    if 16.5 <= z <= 29.3 and -62.0 <= x_rel <= -34.0 and abs(y_rel) <= 13.8:
        return 3
    # Cream White cabin roof dome (Spinner inside dome keeps Coral Red for zero 3-color layers)
    if 36.6 <= z <= 40.4 and -4.0 <= x_rel <= 34.0 and abs(y_rel) <= 22.0:
        return 2
    return 1


def classify_fast_4color_slot(x_rel: float, y_rel: float, z: float) -> int:
    # Only visible Water_Wheel blades share layers with Hull (16.5..29.3 mm)
    if 16.5 <= z <= 29.3 and -62.0 <= x_rel <= -34.0 and abs(y_rel) <= 13.8:
        return 3
    # Upper Z-coordinated 4-color bands (0 in-layer swaps)
    if 36.6 <= z <= 40.4:
        return 2
    if 40.4 < z <= 50.2:
        return 4
    if z >= 54.8:
        return 3
    return 1


def classify_zband_4color_slot(x_rel: float, y_rel: float, z: float) -> int:
    if z < 29.0:
        return 1
    if z < 40.0:
        return 2
    if z < 50.5:
        return 4
    if z < 54.8:
        return 1
    return 3


def render_4color_opt(
    layers_020: list,
    layers_024: list,
    cx: float,
    cy: float,
    c2_024: dict,
    c3_020: dict,
    out_path: pathlib.Path,
) -> list:
    paper = "#181b20"
    card_bg = "#20242b"
    ink = "#f1f5f9"
    muted = "#94a3b8"

    cls_fns = [
        classify_ams_slot,
        classify_smart_4color_slot,
        classify_fast_4color_slot,
        classify_zband_4color_slot,
    ]
    segs_3d = [[], [], [], []]
    cols_3d = [[], [], [], []]

    for li, (zv, segs) in enumerate(layers_020):
        is_cap = (14.6 <= zv <= 15.8) or (39.6 <= zv <= 40.3) or (zv >= 59.6)
        for x0, y0, x1, y1, ft in segs:
            if not (ft in ("Outer wall", "Bridge") or (ft == "Solid/Surface" and (is_cap or li % 3 == 0)) or (li % 5 == 0)):
                continue
            mx = 0.5 * (x0 + x1) - cx
            my = 0.5 * (y0 + y1) - cy
            s3 = [(x0, y0, zv), (x1, y1, zv)]
            for idx_fn, fn in enumerate(cls_fns):
                sl = fn(mx, my, zv)
                segs_3d[idx_fn].append(s3)
                cols_3d[idx_fn].append(_shade_hex(AMS_COLORS[sl], x0, y0, x1, y1, zv))

    sw_024 = [count_layer_swaps(layers_024, cx, cy, fn) for fn in cls_fns]
    sw_020 = [count_layer_swaps(layers_020, cx, cy, fn) for fn in cls_fns]

    base_024_arc, base_024_g1 = 9320, int(c2_024["total_time_s"])
    base_020_arc, base_020_g1 = 12617, int(c3_020["total_time_s"])
    w_024, w_020 = float(c2_024["filament_weight_g"]), float(c3_020["filament_weight_g"])

    meta = [
        ("① 従来4色 (内部軸も別色)", "全層マルチカラー", 50, 0.38, "#f87171", "Z0-29が3色重複"),
        ("② スマート4色 (内部軸を統合)", "4color_smart.3mf", 50, 0.38, "#38bdf8", "最大2色・外観維持"),
        ("③ 超時短4色 (水車+上部協調)", "4color_fast.3mf", 50, 0.38, "#FFD13B", "水車のみ2色/上部Z帯"),
        ("④ 完全高さ4色 (Z層切替のみ)", "Z=29/40/50.5/54.8", 90, 1.0, "#2dd4bf", "各層1色(交換4回)"),
    ]

    strategies = []
    for i, (lbl, src, sec_sw, g_sw, col_acc, rule_desc) in enumerate(meta):
        s24, s20 = sw_024[i], sw_020[i]
        t24_a = base_024_arc + s24 * sec_sw
        t24_g = base_024_g1 + s24 * sec_sw
        t20_a = base_020_arc + s20 * sec_sw
        t20_g = base_020_g1 + s20 * sec_sw
        p24 = round(s24 * g_sw, 1)
        p20 = round(s20 * g_sw, 1)
        red_pct = round((1.0 - s20 / max(sw_020[0], 1)) * 100.0, 1)
        strategies.append({
            "label": lbl,
            "source": src,
            "rule": rule_desc,
            "swaps_024mm": s24,
            "swaps_020mm": s20,
            "swap_reduction_pct": red_pct,
            "time_024mm_arc_s": t24_a,
            "time_024mm_g1_s": t24_g,
            "time_024mm_range": f"{_fmt_hm(t24_a)}~{_fmt_hm(t24_g)}",
            "time_020mm_arc_s": t20_a,
            "time_020mm_g1_s": t20_g,
            "time_020mm_range": f"{_fmt_hm(t20_a)}~{_fmt_hm(t20_g)}",
            "purge_024mm_g": p24,
            "purge_020mm_g": p20,
            "total_024mm_g": round(w_024 + p24, 1),
            "total_020mm_g": round(w_020 + p20, 1),
            "accent": col_acc,
        })

    fig = plt.figure(figsize=(16.0, 9.4), dpi=150, facecolor=paper)
    fig.text(
        0.025,
        0.958,
        "4色フルカラー配色最適化：見えない内部軸＆色帯の調整で交換回数 58%〜99% 削減！",
        fontsize=15.0,
        fontweight="bold",
        color=ink,
    )
    fig.text(
        0.025,
        0.927,
        "出力3MF: bath_boat_pip_4color_smart.3mf & _fast.3mf  |  内部軸の赤統合と高さ帯協調により同じ4色で印刷時間・廃材を劇的短縮",
        fontsize=10.0,
        color=muted,
    )

    bed_segs = []
    for v in range(20, 161, 20):
        bed_segs.append([(20, v, 0), (160, v, 0)])
        bed_segs.append([(v, 20, 0), (v, 160, 0)])

    tboxes = [
        ([0.01, 0.49, 0.24, 0.335], f"① 従来4色 (内部軸も別色)\n交換 {sw_024[0]} / {sw_020[0]}回\n0.20mm {strategies[0]['time_020mm_range']}", strategies[0]["accent"]),
        ([0.255, 0.49, 0.24, 0.335], f"② スマート4色 (内部軸統合)\n交換 {sw_024[1]} / {sw_020[1]}回 (-{strategies[1]['swap_reduction_pct']:.0f}%)\n外観そのまま3色重複ゼロ!", strategies[1]["accent"]),
        ([0.50, 0.49, 0.24, 0.335], f"③ 超時短4色 (水車+上部協調)\n交換 {sw_024[2]} / {sw_020[2]}回 (-{strategies[2]['swap_reduction_pct']:.0f}%)\n水車・舵輪・屋根すべて別色!", strategies[2]["accent"]),
        ([0.745, 0.49, 0.24, 0.335], f"④ 完全高さ4色 (Z層切替)\n交換 {sw_024[3]} / {sw_020[3]}回のみ (-99%)\n廃材 4g・約2h40m〜", strategies[3]["accent"]),
    ]
    for i, (rect, ttl, tcol) in enumerate(tboxes):
        ax = fig.add_axes(rect, projection="3d", facecolor=paper)
        ax.computed_zorder = False
        ax.set_box_aspect([180, 180, 92])
        ax.view_init(elev=46, azim=-56)
        ax.set_xlim(15, 165)
        ax.set_ylim(25, 155)
        ax.set_zlim(0, 76)
        ax.axis("off")
        bc = Line3DCollection(bed_segs, colors="#334155", linewidths=0.45, alpha=0.65)
        bc.set_zorder(1)
        ax.add_collection3d(bc)
        mc = Line3DCollection(segs_3d[i], colors=cols_3d[i], linewidths=0.62)
        mc.set_zorder(2)
        ax.add_collection3d(mc)
        ax.set_title(ttl, fontsize=9.2, fontweight="bold", color=tcol, pad=6)

    # Bottom-left: Time comparison bars
    ax_b = fig.add_axes([0.145, 0.08, 0.345, 0.35], facecolor=card_bg)
    ax_b.spines[["top", "right"]].set_visible(False)
    ax_b.spines["left"].set_color("#475569")
    ax_b.spines["bottom"].set_color("#475569")

    y_idx = np.arange(len(strategies))
    h024 = np.array([s["time_024mm_g1_s"] / 3600.0 for s in strategies])
    h020 = np.array([s["time_020mm_g1_s"] / 3600.0 for s in strategies])
    ax_b.barh(y_idx - 0.18, h024, height=0.33, color="#2dd4bf", label="0.24mm 高速水密 (壁3周・250層)")
    ax_b.barh(y_idx + 0.18, h020, height=0.33, color="#ff7b29", label="0.20mm 水密強化 (壁3周・300層)")
    for i, s in enumerate(strategies):
        ax_b.text(h024[i] + 0.12, y_idx[i] - 0.18, s["time_024mm_range"], va="center", fontsize=7.6, color="#2dd4bf", fontweight="bold")
        ax_b.text(h020[i] + 0.12, y_idx[i] + 0.18, s["time_020mm_range"], va="center", fontsize=7.6, color="#ff7b29", fontweight="bold")

    ax_b.set_yticks(y_idx)
    ax_b.set_yticklabels([s["label"] for s in strategies], fontsize=8.3, color=ink)
    ax_b.invert_yaxis()
    ax_b.set_xlim(0, max(h020) * 1.44)
    ax_b.set_xlabel("推定印刷時間 [時間] (円弧ON基準 〜 G1分割実測)", fontsize=8.5, color=muted)
    ax_b.tick_params(colors=muted, labelsize=8.0)
    ax_b.grid(axis="x", color="#334155", ls="--", alpha=0.5)
    ax_b.set_title("4色割当アルゴリズム別 所要時間比較 (A1 mini)", fontsize=10.5, fontweight="bold", color=ink, loc="left", pad=26)
    ax_b.legend(loc="lower left", bbox_to_anchor=(0.0, 1.01), fontsize=7.5, frameon=True, facecolor=paper, edgecolor="#334155", labelcolor=ink, ncol=2)

    # Bottom-right: Summary table card
    ax_t = fig.add_axes([0.525, 0.05, 0.46, 0.40], facecolor=card_bg)
    ax_t.axis("off")
    ax_t.add_patch(FancyBboxPatch((0.0, 0.0), 1.0, 1.0, boxstyle="round,pad=0.02,rounding_size=0.03", facecolor=card_bg, edgecolor="#334155", linewidth=1.2, transform=ax_t.transAxes))
    ax_t.text(0.025, 0.90, "4色パターン最適化効果まとめ (すべて4色使用・完成船重112〜116gで浮く)", fontsize=9.2, fontweight="bold", color=ink, transform=ax_t.transAxes)

    xs_c = [0.025, 0.28, 0.42, 0.61, 0.80]
    hdrs = ["割当方式", "交換(24/20)", "0.24mm 高速", "0.20mm 水密", "総消費 0.20(廃材)"]
    for xh, ht in zip(xs_c, hdrs):
        ax_t.text(xh, 0.78, ht, fontsize=8.1, fontweight="bold", color="#38bdf8", transform=ax_t.transAxes)
    ax_t.plot([0.02, 0.98], [0.74, 0.74], color="#475569", lw=1.0, transform=ax_t.transAxes)

    ry_list = [0.61, 0.46, 0.31, 0.16]
    for s, ry in zip(strategies, ry_list):
        ax_t.text(xs_c[0], ry, s["label"], fontsize=7.9, fontweight="bold", color=s["accent"], transform=ax_t.transAxes)
        ax_t.text(xs_c[1], ry, f"{s['swaps_024mm']} / {s['swaps_020mm']}回", fontsize=7.9, color=ink, transform=ax_t.transAxes)
        ax_t.text(xs_c[2], ry, s["time_024mm_range"], fontsize=7.9, color="#2dd4bf", transform=ax_t.transAxes)
        ax_t.text(xs_c[3], ry, s["time_020mm_range"], fontsize=7.9, color="#ff7b29", transform=ax_t.transAxes)
        ax_t.text(xs_c[4], ry, f"{s['total_020mm_g']}g ({s['purge_020mm_g']}g)", fontsize=7.9, color=muted, transform=ax_t.transAxes)
        if ry > 0.20:
            ax_t.plot([0.02, 0.98], [ry - 0.06, ry - 0.06], color="#334155", lw=0.6, transform=ax_t.transAxes)

    ax_t.text(0.025, 0.03, "• ②スマート4色: Z=0〜16.5の水車軸＆Z=0〜40.4の舵輪内部軸を赤色化して交換を約58%削減。\n• ③超時短4色: 水車のみ2色残し上部を高さ協調することで4色維持のまま約3時間23分〜4時間53分を実現！", fontsize=7.5, color=muted, transform=ax_t.transAxes)

    fig.savefig(out_path, facecolor=paper)
    plt.close(fig)
    return strategies


def render_pattern4_guide(
    layers_020: list,
    layers_024: list,
    cx: float,
    cy: float,
    c2_024: dict,
    c3_020: dict,
    out_path: pathlib.Path,
) -> dict:
    """Render detailed Pattern 4 (Complete Z-height 4-color layer swap) guide & exact Bambu Studio layer numbers."""
    paper = "#181b20"
    card_bg = "#20242b"
    ink = "#f1f5f9"
    muted = "#94a3b8"

    thresholds = [29.0, 40.0, 50.5, 54.8]

    def _find_cuts(layers_list):
        out = []
        for tz in thresholds:
            for idx_l, (zv, _) in enumerate(layers_list, 1):
                if zv >= tz - 1e-6:
                    out.append({"target_z_mm": tz, "layer_num": idx_l, "actual_z_mm": round(zv, 2)})
                    break
        return out

    cuts_024 = _find_cuts(layers_024)
    cuts_020 = _find_cuts(layers_020)

    # Calculate per-slot extruded length share -> approximate grams per color spool
    def _band_grams(layers_list, total_g: float):
        slot_len = {1: 0.0, 2: 0.0, 3: 0.0, 4: 0.0}
        for zv, segs in layers_list:
            sl = classify_zband_4color_slot(0.0, 0.0, zv)
            l_sum = sum(math.hypot(x1 - x0, y1 - y0) for x0, y0, x1, y1, _ in segs)
            slot_len[sl] += l_sum
        tot_l = max(sum(slot_len.values()), 1e-9)
        return {k: round(total_g * (v / tot_l), 1) for k, v in slot_len.items()}

    grams_024 = _band_grams(layers_024, float(c2_024["filament_weight_g"]))
    grams_020 = _band_grams(layers_020, float(c3_020["filament_weight_g"]))

    # Prepare 3D segments and X-Z side-view segments
    segs_3d, cols_3d = [], []
    segs_xz, cols_xz = [], []
    for li, (zv, segs) in enumerate(layers_020):
        sl = classify_zband_4color_slot(0.0, 0.0, zv)
        col_hex = AMS_COLORS[sl]
        is_cap = (28.8 <= zv <= 29.4) or (39.6 <= zv <= 40.4) or (50.2 <= zv <= 50.8) or (zv >= 59.6)
        keep_side = (li % 2 == 0) or is_cap
        for x0, y0, x1, y1, ft in segs:
            if ft in ("Outer wall", "Bridge") or (ft == "Solid/Surface" and (is_cap or li % 3 == 0)) or (li % 5 == 0):
                segs_3d.append([(x0, y0, zv), (x1, y1, zv)])
                cols_3d.append(_shade_hex(col_hex, x0, y0, x1, y1, zv))
            if ft == "Outer wall" and keep_side:
                segs_xz.append([(x0 - cx, zv), (x1 - cx, zv)])
                cols_xz.append(col_hex)

    fig = plt.figure(figsize=(15.6, 8.6), dpi=150, facecolor=paper)
    fig.text(
        0.025,
        0.955,
        "決定版：④ 完全高さ(Z層)4色プリント レシピ＆Bambu Studio 層番号ガイド",
        fontsize=15.0,
        fontweight="bold",
        color=ink,
    )
    fig.text(
        0.025,
        0.922,
        "ファイル: bath_boat_pip_4color_zband.3mf (bath_boat_pip.3mf更新済)  |  交換わずか 4 回・廃材 ~4 g  |  0.24mm 約2h41m〜 / 0.20mm 約3h36m〜",
        fontsize=10.0,
        color="#2dd4bf",
    )

    # Left: Large 3D Isometric view
    ax3d = fig.add_axes([0.01, 0.11, 0.35, 0.77], projection="3d", facecolor=paper)
    ax3d.computed_zorder = False
    ax3d.set_box_aspect([180, 180, 95])
    ax3d.view_init(elev=44, azim=-54)
    ax3d.set_xlim(15, 165)
    ax3d.set_ylim(25, 155)
    ax3d.set_zlim(0, 76)
    ax3d.axis("off")

    bed_segs = []
    for v in range(20, 161, 20):
        bed_segs.append([(20, v, 0), (160, v, 0)])
        bed_segs.append([(v, 20, 0), (v, 160, 0)])
    bc = Line3DCollection(bed_segs, colors="#334155", linewidths=0.5, alpha=0.65)
    bc.set_zorder(1)
    ax3d.add_collection3d(bc)
    mc = Line3DCollection(segs_3d, colors=cols_3d, linewidths=0.68)
    mc.set_zorder(2)
    ax3d.add_collection3d(mc)
    ax3d.set_title("A1 mini 3D仕上がりイメージ (④ Z層4色)", fontsize=11.0, fontweight="bold", color=ink, pad=4)

    slot_handles = [
        Patch(facecolor=AMS_COLORS[1], label=f"Slot 1 赤 ({grams_020[1]}g)"),
        Patch(facecolor=AMS_COLORS[2], label=f"Slot 2 白 ({grams_020[2]}g)"),
        Patch(facecolor=AMS_COLORS[4], label=f"Slot 4 緑 ({grams_020[4]}g)"),
        Patch(facecolor=AMS_COLORS[3], label=f"Slot 3 黄 ({grams_020[3]}g)"),
    ]
    fig.legend(handles=slot_handles, loc="lower left", bbox_to_anchor=(0.025, 0.025), fontsize=8.4, frameon=True, facecolor=card_bg, edgecolor="#334155", labelcolor=ink, ncol=2)

    # Center: Side elevation X-Z toolpath with exact cut planes
    ax_xz = fig.add_axes([0.385, 0.12, 0.275, 0.74], facecolor="#1e2024")
    ax_xz.spines[["top", "right"]].set_visible(False)
    ax_xz.spines["left"].set_color("#475569")
    ax_xz.spines["bottom"].set_color("#475569")
    ax_xz.set_xlim(-86, 86)
    ax_xz.set_ylim(-2, 65)
    ax_xz.set_xlabel("船長方向 X_rel [mm] (←船尾 / 船首→)", fontsize=8.8, color=muted)
    ax_xz.set_ylabel("積層高さ Z [mm]", fontsize=8.8, color=muted)
    ax_xz.tick_params(colors=muted, labelsize=8.0)
    ax_xz.grid(color="#2d333d", lw=0.5)
    ax_xz.add_collection(LineCollection(segs_xz, colors=cols_xz, linewidths=1.1, alpha=0.9))
    ax_xz.set_title("側面ツールパス＆4箇所の色切替高さ", fontsize=10.8, fontweight="bold", color=ink, loc="left", pad=8)

    cut_labels = [
        (29.0, cuts_024[0]["layer_num"], cuts_020[0]["layer_num"], "赤 → クリーム白", -82, 0.8, "left", "#FFF5E4"),
        (40.0, cuts_024[1]["layer_num"], cuts_020[1]["layer_num"], "白 → ティール緑", -82, 0.8, "left", "#2EC4B6"),
        (50.5, cuts_024[2]["layer_num"], cuts_020[2]["layer_num"], "緑 → 赤ネック", -82, 0.8, "left", "#FF5A36"),
        (54.8, cuts_024[3]["layer_num"], cuts_020[3]["layer_num"], "赤 → 黄クラウン", 2, 0.8, "left", "#FFD13B"),
    ]
    for tz, l24, l20, desc, x_txt, y_off, ha_align, col_t in cut_labels:
        ax_xz.axhline(tz, color="#e2e8f0", ls="--", lw=1.0, alpha=0.85)
        ax_xz.text(
            x_txt,
            tz + y_off,
            f"Z={tz:.1f}mm ({desc})\n[0.24:#{l24} / 0.20:#{l20}]",
            fontsize=7.6,
            color=col_t,
            fontweight="bold",
            ha=ha_align,
            va="bottom",
            bbox=dict(facecolor="#181b20", edgecolor="#334155", alpha=0.92, pad=1.8),
        )

    # Right: Bambu Studio setup recipe card
    ax_r = fig.add_axes([0.68, 0.06, 0.30, 0.82], facecolor=card_bg)
    ax_r.axis("off")
    ax_r.add_patch(FancyBboxPatch((0.0, 0.0), 1.0, 1.0, boxstyle="round,pad=0.02,rounding_size=0.03", facecolor=card_bg, edgecolor="#334155", linewidth=1.2, transform=ax_r.transAxes))

    ax_r.text(0.05, 0.94, "Bambu Studio 設定チェックリスト", fontsize=10.8, fontweight="bold", color="#2dd4bf", transform=ax_r.transAxes)
    setup_txt = (
        "1. ファイル: bath_boat_pip_4color_zband.3mf を開く\n"
        "   ※「複数パーツの1オブジェクトとして読込」→【はい】\n"
        "2. プリンタ: Bambu Lab A1 mini (0.4 mm ノズル)\n"
        "3. 基本推奨設定 (水密＆浮力確保):\n"
        "   • 壁ループ (Wall loops): 3 周\n"
        "   • インフィル: 15%〜20% (Gyroid推奨 / 中実不可)\n"
        "   • サポート (Support): OFF (サポートなし)"
    )
    ax_r.text(0.05, 0.72, setup_txt, fontsize=8.0, color=ink, linespacing=1.42, transform=ax_r.transAxes)
    ax_r.plot([0.04, 0.96], [0.69, 0.69], color="#475569", lw=1.0, transform=ax_r.transAxes)

    ax_r.text(0.05, 0.64, "スライス右スライダー 色変更の層番号", fontsize=9.8, fontweight="bold", color="#38bdf8", transform=ax_r.transAxes)
    cols_r = [0.05, 0.25, 0.44, 0.64, 0.84]
    hdr_r = ["高さ範囲", "0.24mm層", "0.20mm層", "色(Slot)", "使用量"]
    for xr, hr in zip(cols_r, hdr_r):
        ax_r.text(xr, 0.58, hr, fontsize=7.8, fontweight="bold", color=muted, transform=ax_r.transAxes)
    ax_r.plot([0.04, 0.96], [0.555, 0.555], color="#334155", lw=0.8, transform=ax_r.transAxes)

    rows_r = [
        ("0.0 ~ 29.0", "1 ~ " + str(cuts_024[0]["layer_num"] - 1), "1 ~ " + str(cuts_020[0]["layer_num"] - 1), "S1 赤 (船体)", f"{grams_020[1]}g", AMS_COLORS[1]),
        ("29.0 ~ 40.0", f"{cuts_024[0]['layer_num']} ~ {cuts_024[1]['layer_num']-1}", f"{cuts_020[0]['layer_num']} ~ {cuts_020[1]['layer_num']-1}", "S2 白 (屋根)", f"{grams_020[2]}g", AMS_COLORS[2]),
        ("40.0 ~ 50.5", f"{cuts_024[1]['layer_num']} ~ {cuts_024[2]['layer_num']-1}", f"{cuts_020[1]['layer_num']} ~ {cuts_020[2]['layer_num']-1}", "S4 緑 (舵輪)", f"{grams_020[4]}g", AMS_COLORS[4]),
        ("50.5 ~ 54.8", f"{cuts_024[2]['layer_num']} ~ {cuts_024[3]['layer_num']-1}", f"{cuts_020[2]['layer_num']} ~ {cuts_020[3]['layer_num']-1}", "S1 赤 (首)", "(S1計)", AMS_COLORS[1]),
        ("54.8 ~ 60.0", f"{cuts_024[3]['layer_num']} ~ 250", f"{cuts_020[3]['layer_num']} ~ 300", "S3 黄 (煙突)", f"{grams_020[3]}g", AMS_COLORS[3]),
    ]
    ry = 0.495
    for zrng, r24, r20, sname, gtxt, ccol in rows_r:
        ax_r.text(cols_r[0], ry, zrng, fontsize=7.8, color=ink, transform=ax_r.transAxes)
        ax_r.text(cols_r[1], ry, r24, fontsize=7.8, color="#2dd4bf", transform=ax_r.transAxes)
        ax_r.text(cols_r[2], ry, r20, fontsize=7.8, color="#ff7b29", transform=ax_r.transAxes)
        ax_r.text(cols_r[3], ry, sname, fontsize=7.8, fontweight="bold", color=ccol, transform=ax_r.transAxes)
        ax_r.text(cols_r[4], ry, gtxt, fontsize=7.8, color=muted, transform=ax_r.transAxes)
        ry -= 0.068

    ax_r.plot([0.04, 0.96], [0.18, 0.18], color="#475569", lw=1.0, transform=ax_r.transAxes)
    foot_txt = (
        "所要時間＆完成スペック (A1 mini 実測基準):\n"
        "• 0.24mm 高速水密 (250層): 約 2時間41分〜2時間46分 (116.3 g)\n"
        "• 0.20mm 水密強化 (300層): 約 3時間36分〜4時間02分 (120.1 g)\n"
        "• 完成船重: 112.3〜116.1 g (喫水 ~11mm・浸水限界181gに対し余裕)"
    )
    ax_r.text(0.05, 0.035, foot_txt, fontsize=7.8, color="#cbd5e1", linespacing=1.42, transform=ax_r.transAxes)

    fig.savefig(out_path, facecolor=paper)
    plt.close(fig)
    return {
        "cuts_024mm": cuts_024,
        "cuts_020mm": cuts_020,
        "grams_per_slot_024mm": grams_024,
        "grams_per_slot_020mm": grams_020,
        "purge_waste_g": 4.0,
        "time_024mm_range": "2h41m~2h46m",
        "time_020mm_range": "3h36m~4h02m",
    }


def main():
    import sys

    setup_font()
    SLICER_DIR.mkdir(parents=True, exist_ok=True)
    master_3mf = CAD_OUT / "bath_boat_pip_4color_smart.3mf"
    src_in = master_3mf if master_3mf.exists() else THREEMF_PATH
    grouped = wrap_3mf_as_single_assembly(src_in)
    print(f"[3MF] wrapped as single assembly object: {grouped} (from {src_in.name})")

    for mode in ("1color", "2color", "3color"):
        export_color_variant_3mf(src_in, CAD_OUT / f"bath_boat_pip_{mode}.3mf", mode)
    c_smart = export_optimized_4color_3mf(src_in, CAD_OUT / "bath_boat_pip_4color_smart.3mf", "smart")
    c_fast = export_optimized_4color_3mf(src_in, CAD_OUT / "bath_boat_pip_4color_fast.3mf", "fast")
    c_zband = export_optimized_4color_3mf(src_in, CAD_OUT / "bath_boat_pip_4color_zband.3mf", "zband")
    shutil.copy2(CAD_OUT / "bath_boat_pip_4color_zband.3mf", THREEMF_PATH)
    print(f"[3MF] exported zband={c_zband} (copied bath_boat_pip_4color_zband.3mf -> bath_boat_pip.3mf)")

    sum_path = SLICER_DIR / "slicer_summary.json"
    if "--plot-only" in sys.argv and sum_path.exists():
        summary = json.loads(sum_path.read_text(encoding="utf-8"))["cases"]
        c1, c2, c3 = summary
    else:
        c1 = slice_case("std_020", "0.20mm Standard @BBL A1M", {})
        c2 = slice_case("draft_024_3w", "0.24mm Draft @BBL A1M", {"wall_loops": "3", "sparse_infill_density": "15%"})
        c3 = slice_case("watertight_020_3w", "0.20mm Standard @BBL A1M", {"wall_loops": "3", "sparse_infill_density": "20%", "sparse_infill_pattern": "gyroid"})
        summary = [c1, c2, c3]

    layers_024, _, _ = parse_gcode_layers(pathlib.Path(c2["gcode_path"]))
    layers_020, cx, cy = parse_gcode_layers(pathlib.Path(c3["gcode_path"]))
    print(f"[GCode] parsed 0.24mm={len(layers_024)} layers, 0.20mm={len(layers_020)} layers, boat center=({cx:.2f}, {cy:.2f})")

    render_overview(summary, layers_020, cx, cy, SLICER_DIR / "slicer_a1m_overview.png")
    render_layers(layers_020, cx, cy, SLICER_DIR / "slicer_a1m_layers.png")
    ams_info = render_colors(layers_020, cx, cy, c3["total_time_s"], c3["filament_weight_g"], SLICER_DIR / "slicer_a1m_colors.png")
    patterns_123 = render_123colors(layers_020, layers_024, cx, cy, c2, c3, SLICER_DIR / "slicer_a1m_123colors.png")
    opt_4c = render_4color_opt(layers_020, layers_024, cx, cy, c2, c3, SLICER_DIR / "slicer_a1m_4color_opt.png")
    p4_guide = render_pattern4_guide(layers_020, layers_024, cx, cy, c2, c3, SLICER_DIR / "slicer_a1m_pattern4_guide.png")

    out_json = {"cases": summary, "ams_4color_estimate": ams_info}
    (SLICER_DIR / "slicer_summary.json").write_text(json.dumps(out_json, indent=2, ensure_ascii=False), encoding="utf-8")
    (SLICER_DIR / "slicer_123color_summary.json").write_text(json.dumps(patterns_123, indent=2, ensure_ascii=False), encoding="utf-8")
    (SLICER_DIR / "slicer_4color_opt_summary.json").write_text(json.dumps(opt_4c, indent=2, ensure_ascii=False), encoding="utf-8")
    (SLICER_DIR / "slicer_pattern4_recipe.json").write_text(json.dumps(p4_guide, indent=2, ensure_ascii=False), encoding="utf-8")
    shutil.copy2(SLICER_DIR / "watertight_020_3w" / "plate_1.gcode", SLICER_DIR / "plate_1.gcode")
    shutil.copy2(SLICER_DIR / "watertight_020_3w" / "result.json", SLICER_DIR / "result.json")
    print(json.dumps({"pattern4_recipe": p4_guide}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
