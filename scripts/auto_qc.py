"""Auto-QC Engine: LiDAR geometric analysis for all 1,092 boxes & 60 official QC samples.

Outputs:
  local/qc_suggestions.csv  - Machine suggestions for the 60 QC samples (NEVER written to reviewer/code in qc.csv)
  local/auto_qc_all.json    - Full geometric metrics for all boxes
"""

import argparse
import csv
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from batch_checks import SIZES, LotContext  # noqa: E402
from deep_audit import LOTS, analyze_box  # noqa: E402


def load_lot_with_ppid(data_dir, fixed_dir, lot):
    lot_dir = data_dir / lot
    fixed_path = (fixed_dir / f"{lot}_fixed.json") if fixed_dir else None
    path = fixed_path if (fixed_path and fixed_path.is_file()) else (lot_dir / "prelabel.json")
    doc = json.loads(path.read_text(encoding="utf-8"))
    boxes = []
    for frame, items in sorted(doc["frames"].items()):
        for n, raw in enumerate(items, 1):
            x, y, z = float(raw["x"]), float(raw["y"]), float(raw["z"])
            if math.hypot(x, y) > 50.0:
                continue
            attrs = raw.get("attributes") or {}
            pp_id = raw.get("pp_id", attrs.get("pp_id", ""))
            boxes.append({
                "lot": lot,
                "frame": frame,
                "box_id": f"p{n}",
                "pp_id": pp_id,
                "label": raw["label"],
                "x": x,
                "y": y,
                "z": z,
                "l": float(raw["length"]),
                "w": float(raw["width"]),
                "h": float(raw["height"]),
                "yaw": float(raw["yaw"]) % math.tau,
                "score": raw.get("score", attrs.get("pp_score")),
            })
    return lot_dir, boxes


def expected_min_points(cls, dist):
    # Empirical LiDAR density expectation by distance & class size
    scale = {"Car": 1.0, "Truck": 1.5, "Bus": 2.0, "Cyclist": 0.45, "Pedestrian": 0.25}.get(cls, 0.5)
    base_pts = 180.0 * ((15.0 / max(dist, 5.0)) ** 1.6) * scale
    return max(3.0, base_pts)


def classify_box(m):
    cls = m["label"]
    dist = m["dist"]
    n_pts = m["n_pts"]
    base_err = m["base_err"]
    cov = m["coverage"]
    pts_out = m["pts_out_near"]
    yaw_err = m["pca_yaw_err_deg"]
    du = m["du_local"]
    dv = m["dv_local"]
    dims = SIZES[cls]
    l, w, h = m["l"], m["w"], m["h"]

    exp_pts = expected_min_points(cls, dist)
    density_ratio = n_pts / exp_pts

    # Dimension deviations
    out_table = any(not (lo <= val <= hi) for val, (lo, hi) in zip((l, w, h), dims))
    out_e3_15 = any(not (lo * 0.85 <= val <= hi * 1.15) for val, (lo, hi) in zip((l, w, h), dims))

    # Likelihood scores (0..1)
    p_ghost = 0.0
    if n_pts == 0:
        p_ghost = 0.95
    elif n_pts < 5 and dist < 35.0:
        p_ghost = 0.80
    elif n_pts < 5:
        p_ghost = 0.55
    elif density_ratio < 0.12 and dist < 30.0:
        p_ghost = 0.45

    p_misclass = 0.0
    if cls == "Car" and l < 2.8 and w < 1.3:
        p_misclass = 0.75
    elif cls == "Cyclist" and l < 1.1 and w < 1.0:
        p_misclass = 0.65
    elif cls == "Pedestrian" and l > 1.3:
        p_misclass = 0.65

    p_occluded = 0.0
    if dist > 20.0 and density_ratio < 0.35 and n_pts >= 5:
        p_occluded = 0.65
    elif cov is not None and cov < 0.65 and pts_out >= 15:
        p_occluded = 0.55

    # Determine suggested_code, suggested_level, status, confidence
    issues = []
    ev_parts = [f"pts={n_pts} (r={dist:.1f}m)"]

    if n_pts < 5:
        issues.append(("E6", "nang", 0.88 if dist < 35.0 else 0.62))
        ev_parts.append(f"ít điểm (<5, kỳ vọng ~{exp_pts:.0f})")

    if base_err is not None:
        ev_parts.append(f"đáy_lệch={base_err:+.2f}m")
        if abs(base_err) > 0.30:
            lvl = "nang" if abs(base_err) > 0.60 else "chinh"
            conf = 0.85 if abs(base_err) > 0.45 else 0.70
            issues.append(("E2", lvl, conf))
    else:
        ev_parts.append("ground=N/A")

    if out_e3_15:
        issues.append(("E3", "chinh", 0.88))
        ev_parts.append(f"dims={l:.2f}x{w:.2f}x{h:.2f}m (ngoài±15%)")
    elif out_table:
        issues.append(("E3", "nhe", 0.68))
        ev_parts.append(f"dims={l:.2f}x{w:.2f}x{h:.2f}m (rìa B4.3)")

    if cov is not None:
        ev_parts.append(f"cov={cov:.2f}")
        if cov < 0.45 and pts_out >= 15 and n_pts >= 10:
            issues.append(("E7", "chinh", 0.65))

    if yaw_err is not None:
        ev_parts.append(f"pca_yaw_err={yaw_err:.1f}°")
        if yaw_err > 25.0 and n_pts >= 40:
            issues.append(("E1", "chinh", 0.62))

    if du is not None and dv is not None:
        center_off = math.hypot(du, dv)
        if center_off > 0.8 and cov is not None and cov < 0.60:
            ev_parts.append(f"cụm_lệch={center_off:.2f}m")

    if p_misclass >= 0.65:
        issues.append(("E4", "chinh", p_misclass))

    if not issues:
        # Check if uncertain due to sparse points, missing ground, or occlusion
        if base_err is None or n_pts < 12 or (cov is not None and cov < 0.55):
            status = "UNCERTAIN"
            suggested_code = "OK"
            suggested_level = ""
            confidence = 0.55
            review_required = "Y"
        else:
            status = "AUTO_PASS"
            suggested_code = "OK"
            suggested_level = ""
            confidence = 0.88 if n_pts >= 30 and abs(base_err) <= 0.20 else 0.76
            review_required = "N"
    else:
        # Pick highest-confidence issue
        issues.sort(key=lambda x: x[2], reverse=True)
        suggested_code, suggested_level, confidence = issues[0]
        if suggested_code in ("E4", "E1") or confidence < 0.72:
            status = "HUMAN_REQUIRED"
        else:
            status = "SUSPECT"
        review_required = "Y"

    return {
        "status": status,
        "suggested_code": suggested_code,
        "suggested_level": suggested_level,
        "confidence": round(confidence, 2),
        "evidence": "; ".join(ev_parts),
        "review_required": review_required,
        "p_ghost": round(p_ghost, 2),
        "p_misclass": round(p_misclass, 2),
        "p_occluded": round(p_occluded, 2),
        "density_ratio": round(density_ratio, 2),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--fixed", type=Path, default=ROOT / "ket-qua")
    parser.add_argument("--qc", type=Path, default=ROOT / "ket-qua" / "qc.csv")
    parser.add_argument("--out-csv", type=Path, default=ROOT / "local" / "qc_suggestions.csv")
    parser.add_argument("--out-json", type=Path, default=ROOT / "local" / "auto_qc_all.json")
    args = parser.parse_args()

    all_boxes = {}
    lookup = {}
    for lot in LOTS:
        lot_dir, boxes = load_lot_with_ppid(args.data, args.fixed, lot)
        ctx = LotContext(lot_dir, boxes)
        all_boxes[lot] = []
        for b in boxes:
            m = analyze_box(b, ctx)
            m["pp_id"] = b["pp_id"]
            m["box_id"] = b["box_id"]
            m["lot"] = lot
            m["score"] = b["score"]
            qc_res = classify_box(m)
            m.update(qc_res)
            all_boxes[lot].append(m)
            lookup[(lot, b["frame"], b["box_id"])] = m

    # Read official 60 QC samples
    with args.qc.open(newline="", encoding="utf-8-sig") as f:
        qc_rows = list(csv.DictReader(f))

    args.out_csv.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "lot", "frame", "box_id", "pp_id", "class",
        "suggested_code", "suggested_level", "confidence", "evidence", "review_required",
    ]
    status_counts = {}
    with args.out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in qc_rows:
            key = (r["lot"], r["frame"], r["box_id"])
            m = lookup.get(key)
            if not m:
                w.writerow({
                    "lot": r["lot"], "frame": r["frame"], "box_id": r["box_id"],
                    "pp_id": "", "class": r["class"],
                    "suggested_code": "UNCERTAIN", "suggested_level": "",
                    "confidence": 0.0, "evidence": "Không tìm thấy trong tệp cuối", "review_required": "Y",
                })
                status_counts["MISSING"] = status_counts.get("MISSING", 0) + 1
                continue
            status_counts[m["status"]] = status_counts.get(m["status"], 0) + 1
            w.writerow({
                "lot": r["lot"],
                "frame": r["frame"],
                "box_id": r["box_id"],
                "pp_id": m["pp_id"],
                "class": r["class"],
                "suggested_code": m["suggested_code"],
                "suggested_level": m["suggested_level"],
                "confidence": m["confidence"],
                "evidence": f"[{m['status']}] {m['evidence']}",
                "review_required": m["review_required"],
            })

    args.out_json.write_text(json.dumps(all_boxes, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Auto-QC analyzed {sum(len(v) for v in all_boxes.values())} boxes -> {args.out_json}")
    print(f"60 QC samples classification: {status_counts} -> {args.out_csv}")


if __name__ == "__main__":
    main()
