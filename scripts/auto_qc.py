"""Auto-QC Engine V3: LiDAR geometric analysis with reduced false positives and plain-Vietnamese explanations.

Outputs:
  local/qc_suggestions.csv  - Machine suggestions for the 60 QC samples (NEVER written to reviewer/code in qc.csv)
  local/auto_qc_all.json    - Full geometric metrics, plain-Vietnamese explanations, questions & auto-notes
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

CAT_OK = "Không phát hiện lỗi hình học rõ ràng"
CAT_ERR = "Có bằng chứng định lượng về lỗi"
CAT_CAM = "Cần nhìn camera để phân biệt"
CAT_NODATA = "Không đủ dữ liệu để kết luận"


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
    # Class-specific and distance-aware baseline
    scale = {"Car": 1.0, "Truck": 1.4, "Bus": 1.8, "Cyclist": 0.40, "Pedestrian": 0.22}.get(cls, 0.5)
    base_pts = 160.0 * ((15.0 / max(dist, 5.0)) ** 1.65) * scale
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
    min_obj_pts = 15 if cls in ("Car", "Truck", "Bus") else 10

    out_table = any(not (lo <= val <= hi) for val, (lo, hi) in zip((l, w, h), dims))
    out_e3_15 = any(not (lo * 0.85 <= val <= hi * 1.15) for val, (lo, hi) in zip((l, w, h), dims))

    direct_issues = []
    cam_reasons = []
    questions = []

    # 1. Ground contact check (direct quantitative evidence)
    if base_err is not None and abs(base_err) > 0.30:
        lvl = "nang" if abs(base_err) > 0.60 else "chinh"
        dir_txt = "cao hơn mặt đường" if base_err > 0 else "cắm xuống dưới mặt đường"
        direct_issues.append((
            "E2", lvl,
            f"Đáy khung {dir_txt} {abs(base_err):.2f} m (vượt ngưỡng 0,30 m).",
            f"Đáy khung {dir_txt} {abs(base_err):.2f} m so với mặt đường cục bộ."
        ))
        questions.append("Khung có chạm đúng mặt đường không?")

    # 2. Size check (direct quantitative evidence)
    if out_e3_15:
        direct_issues.append((
            "E3", "chinh",
            f"Kích thước {l:.2f} × {w:.2f} × {h:.2f} m lệch quá 15% so với chuẩn {cls} trong Bảng 4.3.",
            f"Kích thước {l:.2f}×{w:.2f}×{h:.2f} m ngoài khoảng Bảng 4.3 (>15%)."
        ))
        questions.append(f"Kích thước khung có phù hợp với {cls} thực tế không?")
    elif out_table:
        cam_reasons.append(f"Kích thước {l:.2f} × {w:.2f} × {h:.2f} m nằm sát rìa ngoài Bảng 4.3.")
        questions.append(f"Kích thước khung có bị ngắn hoặc hẹp hơn vật thể trên ảnh không?")

    # 3. Ghost box vs far/occluded object (do NOT confuse sparse far/occluded with ghost)
    if n_pts == 0:
        direct_issues.append((
            "E6", "nang",
            f"Không có điểm LiDAR nào bên trong khung ở khoảng cách {dist:.1f} m.",
            f"0 điểm LiDAR ở khoảng cách {dist:.1f} m; kiểm tra box ma."
        ))
        questions.append("Trên ảnh camera có vật thể thật ở vị trí này không?")
    elif n_pts < 5 and dist < 28.0:
        direct_issues.append((
            "E6", "nang",
            f"Chỉ có {n_pts} điểm LiDAR dù vật thể khá gần ({dist:.1f} m), nghi ngờ box ma.",
            f"Chỉ có {n_pts} điểm LiDAR ở cự ly gần {dist:.1f} m."
        ))
        questions.append("Trên ảnh camera có vật thể thật không hay chỉ là nền/bụi cây?")
    elif n_pts < 5:
        cam_reasons.append(f"Vật thể ở xa ({dist:.1f} m) nên chỉ thu được {n_pts} điểm LiDAR (có thể bị che khuất hoặc ở rìa tầm quét).")
        questions.append("Vật thể ở xa/bị che — ảnh camera có thấy xe hoặc người không?")
    elif density_ratio < 0.25 and dist > 20.0:
        cam_reasons.append(f"Vật thể cách cảm biến {dist:.1f} m, dữ liệu LiDAR tương đối thưa ({n_pts} điểm).")

    # 4. Center offset (E7): NEVER infer from low coverage alone!
    # Require enough object points AND clear shift in local frame AND outside > inside
    if du is not None and dv is not None and n_pts >= min_obj_pts:
        shift = math.hypot(du, dv)
        if shift > 0.65 and cov is not None and cov < 0.45 and pts_out > n_pts:
            direct_issues.append((
                "E7", "chinh",
                f"Cụm điểm vật thể lệch tâm khung khoảng {shift:.2f} m và nhiều điểm tràn ra ngoài.",
                f"Tâm khung lệch cụm điểm {shift:.2f} m."
            ))
            questions.append("Khung có ôm đúng trọng tâm vật thể không?")
        elif cov is not None and cov < 0.50 and pts_out >= 15:
            cam_reasons.append(f"Có {pts_out} điểm LiDAR ở sát mép ngoài khung (có thể là nền/tường hoặc khung hơi lệch). Chưa thể kết luận box lệch tâm.")
            questions.append("Khung có ôm gọn vật thể hay bị lệch sang bên/lẫn vào tường rào?")

    # 5. Orientation (E1): only when dense and clearly rotated
    if yaw_err is not None and yaw_err > 30.0 and n_pts >= 40:
        cam_reasons.append(f"Trục chính cụm điểm lệch góc khoảng {yaw_err:.0f}° so với hướng khung. Hãy kiểm tra đầu/đuôi trên ảnh camera.")
        questions.append("Hướng mũi tên (đầu xe/người) có đúng chiều thực tế không?")

    # Build final category, suggestion, and plain-Vietnamese explanation
    if direct_issues:
        suggested_code, suggested_level, expl, auto_note = direct_issues[0]
        if len(direct_issues) > 1:
            expl += " " + direct_issues[1][2]
        status = CAT_ERR
        review_required = "Y"
    elif base_err is None and n_pts < min_obj_pts:
        suggested_code, suggested_level = "OK", ""
        status = CAT_NODATA
        expl = f"Vật thể cách cảm biến {dist:.1f} m, ít điểm LiDAR ({n_pts} điểm) và không ước lượng được mặt đường quanh khung. Cần nhìn ảnh camera để xác nhận."
        auto_note = ""
        review_required = "Y"
        if not questions:
            questions = ["Trên ảnh camera có thấy đúng vật thể này không?", "Khung có ôm đúng vật thể không?"]
    elif cam_reasons:
        suggested_code, suggested_level = "OK", ""
        status = CAT_CAM
        expl = " ".join(cam_reasons) + " Hãy đối chiếu ảnh camera."
        auto_note = ""
        review_required = "Y"
        if not questions:
            questions = ["Khung có ôm đúng vật thể trên ảnh camera không?"]
    else:
        suggested_code, suggested_level = "OK", ""
        status = CAT_OK
        g_txt = f"đáy sát mặt đường (chênh {base_err:+.2f} m)" if base_err is not None else "chưa đo được mặt đường"
        expl = f"Không phát hiện lỗi hình học rõ ràng: có {n_pts} điểm LiDAR ở cự ly {dist:.1f} m, {g_txt}, kích thước trong Bảng 4.3."
        auto_note = "Khớp LiDAR và mặt đường"
        review_required = "N"
        questions = ["Xác nhận nhanh: khung trên ảnh và LiDAR khớp vật thể chứ?"]

    return {
        "status": status,
        "suggested_code": suggested_code,
        "suggested_level": suggested_level,
        "confidence": "",  # Không tự đặt số confidence chưa hiệu chuẩn
        "evidence": expl,
        "auto_note": auto_note,
        "questions": questions,
        "review_required": review_required,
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

    with args.qc.open(newline="", encoding="utf-8-sig") as f:
        qc_rows = list(csv.DictReader(f))

    args.out_csv.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "lot", "frame", "box_id", "pp_id", "class",
        "suggested_code", "suggested_level", "confidence", "evidence", "review_required",
    ]
    status_counts = {}
    pending_counts = {}
    with args.out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in qc_rows:
            key = (r["lot"], r["frame"], r["box_id"])
            m = lookup.get(key)
            if not m:
                continue
            status_counts[m["status"]] = status_counts.get(m["status"], 0) + 1
            if not (r.get("reviewer") or "").strip():
                pending_counts[m["status"]] = pending_counts.get(m["status"], 0) + 1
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
    print("60 QC samples:", status_counts)
    print("Pending samples:", pending_counts)


if __name__ == "__main__":
    main()
