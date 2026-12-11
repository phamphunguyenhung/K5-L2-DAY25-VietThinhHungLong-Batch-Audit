# @status: ACTIVE_SSOT
# @ttl: permanent
# @owner: agent
# @created: 2026-12-11
# @expires: never
"""Render lightweight BEV + Side-View LiDAR thumbnails for unreviewed rows in ket-qua/qc.csv.

Local-only tool: reads ket-qua/qc.csv, ket-qua/lo{4,6}_fixed.json (or data/<lot>/prelabel.json),
and data/<lot>/lidar/<frame>.bin. Writes PNGs to local/qc_thumbs/<lot>_<frame>_<box_id>.png.
Never modifies ket-qua/qc.csv or data/.
"""

import csv
import json
import math
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from batch_checks import LotContext  # noqa: E402


def is_done(row):
    return bool(row["reviewer"] and (row["code"] == "OK" or (row["code"] and row["level"])))


def load_lot_boxes(lot):
    fixed_path = ROOT / "ket-qua" / f"{lot}_fixed.json"
    src_path = fixed_path if fixed_path.is_file() else (ROOT / "data" / lot / "prelabel.json")
    doc = json.loads(src_path.read_text(encoding="utf-8"))
    boxes = []
    by_key = {}
    for frame, items in sorted(doc["frames"].items()):
        for n, raw in enumerate(items, 1):
            box = {
                "lot": lot,
                "frame": frame,
                "box_id": f"p{n}",
                "label": raw["label"],
                "x": float(raw["x"]),
                "y": float(raw["y"]),
                "z": float(raw["z"]),
                "l": float(raw["length"]),
                "w": float(raw["width"]),
                "h": float(raw["height"]),
                "yaw": float(raw["yaw"]) % math.tau,
            }
            boxes.append(box)
            by_key[(frame, box["box_id"])] = box
    return boxes, by_key


def world_to_local(pts_xy, box):
    dx = pts_xy[:, 0] - box["x"]
    dy = pts_xy[:, 1] - box["y"]
    c, s = math.cos(box["yaw"]), math.sin(box["yaw"])
    u = c * dx + s * dy
    v = -s * dx + c * dy
    return u, v


def box_corners_world(box):
    hl, hw = box["l"] / 2.0, box["w"] / 2.0
    local = np.array([[hl, hw], [hl, -hw], [-hl, -hw], [-hl, hw]])
    c, s = math.cos(box["yaw"]), math.sin(box["yaw"])
    rot = np.array([[c, -s], [s, c]])
    return local @ rot.T + np.array([box["x"], box["y"]])


def render_thumbnail(box, ctx, out_path):
    pts = ctx.points(box["frame"])
    u, v = world_to_local(pts[:, :2], box)
    z = pts[:, 2]

    hl, hw, hh = box["l"] / 2.0, box["w"] / 2.0, box["h"] / 2.0
    half = max(hl + 3.0, hw + 3.0, 4.5)

    ground_z = ctx.ground_z(box)
    z_floor = (ground_z + 0.15) if ground_z is not None else (box["z"] - hh + 0.10)

    win_mask = (np.abs(u) <= half) & (np.abs(v) <= half)
    in_mask = (np.abs(u) <= hl) & (np.abs(v) <= hw) & (np.abs(z - box["z"]) <= hh)
    n_in = int(np.count_nonzero(in_mask))

    ag_out_mask = win_mask & (~in_mask) & (z >= z_floor)
    gnd_mask = win_mask & (~in_mask) & (z < z_floor)

    fig, (ax_bev, ax_side) = plt.subplots(
        1, 2, figsize=(7.2, 3.0), dpi=110, facecolor="#ffffff"
    )
    for ax in (ax_bev, ax_side):
        ax.set_facecolor("#f8fafc")
        ax.grid(True, linestyle=":", linewidth=0.6, color="#cbd5e1", alpha=0.8)
        ax.tick_params(labelsize=7, colors="#475569")

    # ---- Left: BEV (u, v) ----
    if np.any(gnd_mask):
        ax_bev.scatter(u[gnd_mask], v[gnd_mask], s=4, c="#cbd5e1", alpha=0.65, linewidths=0, zorder=1)
    if np.any(ag_out_mask):
        ax_bev.scatter(u[ag_out_mask], v[ag_out_mask], s=8, c="#ea580c", alpha=0.75, linewidths=0, zorder=3)
    if np.any(in_mask):
        ax_bev.scatter(u[in_mask], v[in_mask], s=11, c="#16a34a", alpha=0.92, linewidths=0, zorder=4)

    # Neighbor boxes projected into target box's local (u, v)
    for nb in ctx.by_frame.get(box["frame"], ()):
        if nb is box:
            continue
        if math.hypot(nb["x"] - box["x"], nb["y"] - box["y"]) > half * 1.8:
            continue
        cw = box_corners_world(nb)
        nu, nv = world_to_local(cw, box)
        poly = Polygon(np.column_stack([nu, nv]), closed=True, fill=False,
                       edgecolor="#64748b", linestyle="--", linewidth=1.0, zorder=2)
        ax_bev.add_patch(poly)

    # Target box + heading arrow (+u)
    rect_bev = Rectangle((-hl, -hw), box["l"], box["w"], fill=False,
                         edgecolor="#1d4ed8", linewidth=1.8, zorder=5)
    ax_bev.add_patch(rect_bev)
    ax_bev.annotate(
        "", xy=(hl + 0.7, 0.0), xytext=(0.0, 0.0),
        arrowprops=dict(arrowstyle="->", color="#1d4ed8", lw=1.6), zorder=6
    )
    ax_bev.set_xlim(-half, half)
    ax_bev.set_ylim(-half, half)
    ax_bev.set_aspect("equal", adjustable="box")
    ax_bev.set_xlabel("u (dọc, m)", fontsize=7.5, color="#334155")
    ax_bev.set_ylabel("v (ngang, m)", fontsize=7.5, color="#334155")
    ax_bev.set_title(f"BEV · {box['l']:.2f}×{box['w']:.2f} m", fontsize=8.5, fontweight="bold", color="#0f172a")

    # ---- Right: Side View (u, z) ----
    side_slice = (np.abs(u) <= half) & (np.abs(v) <= hw + 0.8)
    side_gnd = side_slice & (~in_mask) & (z < z_floor)
    side_ag_out = side_slice & (~in_mask) & (z >= z_floor) & (np.abs(v) <= hw + 0.6)

    if np.any(side_gnd):
        ax_side.scatter(u[side_gnd], z[side_gnd], s=4, c="#cbd5e1", alpha=0.65, linewidths=0, zorder=1)
    if np.any(side_ag_out):
        ax_side.scatter(u[side_ag_out], z[side_ag_out], s=8, c="#ea580c", alpha=0.75, linewidths=0, zorder=3)
    if np.any(in_mask):
        ax_side.scatter(u[in_mask], z[in_mask], s=11, c="#16a34a", alpha=0.92, linewidths=0, zorder=4)

    box_bot = box["z"] - hh
    box_top = box["z"] + hh
    rect_side = Rectangle((-hl, box_bot), box["l"], box["h"], fill=False,
                          edgecolor="#1d4ed8", linewidth=1.8, zorder=5)
    ax_side.add_patch(rect_side)
    ax_side.annotate(
        "", xy=(hl + 0.7, box["z"]), xytext=(0.0, box["z"]),
        arrowprops=dict(arrowstyle="->", color="#1d4ed8", lw=1.6), zorder=6
    )

    if ground_z is not None:
        base_err = box_bot - ground_z
        ax_side.axhline(ground_z, color="#0f766e", linestyle="--", linewidth=1.3, zorder=2)
        side_title = f"Side · h={box['h']:.2f} m · Δđáy={base_err:+.2f} m"
    else:
        side_title = f"Side · h={box['h']:.2f} m · ground=N/A"

    z_min = min(box_bot, ground_z if ground_z is not None else box_bot) - 0.6
    z_max = max(box_top, (ground_z if ground_z is not None else box_bot) + 2.2) + 0.5
    ax_side.set_xlim(-half, half)
    ax_side.set_ylim(z_min, z_max)
    ax_side.set_xlabel("u (dọc, m)", fontsize=7.5, color="#334155")
    ax_side.set_ylabel("z (cao, m)", fontsize=7.5, color="#334155")
    ax_side.set_title(side_title, fontsize=8.5, fontweight="bold", color="#0f172a")

    dist = math.hypot(box["x"], box["y"])
    fig.suptitle(
        f"{box['lot']} · {box['frame']} · {box['box_id']} ({box['label']}) · r={dist:.1f}m · pts_in={n_in}",
        fontsize=9.5, fontweight="bold", color="#0f172a", y=0.99
    )
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.93))
    fig.savefig(out_path, dpi=110, facecolor="#ffffff")
    plt.close(fig)


def main():
    qc_path = ROOT / "ket-qua" / "qc.csv"
    out_dir = ROOT / "local" / "qc_thumbs"
    out_dir.mkdir(parents=True, exist_ok=True)

    with qc_path.open(newline="", encoding="utf-8-sig") as f:
        qc_rows = list(csv.DictReader(f))

    pending = [r for r in qc_rows if not is_done(r)]
    by_lot = {}
    for r in pending:
        by_lot.setdefault(r["lot"], []).append(r)

    count = 0
    for lot, rows in sorted(by_lot.items()):
        boxes, by_key = load_lot_boxes(lot)
        ctx = LotContext(ROOT / "data" / lot, boxes)
        for r in rows:
            key = (r["frame"], r["box_id"])
            box = by_key.get(key)
            if box is None:
                raise KeyError(f"Box not found: {lot} {key}")
            out_path = out_dir / f"{lot}_{r['frame']}_{r['box_id']}.png"
            render_thumbnail(box, ctx, out_path)
            count += 1

    print(f"Generated {count} thumbnails in {out_dir}")
    return count


if __name__ == "__main__":
    main()
