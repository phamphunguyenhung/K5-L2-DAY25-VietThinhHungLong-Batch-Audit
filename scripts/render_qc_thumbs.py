"""Render large, crisp BEV and Side-View LiDAR PNGs into local/qc_thumbs_v3/ for V3 QC Review Workspace."""

import csv
import json
import math
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from batch_checks import LotContext  # noqa: E402


def render_pair(box, ctx, out_bev: Path, out_side: Path):
    pts = ctx.points(box["frame"])
    dx = pts[:, 0] - box["x"]
    dy = pts[:, 1] - box["y"]
    c, s = math.cos(box["yaw"]), math.sin(box["yaw"])
    u = c * dx + s * dy
    v = -s * dx + c * dy
    z = pts[:, 2]

    hl, hw, hh = box["l"] / 2.0, box["w"] / 2.0, box["h"] / 2.0
    ground_z = ctx.ground_z(box)

    pad_u = max(hl + 3.0, 4.5)
    pad_v = max(hw + 3.0, 4.5)
    win = (np.abs(u) <= pad_u) & (np.abs(v) <= pad_v)
    u_w, v_w, z_w = u[win], v[win], z[win]

    in_mask = (np.abs(u_w) <= hl) & (np.abs(v_w) <= hw) & (np.abs(z_w - box["z"]) <= hh)
    g_mask = (~in_mask) & ((z_w <= (ground_z + 0.15)) if ground_z is not None else False)
    out_mask = (~in_mask) & (~g_mask)

    # BEV plot
    fig, ax = plt.subplots(figsize=(6.0, 4.4), dpi=130)
    if np.any(g_mask):
        ax.scatter(u_w[g_mask], v_w[g_mask], s=4, c="#cbd5e1", alpha=0.6, label="Mặt đất")
    if np.any(out_mask):
        ax.scatter(u_w[out_mask], v_w[out_mask], s=10, c="#f97316", alpha=0.75, label="Điểm ngoài")
    if np.any(in_mask):
        ax.scatter(u_w[in_mask], v_w[in_mask], s=14, c="#1d4ed8", alpha=0.95, label=f"Trong box ({int(np.count_nonzero(in_mask))})")
    rect = patches.Rectangle((-hl, -hw), box["l"], box["w"], linewidth=2.2, edgecolor="#dc2626", facecolor="none")
    ax.add_patch(rect)
    ax.annotate("", xy=(hl + 0.8, 0), xytext=(0, 0), arrowprops=dict(arrowstyle="->", color="#dc2626", lw=2.2))
    ax.set_xlim(-pad_u, pad_u)
    ax.set_ylim(-pad_v, pad_v)
    ax.set_aspect("equal", "box")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.set_xlabel("Dọc theo xe (m)")
    ax.set_ylabel("Ngang (m)")
    ax.set_title("Nhìn từ trên xuống (BEV)", fontsize=11, fontweight="bold")
    ax.legend(loc="upper right", fontsize=8, framealpha=0.9)
    fig.tight_layout()
    fig.savefig(out_bev)
    plt.close(fig)

    # Side-view plot (u vs z)
    fig, ax = plt.subplots(figsize=(6.0, 4.0), dpi=130)
    if np.any(g_mask):
        ax.scatter(u_w[g_mask], z_w[g_mask], s=4, c="#cbd5e1", alpha=0.6, label="Mặt đất")
    if np.any(out_mask):
        ax.scatter(u_w[out_mask], z_w[out_mask], s=10, c="#f97316", alpha=0.75, label="Điểm ngoài")
    if np.any(in_mask):
        ax.scatter(u_w[in_mask], z_w[in_mask], s=14, c="#1d4ed8", alpha=0.95, label="Trong box")
    rect_s = patches.Rectangle((-hl, box["z"] - hh), box["l"], box["h"], linewidth=2.2, edgecolor="#dc2626", facecolor="none")
    ax.add_patch(rect_s)
    if ground_z is not None:
        ax.axhline(ground_z, color="#15803d", linestyle="--", linewidth=1.8, label=f"Mặt đường ({ground_z:.2f}m)")
    ax.set_xlim(-pad_u, pad_u)
    z_min = min(box["z"] - hh - 0.8, (ground_z - 0.5) if ground_z is not None else -2.8)
    z_max = max(box["z"] + hh + 0.8, 1.0)
    ax.set_ylim(z_min, z_max)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.set_xlabel("Dọc theo xe (m)")
    ax.set_ylabel("Độ cao Z (m)")
    ax.set_title("Nhìn từ mặt bên (Side View)", fontsize=11, fontweight="bold")
    ax.legend(loc="upper right", fontsize=8, framealpha=0.9)
    fig.tight_layout()
    fig.savefig(out_side)
    plt.close(fig)


def main():
    out_dir = ROOT / "local" / "qc_thumbs_v3"
    out_dir.mkdir(parents=True, exist_ok=True)
    with (ROOT / "ket-qua" / "qc.csv").open(newline="", encoding="utf-8-sig") as f:
        qc_rows = list(csv.DictReader(f))

    by_lot = {}
    for r in qc_rows:
        by_lot.setdefault(r["lot"], []).append(r)

    rendered = 0
    for lot, rows in sorted(by_lot.items()):
        fp = ROOT / "ket-qua" / f"{lot}_fixed.json"
        p = fp if fp.is_file() else (ROOT / "data" / lot / "prelabel.json")
        doc = json.loads(p.read_text(encoding="utf-8"))
        boxes = []
        box_map = {}
        for frame, items in sorted(doc["frames"].items()):
            for n, raw in enumerate(items, 1):
                b = {
                    "frame": frame, "box_id": f"p{n}", "label": raw["label"],
                    "x": float(raw["x"]), "y": float(raw["y"]), "z": float(raw["z"]),
                    "l": float(raw["length"]), "w": float(raw["width"]), "h": float(raw["height"]),
                    "yaw": float(raw["yaw"]),
                }
                boxes.append(b)
                box_map[(frame, f"p{n}")] = b
        ctx = LotContext(ROOT / "data" / lot, boxes)
        for r in rows:
            key = f"{lot}_{r['frame']}_{r['box_id']}"
            ob = out_dir / f"{key}_bev.png"
            os_ = out_dir / f"{key}_side.png"
            b = box_map.get((r["frame"], r["box_id"]))
            if b:
                render_pair(b, ctx, ob, os_)
                rendered += 1

    print(f"Rendered {rendered} BEV+Side pairs -> {out_dir}")


if __name__ == "__main__":
    main()
