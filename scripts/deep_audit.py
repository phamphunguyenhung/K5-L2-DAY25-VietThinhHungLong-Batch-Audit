"""Deep statistical and LiDAR geometric audit across all 6 lots (1,092 boxes).

Outputs:
  local/deep_audit_summary.json  - Per-lot, per-class, cross-lot, and frame consistency metrics
  local/fix_optimization.json    - Parameter sweep verification for lo4, lo6, and other lots
"""

import argparse
import json
import math
from pathlib import Path
import statistics
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from batch_checks import REF_BASE, SIZES, LotContext, base, read_lot  # noqa: E402
LOTS = tuple(f"lo{i}" for i in range(1, 7))


def mad(arr):
    if len(arr) == 0:
        return None
    med = float(np.median(arr))
    return float(1.4826 * np.median(np.abs(arr - med)))


def iqr(arr):
    if len(arr) == 0:
        return None
    q75, q25 = np.percentile(arr, [75, 25])
    return float(q75 - q25)


def analyze_box(box, ctx):
    pts = ctx.points(box["frame"])
    dx_w = pts[:, 0] - box["x"]
    dy_w = pts[:, 1] - box["y"]
    c, s = math.cos(box["yaw"]), math.sin(box["yaw"])
    u = c * dx_w + s * dy_w
    v = -s * dx_w + c * dy_w
    dz_w = pts[:, 2] - box["z"]

    hl, hw, hh = box["l"] / 2.0, box["w"] / 2.0, box["h"] / 2.0
    in_mask = (np.abs(u) <= hl) & (np.abs(v) <= hw) & (np.abs(dz_w) <= hh)
    pts_in = pts[in_mask]
    u_in = u[in_mask]
    v_in = v[in_mask]

    # Ground estimation (5th percentile of 0-4m ring)
    ring_mask = (np.abs(u) <= hl + 4.0) & (np.abs(v) <= hw + 4.0) & ((np.abs(u) > hl) | (np.abs(v) > hw))
    ring_z = pts[ring_mask, 2]
    ground_z = None
    if len(ring_z) >= 12:
        g5 = float(np.percentile(ring_z, 5))
        if np.count_nonzero((ring_z >= g5 - 0.1) & (ring_z <= g5 + 0.15)) >= 12:
            ground_z = g5

    # Expanded box above ground for cluster coverage
    z_floor = (ground_z + 0.15) if ground_z is not None else (box["z"] - hh + 0.1)
    near_mask = (
        (np.abs(u) <= hl + 0.6)
        & (np.abs(v) <= hw + 0.6)
        & (pts[:, 2] >= z_floor)
        & (pts[:, 2] <= box["z"] + hh + 0.4)
    )
    in_above_ground = in_mask & (pts[:, 2] >= z_floor)
    n_near = int(np.count_nonzero(near_mask))
    n_in_ag = int(np.count_nonzero(in_above_ground))
    coverage = float(n_in_ag / n_near) if n_near > 0 else None
    pts_out_near = max(0, n_near - n_in_ag)

    # Cluster center offset
    dx_world = dy_world = du_local = dv_local = None
    if len(pts_in) >= 5:
        dx_world = float(np.median(pts_in[:, 0]) - box["x"])
        dy_world = float(np.median(pts_in[:, 1]) - box["y"])
        du_local = float(np.median(u_in))
        dv_local = float(np.median(v_in))

    # PCA yaw error (mod 180 deg) for elongated objects with >= 25 points
    pca_yaw_err_deg = None
    if len(pts_in) >= 25 and box["l"] > 1.3 * box["w"]:
        xy = pts_in[:, :2] - np.mean(pts_in[:, :2], axis=0)
        cov = np.cov(xy.T)
        eigvals, eigvecs = np.linalg.eigh(cov)
        if eigvals[1] > 2.0 * max(eigvals[0], 1e-6):
            major = eigvecs[:, 1]
            pca_yaw = math.atan2(major[1], major[0])
            diff = abs(pca_yaw - box["yaw"]) % math.pi
            diff = min(diff, math.pi - diff)
            pca_yaw_err_deg = math.degrees(diff)

    # Point-to-box surface distance for near-outside points
    dims = SIZES[box["label"]]
    in_table = all(lo <= box[k] <= hi for k, (lo, hi) in zip("lwh", dims))
    b_val = base(box)
    base_err = (b_val - ground_z) if ground_z is not None else None

    return {
        "frame": box["frame"],
        "label": box["label"],
        "dist": math.hypot(box["x"], box["y"]),
        "x": box["x"],
        "y": box["y"],
        "z": box["z"],
        "l": box["l"],
        "w": box["w"],
        "h": box["h"],
        "yaw": box["yaw"],
        "base": b_val,
        "ground_z": ground_z,
        "base_err": base_err,
        "n_pts": len(pts_in),
        "dx_world": dx_world,
        "dy_world": dy_world,
        "du_local": du_local,
        "dv_local": dv_local,
        "coverage": coverage,
        "pts_out_near": pts_out_near,
        "pca_yaw_err_deg": pca_yaw_err_deg,
        "in_table": in_table,
    }


def summarize_group(rows):
    if not rows:
        return {}
    bases = np.array([r["base"] for r in rows])
    base_errs = np.array([r["base_err"] for r in rows if r["base_err"] is not None])
    ls = np.array([r["l"] for r in rows])
    ws = np.array([r["w"] for r in rows])
    hs = np.array([r["h"] for r in rows])
    dxs = np.array([r["dx_world"] for r in rows if r["dx_world"] is not None and r["n_pts"] >= 20])
    dys = np.array([r["dy_world"] for r in rows if r["dy_world"] is not None and r["n_pts"] >= 20])
    covs = np.array([r["coverage"] for r in rows if r["coverage"] is not None])
    yaws_err = np.array([r["pca_yaw_err_deg"] for r in rows if r["pca_yaw_err_deg"] is not None])

    return {
        "n": len(rows),
        "in_table_rate": round(sum(r["in_table"] for r in rows) / len(rows), 3),
        "base_med": round(float(np.median(bases)), 3),
        "base_mad": round(mad(bases), 3),
        "base_iqr": round(iqr(bases), 3),
        "base_err_n": len(base_errs),
        "base_err_med": round(float(np.median(base_errs)), 3) if len(base_errs) else None,
        "base_err_mad": round(mad(base_errs), 3) if len(base_errs) else None,
        "l_med": round(float(np.median(ls)), 3),
        "l_mad": round(mad(ls), 3),
        "w_med": round(float(np.median(ws)), 3),
        "w_mad": round(mad(ws), 3),
        "h_med": round(float(np.median(hs)), 3),
        "h_mad": round(mad(hs), 3),
        "dx_n20": len(dxs),
        "dx_med": round(float(np.median(dxs)), 3) if len(dxs) else None,
        "dy_med": round(float(np.median(dys)), 3) if len(dys) else None,
        "coverage_med": round(float(np.median(covs)), 3) if len(covs) else None,
        "pca_yaw_err_med": round(float(np.median(yaws_err)), 2) if len(yaws_err) else None,
        "e6_lt5_count": sum(1 for r in rows if r["n_pts"] < 5),
        "e2_gt03_rate": round(sum(abs(e) > 0.3 for e in base_errs) / len(base_errs), 3) if len(base_errs) else None,
    }


def load_lots(data_dir, fixed_dir=None):
    all_rows = {}
    for lot in LOTS:
        lot_dir = data_dir / lot
        path = (fixed_dir / f"{lot}_fixed.json") if (fixed_dir and (fixed_dir / f"{lot}_fixed.json").is_file()) else (lot_dir / "prelabel.json")
        boxes = read_lot(path)
        ctx = LotContext(lot_dir, boxes)
        all_rows[lot] = [analyze_box(b, ctx) for b in boxes]
    return all_rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--fixed", type=Path, default=ROOT / "ket-qua")
    args = parser.parse_args()

    raw = load_lots(args.data, None)
    fixed = load_lots(args.data, args.fixed)

    summary = {"raw": {}, "fixed": {}, "cross_lot_car_raw": {}, "frame_consistency": {}}
    for tag, dataset in [("raw", raw), ("fixed", fixed)]:
        for lot in LOTS:
            rows = dataset[lot]
            lot_sum = {"total": len(rows), "by_class": {}}
            for cls in SIZES:
                cls_rows = [r for r in rows if r["label"] == cls]
                if cls_rows:
                    lot_sum["by_class"][cls] = summarize_group(cls_rows)
            summary[tag][lot] = lot_sum

    # Cross-lot Car comparison on raw
    for lot in LOTS:
        car = summary["raw"][lot]["by_class"].get("Car", {})
        cyc = summary["raw"][lot]["by_class"].get("Cyclist", {})
        ped = summary["raw"][lot]["by_class"].get("Pedestrian", {})
        summary["cross_lot_car_raw"][lot] = {
            "car": car,
            "cyclist": cyc,
            "pedestrian": ped,
        }

    # Frame consistency check for lo1..lo6 (Car base_err median per frame)
    for lot in LOTS:
        frames = sorted({r["frame"] for r in raw[lot]})
        f_stats = {}
        for f in frames:
            c_rows = [r for r in raw[lot] if r["frame"] == f and r["label"] == "Car"]
            be = [r["base_err"] for r in c_rows if r["base_err"] is not None]
            f_stats[f] = {
                "n_car": len(c_rows),
                "base_med": round(statistics.median(r["base"] for r in c_rows), 3) if c_rows else None,
                "base_err_med": round(statistics.median(be), 3) if be else None,
                "l_med": round(statistics.median(r["l"] for r in c_rows), 3) if c_rows else None,
            }
        summary["frame_consistency"][lot] = f_stats

    # Parameter sweep on lo4 (Car scale) and lo6 (all dz)
    opt = {"lo6_dz_sweep": [], "lo4_car_scale_sweep": []}
    lo6_rows = raw["lo6"]
    for dz in np.round(np.arange(-0.80, -0.35, 0.05), 2):
        be = [r["base_err"] + dz for r in lo6_rows if r["base_err"] is not None]
        e2_rate = sum(abs(e) > 0.3 for e in be) / len(be)
        car_b = [r["base"] + dz for r in lo6_rows if r["label"] == "Car"]
        opt["lo6_dz_sweep"].append({
            "dz": float(dz),
            "median_base_err": round(float(np.median(be)), 3),
            "e2_rate": round(e2_rate, 3),
            "car_base_med": round(float(np.median(car_b)), 3),
        })

    lo4_cars = [r for r in raw["lo4"] if r["label"] == "Car"]
    for sc in [1.0, 1.10, 1.15, 1.1764706, 1.20, 1.22, 1.25]:
        in_tab = sum(
            all(lo <= r[k] * sc <= hi for k, (lo, hi) in zip("lwh", SIZES["Car"]))
            for r in lo4_cars
        ) / len(lo4_cars)
        l_med = float(np.median([r["l"] * sc for r in lo4_cars]))
        w_med = float(np.median([r["w"] * sc for r in lo4_cars]))
        h_med = float(np.median([r["h"] * sc for r in lo4_cars]))
        opt["lo4_car_scale_sweep"].append({
            "scale": sc,
            "in_table_rate": round(in_tab, 3),
            "l_med": round(l_med, 3),
            "w_med": round(w_med, 3),
            "h_med": round(h_med, 3),
        })

    out_dir = ROOT / "local"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "deep_audit_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / "fix_optimization.json").write_text(json.dumps(opt, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=== CROSS-LOT RAW SUMMARY (Car / Cyclist / Pedestrian) ===")
    for lot in LOTS:
        t = summary["raw"][lot]["total"]
        c = summary["raw"][lot]["by_class"].get("Car", {})
        cy = summary["raw"][lot]["by_class"].get("Cyclist", {})
        pe = summary["raw"][lot]["by_class"].get("Pedestrian", {})
        print(
            f"{lot} (n={t}): Car(n={c.get('n')}, l={c.get('l_med')}, in_tab={c.get('in_table_rate')}, "
            f"base={c.get('base_med')}, base_err={c.get('base_err_med')}, e2={c.get('e2_gt03_rate')}, "
            f"dx={c.get('dx_med')}, dy={c.get('dy_med')}, cov={c.get('coverage_med')}, yaw_err={c.get('pca_yaw_err_med')})"
        )
        print(
            f"           Cyc(n={cy.get('n')}, h={cy.get('h_med')}, in_tab={cy.get('in_table_rate')}, "
            f"base={cy.get('base_med')}, base_err={cy.get('base_err_med')}) | "
            f"Ped(n={pe.get('n')}, l={pe.get('l_med')}, in_tab={pe.get('in_table_rate')}, "
            f"base={pe.get('base_med')}, base_err={pe.get('base_err_med')})"
        )
    print("\n=== FIXED SUMMARY (lo4, lo6) ===")
    for lot in ("lo4", "lo6"):
        c = summary["fixed"][lot]["by_class"].get("Car", {})
        cy = summary["fixed"][lot]["by_class"].get("Cyclist", {})
        print(
            f"{lot}_fixed: Car(l={c.get('l_med')}, w={c.get('w_med')}, h={c.get('h_med')}, in_tab={c.get('in_table_rate')}, "
            f"base={c.get('base_med')}, base_err={c.get('base_err_med')}, e2={c.get('e2_gt03_rate')}, cov={c.get('coverage_med')})"
        )
        print(
            f"           Cyc(base={cy.get('base_med')}, base_err={cy.get('base_err_med')}, e2={cy.get('e2_gt03_rate')})"
        )


if __name__ == "__main__":
    main()
