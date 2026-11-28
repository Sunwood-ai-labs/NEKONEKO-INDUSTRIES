"""FieldCraft 0.8.1 LBM CFD analysis for the Bath Toy Boat (Hull, tagged 3MF).

Runs two laminar/HRR water-flow cases around the hull:
  - Case u15: U = 1.5 mm/s (tau ~ 0.550, end_time = 24.0 s, 8 frames)
  - Case u30: U = 3.0 mm/s (tau ~ 0.525, end_time = 12.0 s, 8 frames)
Decodes the saved MCRSLT05 native results.bin from each .fieldcraft container,
extracts forces/velocities/pressures, renders FieldCraft 3D snapshots, and plots
scientific cross-section & drag-history figures.
"""
import json
import struct
import subprocess
import zipfile
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib import font_manager

FIELDCRAFT_CLI = Path(r"D:\Prj\mini4wd-cad-lab\runtime\fieldcraft-0.8.1\fieldcraft-0.8.1-windows-x64\fieldcraft-cli.exe")
ROOT = Path(__file__).resolve().parents[2]
MESH_3MF = ROOT / "cad" / "handoff" / "hull.3mf"
OUT_DIR = Path(__file__).resolve().parent


class BinReader:
    def __init__(self, b: bytes):
        self.b = memoryview(b)
        self.p = 0

    def raw(self, n: int):
        assert 0 <= n <= len(self.b) - self.p, (self.p, n, len(self.b))
        out = self.b[self.p:self.p + n]
        self.p += n
        return out

    def num(self, t: str):
        return struct.unpack("<" + t, self.raw(struct.calcsize("<" + t)))[0]

    def text(self) -> str:
        return self.raw(self.num("Q")).tobytes().decode("utf-8")

    def field(self, fn, default=None):
        present = self.num("B")
        assert present in (0, 1)
        return fn() if present else default

    def option(self, fn):
        present = self.num("B")
        assert present in (0, 1)
        return fn() if present else None

    def arr(self, dtype, cols: int = 1):
        n = self.num("Q")
        assert n <= 100_000_000
        a = np.frombuffer(self.raw(n * np.dtype(dtype).itemsize * cols), dtype=dtype)
        return a.reshape(n, cols) if cols > 1 else a


def decode_mcrslt05(fc_path: Path):
    with zipfile.ZipFile(fc_path) as z:
        b = z.read("results.bin")
        model = json.loads(z.read("model.json"))
    r = BinReader(b)
    assert r.raw(8) == b"MCRSLT05"
    count = r.num("I")
    assert count == 1
    name = r.text()
    definition = r.raw(32).tobytes().hex()
    assert r.num("B") == 4
    payload = r.raw(r.num("Q"))
    assert r.p == len(b)

    r = BinReader(payload)

    def props():
        density = r.field(lambda: r.num("d"))
        heat = r.field(lambda: r.option(lambda: r.num("d")))
        return dict(density=density, specific_heat=heat)

    port = r.field(lambda: r.option(props))
    step = r.field(r.text)
    assert name == step

    def grid():
        return dict(
            origin=r.field(lambda: [r.num("d") for _ in range(3)]),
            spacing=r.field(lambda: r.num("d")),
            cells=r.field(lambda: [r.num("Q") for _ in range(3)]),
        )

    g = r.field(grid)
    n = int(np.prod(g["cells"]))
    solid = r.field(lambda: r.arr("u1"))
    assert len(solid) == n
    open_faces = r.field(lambda: [r.num("B") for _ in range(6)])

    def frame():
        t = r.field(lambda: r.num("d"))
        s = r.field(lambda: r.num("Q"))
        vel = r.field(lambda: r.arr("<f4", 3))
        pres = r.field(lambda: r.arr("<f4"))
        temp = r.field(lambda: r.arr("<f4"))
        fill = r.field(lambda: r.arr("<f4"))
        mass = r.field(lambda: r.num("d"))
        assert len(vel) == len(pres) == n
        assert np.isfinite(vel).all() and np.isfinite(pres).all()
        return dict(time=float(t), step=int(s), velocity=vel, pressure=pres, mass=float(mass))

    frames = r.field(lambda: [frame() for _ in range(r.num("Q"))])
    times = r.field(lambda: r.arr("<f8"))

    def force():
        fname = r.field(r.text)
        body = r.field(lambda: r.option(r.text))
        vals = r.field(lambda: r.arr("<f8", 3))
        assert len(vals) == len(times)
        return dict(name=fname, body=body, values=vals)

    forces = r.field(lambda: [force() for _ in range(r.num("Q"))])
    return dict(grid=g, solid=solid, open_faces=open_faces, frames=frames, times=times, forces=forces, model=model)


def run_cfd_case(tag: str, speed_mm_s: float, end_time_s: float):
    fc_path = OUT_DIR / f"boat_flow_{tag}.fieldcraft"
    script = [
        {"command": "model.units", "params": {"system": "mm-t-s-N-MPa"}},
        {"command": "geometry.import.mesh", "params": {"path": MESH_3MF.as_posix()}},
        {
            "command": "model.material.create",
            "params": {
                "name": "BathWater",
                "density": 1.0e-9,
                "fluid": {"type": "newtonian", "viscosity": 1.0e-9},
            },
        },
        {
            "command": "model.fluid_domain.create",
            "params": {
                "name": "BathTank",
                "material": "BathWater",
                "min": [-150, -80, 0],
                "max": [130, 80, 48],
                "spacing": 2.0,
                "obstacles": ["Hull"],
                "initial_velocity": [-speed_mm_s, 0, 0],
                "faces": {
                    "x_max": {"type": "velocity", "velocity": [-speed_mm_s, 0, 0], "profile": "uniform"},
                    "x_min": {"type": "pressure", "pressure": 0, "outflow": "convective"},
                    "z_min": {"type": "slip"},
                    "z_max": {"type": "slip"},
                    "y_min": {"type": "slip"},
                    "y_max": {"type": "slip"},
                },
            },
        },
        {
            "command": "model.step.create",
            "params": {
                "name": "Flow",
                "procedure": {
                    "type": "fluid",
                    "domain": "BathTank",
                    "collision": "hrr",
                    "end_time": end_time_s,
                    "frames": 8,
                },
            },
        },
        {
            "command": "solve.fluid",
            "params": {
                "step": "Flow",
                "backend": "cpu",
                "threads": 4,
                "max_cells": 500000,
                "max_steps": 5000,
                "max_cell_updates": 300000000.0,
            },
        },
        {"command": "file.save_as", "params": {"path": fc_path.as_posix(), "results": True}},
    ]
    spath = OUT_DIR / f"script_{tag}.json"
    spath.write_text(json.dumps(script, indent=1), encoding="utf-8")
    r = subprocess.run([str(FIELDCRAFT_CLI), "run", str(spath)], capture_output=True, text=True, timeout=300)
    (OUT_DIR / f"stdout_{tag}.txt").write_text(r.stdout, encoding="utf-8")
    (OUT_DIR / f"stderr_{tag}.txt").write_text(r.stderr, encoding="utf-8")
    print(f"[CFD {tag}] exit={r.returncode} stderr={r.stderr.strip()[:250]}")
    if r.returncode != 0:
        raise RuntimeError(f"CFD {tag} failed: {r.stderr}")
    return fc_path


def render_fc_snapshots(fc_path: Path):
    # Horizontal Z=10 slice
    s_slice = [
        {"command": "file.open", "params": {"path": fc_path.as_posix()}},
        {"command": "results.slice", "params": {"step": "Flow", "field": "velocity", "axis": "z", "position": 10.0, "frame": 8}},
        {"command": "results.surface", "params": {"step": "Flow", "show": True, "field": "pressure", "frame": 8}},
    ]
    p1 = OUT_DIR / "snap_slice.json"
    p1.write_text(json.dumps(s_slice, indent=1), encoding="utf-8")
    r1 = subprocess.run(
        [str(FIELDCRAFT_CLI), "snapshot", str(p1), "--out", (OUT_DIR / "cfd_flow_slice.png").as_posix(), "--view", "top", "--size", "1280x900"],
        capture_output=True, text=True, timeout=180,
    )
    print(f"[snapshot slice] exit={r1.returncode} {r1.stderr.strip()[:200]}")

    # 3D streamlines iso
    s_stream = [
        {"command": "file.open", "params": {"path": fc_path.as_posix()}},
        {"command": "results.slice", "params": {"step": "Flow", "field": "velocity", "axis": "z", "position": 10.0, "frame": 8}},
        {"command": "results.streamlines", "params": {"step": "Flow", "show": True, "field": "velocity", "count": 48, "frame": 8}},
    ]
    p2 = OUT_DIR / "snap_streamlines.json"
    p2.write_text(json.dumps(s_stream, indent=1), encoding="utf-8")
    r2 = subprocess.run(
        [str(FIELDCRAFT_CLI), "snapshot", str(p2), "--out", (OUT_DIR / "cfd_3d_streamlines.png").as_posix(), "--view", "iso", "--size", "1280x900"],
        capture_output=True, text=True, timeout=180,
    )
    print(f"[snapshot streamlines] exit={r2.returncode} {r2.stderr.strip()[:200]}")


def main(plot_only: bool = False):
    cases_cfg = [
        ("u15", 1.5, 24.0),
        ("u30", 3.0, 12.0),
    ]
    decoded = {}
    summary_cases = []
    for tag, U, t_end in cases_cfg:
        fc_path = OUT_DIR / f"boat_flow_{tag}.fieldcraft"
        if not plot_only:
            fc_path = run_cfd_case(tag, U, t_end)
        d = decode_mcrslt05(fc_path)
        decoded[tag] = (U, d)
        g = d["grid"]
        nx, ny, nz = g["cells"]
        last = d["frames"][-1]
        vel_mag = np.linalg.norm(last["velocity"], axis=1)
        fluid_mask = d["solid"] == 0
        hull_forces = [f["values"] for f in d["forces"] if f["body"] == "Hull"]
        total_f = sum(hull_forces, np.zeros((len(d["times"]), 3)))
        # Drag = -Fx (since inflow is in -X direction); Lift = +Fz
        drag_N = -total_f[:, 0]
        lift_N = total_f[:, 2]
        side_N = total_f[:, 1]
        summary_cases.append({
            "case": tag,
            "U_mm_s": U,
            "end_time_s": t_end,
            "grid_cells": [int(nx), int(ny), int(nz)],
            "total_cells": int(nx * ny * nz),
            "solid_cells": int(np.sum(d["solid"] > 0)),
            "spacing_mm": round(g["spacing"] * 1000.0, 3),
            "saved_frames": len(d["frames"]),
            "final_time_s": round(last["time"], 4),
            "final_step": last["step"],
            "max_fluid_speed_mm_s": round(float(vel_mag[fluid_mask].max()) * 1000.0, 4),
            "pressure_min_Pa": round(float(last["pressure"][fluid_mask].min()), 6),
            "pressure_max_Pa": round(float(last["pressure"][fluid_mask].max()), 6),
            "final_drag_uN": round(float(drag_N[-1]) * 1e6, 4),
            "mean_last25pct_drag_uN": round(float(np.mean(drag_N[d["times"] >= d["times"][-1] * 0.75])) * 1e6, 4),
            "final_lift_uN": round(float(lift_N[-1]) * 1e6, 4),
            "final_side_force_uN": round(float(side_N[-1]) * 1e6, 4),
            "_times": d["times"],
            "_drag_uN": drag_N * 1e6,
        })

    # Render native FieldCraft snapshots for the faster case u30
    if not plot_only:
        render_fc_snapshots(OUT_DIR / "boat_flow_u30.fieldcraft")

    # Plot scientific comparison summary
    font_path = Path("C:/Windows/Fonts/YuGothM.ttc")
    if font_path.exists():
        font_manager.fontManager.addfont(str(font_path))
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=str(font_path)).get_name()
    plt.rcParams["axes.unicode_minus"] = False

    paper = "#f7f5ef"
    ink = "#1d2d35"
    muted = "#5e6e75"
    cmap_v = LinearSegmentedColormap.from_list("flow", ["#16324f", "#1d7898", "#3ac6b0", "#e9e384", "#ee843c", "#aa342c"])
    cmap_v.set_bad("#1b2a32")

    fig = plt.figure(figsize=(15.5, 8.8), dpi=135, facecolor=paper)
    fig.text(0.04, 0.945, "FIELDCRAFT 0.8.1 LBM CFD  |  おふろタグボート 水流シミュレーション（実計算結果）", fontsize=15, fontweight="bold", color=ink)
    fig.text(0.04, 0.91, "格子間隔 2.0 mm (268,800 cells, HRR衝突モデル, 水 ρ=1000 kg/m3, ν=1.0 mm2/s) — 2流速比較 (1.5 mm/s vs 3.0 mm/s)", fontsize=10.5, color=muted)

    # Top row: Z=10mm horizontal velocity slice for u15 and u30
    # Bottom left/mid: Y=0mm vertical center-plane velocity slice for u30, and Z=10mm gauge pressure for u30
    # Bottom right: Drag force time history
    for idx_c, (tag, label) in enumerate([("u15", "流速 1.5 mm/s (t = 24.0 s)"), ("u30", "流速 3.0 mm/s (t = 12.0 s)")]):
        U, d = decoded[tag]
        g = d["grid"]
        nx, ny, nz = g["cells"]
        dx_mm = g["spacing"] * 1000.0
        o_mm = np.array(g["origin"]) * 1000.0
        shape = (nz, ny, nx)
        solid3 = d["solid"].reshape(shape) > 0
        last = d["frames"][-1]
        vel3 = last["velocity"].reshape(*shape, 3) * 1000.0  # mm/s
        pres3 = last["pressure"].reshape(shape)  # Pa

        k_z = int(np.clip(round((10.0 - o_mm[2]) / dx_mm - 0.5), 0, nz - 1))
        ax = fig.add_axes([0.05 + idx_c * 0.34, 0.50, 0.29, 0.34])
        vmag = np.linalg.norm(vel3[k_z], axis=2)
        m = solid3[k_z]
        ext = [o_mm[0], o_mm[0] + nx * dx_mm, o_mm[1], o_mm[1] + ny * dx_mm]
        im = ax.imshow(np.ma.array(vmag, mask=m), origin="lower", extent=ext, cmap=cmap_v, norm=Normalize(0, max(U * 1.4, 4.2)), aspect="equal")
        J, I = np.mgrid[2:ny - 2:6, 3:nx - 3:8]
        xs = np.linspace(ext[0] + dx_mm * 0.5, ext[1] - dx_mm * 0.5, nx)
        ys = np.linspace(ext[2] + dx_mm * 0.5, ext[3] - dx_mm * 0.5, ny)
        u2, v2 = vel3[k_z, J, I, 0], vel3[k_z, J, I, 1]
        s2 = np.hypot(u2, v2)
        bad = m[J, I] | (s2 < 1e-9)
        ax.quiver(xs[I], ys[J], np.ma.array(u2 / np.maximum(s2, 1e-12), mask=bad), np.ma.array(v2 / np.maximum(s2, 1e-12), mask=bad), color="#fff8e0", alpha=0.55, scale=28, width=0.0028)
        ax.set_title(f"{label}  |  水平断面 Z=10 mm (速度)", fontsize=10.5, color=ink, loc="left")
        ax.set_xlabel("X [mm]", fontsize=9, color=muted)
        ax.set_ylabel("Y [mm]", fontsize=9, color=muted)
        ax.tick_params(labelsize=8, colors=muted)
        ax.spines[["top", "right"]].set_visible(False)

    cb1 = fig.colorbar(im, cax=fig.add_axes([0.05, 0.445, 0.63, 0.015]), orientation="horizontal")
    cb1.set_label("流速 |V| [mm/s]", fontsize=9, color=muted)
    cb1.ax.tick_params(labelsize=8, colors=muted)

    # Bottom left: Y=0 vertical center slice (u30) showing flow around twin-keel / bow / stern
    U30, d30 = decoded["u30"]
    g = d30["grid"]
    nx, ny, nz = g["cells"]
    dx_mm = g["spacing"] * 1000.0
    o_mm = np.array(g["origin"]) * 1000.0
    shape = (nz, ny, nx)
    solid3 = d30["solid"].reshape(shape) > 0
    last30 = d30["frames"][-1]
    vel3 = last30["velocity"].reshape(*shape, 3) * 1000.0
    pres3 = last30["pressure"].reshape(shape)

    k_y = int(np.clip(round((0.0 - o_mm[1]) / dx_mm - 0.5), 0, ny - 1))
    ax_v = fig.add_axes([0.05, 0.135, 0.29, 0.235])
    vmag_y = np.linalg.norm(vel3[:, k_y, :, :], axis=2)
    ext_xz = [o_mm[0], o_mm[0] + nx * dx_mm, o_mm[2], o_mm[2] + nz * dx_mm]
    ax_v.imshow(np.ma.array(vmag_y, mask=solid3[:, k_y, :]), origin="lower", extent=ext_xz, cmap=cmap_v, norm=Normalize(0, 4.2), aspect="auto")
    ax_v.set_title("流速 3.0 mm/s  |  縦断面 Y=0 mm (速度)", fontsize=10.5, color=ink, loc="left")
    ax_v.set_xlabel("X [mm]", fontsize=9, color=muted)
    ax_v.set_ylabel("Z [mm]", fontsize=9, color=muted)
    ax_v.tick_params(labelsize=8, colors=muted)
    ax_v.spines[["top", "right"]].set_visible(False)

    # Bottom mid: Z=10mm gauge pressure (u30)
    ax_p = fig.add_axes([0.39, 0.135, 0.29, 0.235])
    k_z = int(np.clip(round((10.0 - o_mm[2]) / dx_mm - 0.5), 0, nz - 1))
    p_slice = pres3[k_z] * 1e3  # mPa
    pmax = max(abs(float(p_slice[~solid3[k_z]].min())), abs(float(p_slice[~solid3[k_z]].max())), 1e-6)
    im_p = ax_p.imshow(np.ma.array(p_slice, mask=solid3[k_z]), origin="lower", extent=[o_mm[0], o_mm[0] + nx * dx_mm, o_mm[1], o_mm[1] + ny * dx_mm], cmap="coolwarm", norm=Normalize(-pmax, pmax), aspect="equal")
    ax_p.set_title("流速 3.0 mm/s  |  水平断面 Z=10 mm (ゲージ圧 [mPa])", fontsize=10.5, color=ink, loc="left")
    ax_p.set_xlabel("X [mm]", fontsize=9, color=muted)
    ax_p.set_ylabel("Y [mm]", fontsize=9, color=muted)
    ax_p.tick_params(labelsize=8, colors=muted)
    ax_p.spines[["top", "right"]].set_visible(False)
    cb_p = fig.colorbar(im_p, cax=fig.add_axes([0.39, 0.065, 0.29, 0.014]), orientation="horizontal")
    cb_p.set_label("ゲージ圧力 [mPa]", fontsize=9, color=muted)
    cb_p.ax.tick_params(labelsize=8, colors=muted)

    # Right column: Force history and metrics card
    ax_f = fig.add_axes([0.74, 0.135, 0.22, 0.34])
    ax_f.set_facecolor(paper)
    ax_f.spines[["top", "right"]].set_visible(False)
    cols_c = {"u15": "#087f87", "u30": "#d2582d"}
    for sc in summary_cases:
        ax_f.plot(sc["_times"], sc["_drag_uN"], lw=1.8, color=cols_c[sc["case"]], label=f"U={sc['U_mm_s']:.1f} mm/s")
    ax_f.set_ylim(-50, 260)
    ax_f.set_title("船体抗力 Fx の時刻歴（準定常域拡大）", fontsize=10.5, fontweight="bold", color=ink, loc="left")
    ax_f.set_xlabel("時刻 t [s]", fontsize=9, color=muted)
    ax_f.set_ylabel("抗力 [uN]", fontsize=9, color=muted)
    ax_f.tick_params(labelsize=8, colors=muted)
    ax_f.grid(alpha=0.2, ls="--")
    ax_f.legend(fontsize=8.5, frameon=False, loc="upper right")
    ax_f.text(0.02, 0.92, "※ t≈0 の初期数値スパイク除く", transform=ax_f.transAxes, fontsize=7.5, color=muted)

    fig.text(0.74, 0.80, "最終保存フレームの流体力 (Hull)", fontsize=12, fontweight="bold", color=ink)
    for i, sc in enumerate(summary_cases):
        y = 0.72 - i * 0.13
        fig.text(0.74, y, f"Case {sc['case']}  (U = {sc['U_mm_s']:.1f} mm/s, t = {sc['final_time_s']:.1f} s)", fontsize=10, color=cols_c[sc["case"]], fontweight="bold")
        fig.text(0.74, y - 0.045, f"抗力: {sc['final_drag_uN']:.2f} uN   |   揚力: {sc['final_lift_uN']:.2f} uN", fontsize=11.5, color=ink)
        fig.text(0.74, y - 0.08, f"最大流速: {sc['max_fluid_speed_mm_s']:.2f} mm/s  /  ステップ: {sc['final_step']}", fontsize=9, color=muted)

    fig.savefig(OUT_DIR / "cfd_summary_plot.png", facecolor=paper)
    plt.close(fig)

    clean_summary = [{k: v for k, v in sc.items() if not k.startswith("_")} for sc in summary_cases]
    (OUT_DIR / "cfd_summary.json").write_text(json.dumps(clean_summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(clean_summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    import sys
    main(plot_only=("--plot-only" in sys.argv))
