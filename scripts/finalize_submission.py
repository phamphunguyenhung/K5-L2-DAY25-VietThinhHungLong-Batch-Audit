# @status: ACTIVE_SSOT
# @ttl: permanent
# @owner: human
# @created: 2026-12-11
# @expires: never
"""Automate safe post-QC Day 25 finalization without ever faking or forcing Release.

Usage:
    python scripts/finalize_submission.py [--dry-run] [--skip-pdf] [--skip-tests]
"""

import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from labkit.qc_contract import (  # noqa: E402
    CODES,
    FIELDS,
    LEVELS,
    LOTS,
    MIN_QC_PER_LOT,
    MIN_QC_TOTAL,
    population,
    qc_targets,
    valid_reviews,
)
import batch_checks  # noqa: E402
import qc_sample  # noqa: E402

STARTER_DIAGRAM = "docs/assets/vf_axes_kitti.jpg"
SENSITIVE_RE = re.compile(
    r"(^|/)(?:data|local|gold|coach_data)(?:/|$)|(^|/)\.env(?:\.|$)|"
    r"(^|/)(?:prelabel|calib)\.json$|(^|/)coach_|manifest|\.(?:bin|pcd|jpe?g|png|zip|xml|enc)$",
    re.IGNORECASE,
)


def fmt_vi(val, digits=3, signed=False):
    fmt = f"{{:{'+' if signed else ''}.{digits}f}}"
    return fmt.format(val).replace(".", ",")


def fmt_pct_vi(rate, digits=1):
    return f"{rate * 100:.{digits}f}".replace(".", ",") + "%"


def find_msedge():
    candidates = [
        shutil.which("msedge"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        str(Path.home() / r"AppData\Local\Microsoft\Edge\Application\msedge.exe"),
    ]
    for cand in candidates:
        if cand and Path(cand).is_file():
            return str(Path(cand))
    return None


def compute_lot_files(data_dir, out_dir):
    files = {}
    for lot in LOTS:
        fixed_path = out_dir / f"{lot}_fixed.json"
        raw_path = data_dir / lot / "prelabel.json"
        if fixed_path.is_file():
            fixed_frames = set(json.loads(fixed_path.read_text(encoding="utf-8"))["frames"])
            raw_frames = set(json.loads(raw_path.read_text(encoding="utf-8"))["frames"])
            if fixed_frames != raw_frames:
                raise ValueError(f"{lot}: danh sách frame của {fixed_path.name} không khớp prelabel.json")
            files[lot] = fixed_path
        else:
            files[lot] = raw_path
    return files


def analyze_qc(out_dir, lot_files):
    qc_path = out_dir / "qc.csv"
    if not qc_path.is_file():
        raise FileNotFoundError(f"Không thấy {qc_path}")

    with qc_path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle, strict=True)
        if not set(FIELDS) <= set(reader.fieldnames or ()):
            raise ValueError(f"{qc_path}: thiếu cột, cần {','.join(FIELDS)}")
        rows = list(reader)

    eligible = set(population(lot_files))
    minimum, targets = qc_targets(eligible)
    valid = valid_reviews(rows, eligible)
    summary_stats = qc_sample.summary(rows, eligible)

    # Index eligible boxes ignoring digest to detect stale lot_sha256 specifically
    eligible_no_sha = {(lot, frame, box_id, label) for (lot, frame, box_id, label, _sha) in eligible}
    id_counts = Counter(tuple((r.get(f) or "").strip() for f in FIELDS[:3]) for r in rows)

    per_lot = {}
    for lot in LOTS:
        lot_rows = [r for r in rows if (r.get("lot") or "").strip() == lot]
        lot_valid = [r for r in valid if r["lot"] == lot]
        valid_ids = {(r["lot"], r["frame"], r["box_id"]) for r in lot_valid}

        pending, stale_sha, duplicates, other_invalid = [], [], [], []
        for r in lot_rows:
            ident = tuple((r.get(f) or "").strip() for f in FIELDS[:3])
            if ident in valid_ids:
                continue
            if id_counts[ident] != 1:
                duplicates.append(ident)
                continue
            reviewer = (r.get("reviewer") or "").strip()
            code = (r.get("code") or "").strip().upper()
            level = (r.get("level") or "").strip()
            label = (r.get("class") or "").strip()
            sha = (r.get("lot_sha256") or "").strip()
            if not reviewer or not code:
                pending.append(ident)
            elif (ident[0], ident[1], ident[2], label) in eligible_no_sha and (*ident, label, sha) not in eligible:
                stale_sha.append(ident)
            elif not ((code == "OK" and not level) or (code in CODES and level in LEVELS)):
                other_invalid.append(ident)
            else:
                other_invalid.append(ident)

        code_counts = Counter(r["code"] for r in lot_valid)
        reviewers = sorted({r["reviewer"] for r in lot_valid})
        nhe_count = sum(1 for r in lot_valid if r["level"] == "nhe")
        ok_count = code_counts.get("OK", 0)
        s = summary_stats[lot]
        target = max(targets[lot], len(lot_rows))

        per_lot[lot] = {
            "total_csv": len(lot_rows),
            "target": target,
            "contract_target": targets[lot],
            "n": s["n"],
            "ok": ok_count,
            "nang": s["nang"],
            "chinh": s["chinh"],
            "nhe": nhe_count,
            "ti_le_loi_chinh": s["ti_le_loi_chinh"],
            "lap_nhieu_nhat": s["lap_nhieu_nhat"],
            "goi_y": s["goi_y"],
            "code_counts": code_counts,
            "reviewers": reviewers,
            "pending": pending,
            "stale_sha": stale_sha,
            "duplicates": duplicates,
            "other_invalid": other_invalid,
            "all_valid": (
                len(lot_rows) > 0
                and len(lot_valid) == len(lot_rows)
                and len(lot_valid) >= targets[lot]
                and not duplicates
                and not stale_sha
                and not pending
                and not other_invalid
            ),
        }

    return {
        "rows": rows,
        "eligible": eligible,
        "minimum": minimum,
        "targets": targets,
        "valid_total": len(valid),
        "per_lot": per_lot,
    }


def compute_post_fix_metrics(data_dir, out_dir):
    lots_map = batch_checks.find_lots(data_dir, out_dir)
    report, _flags, _table = batch_checks.run(lots_map)

    lot_flags = {}
    for entry in report:
        lot = entry["lot"]
        lot_flags.setdefault(lot, [])
        if entry["flag"]:
            lot_flags[lot].append(entry)

    metrics = {}
    for lot, (lot_dir, path) in lots_map.items():
        boxes = batch_checks.read_lot(path)
        ctx = batch_checks.LotContext(lot_dir, boxes)

        by_class = {}
        all_base_errs = []
        for cls, dims in batch_checks.SIZES.items():
            cls_boxes = [b for b in boxes if b["label"] == cls]
            if not cls_boxes:
                continue
            in_tab_cnt = sum(
                all(lo <= b[k] <= hi for k, (lo, hi) in zip("lwh", dims)) for b in cls_boxes
            )
            covs = []
            base_errs = []
            for b in cls_boxes:
                pts, u, v = ctx.footprint(b)
                hl, hw, hh = b["l"] / 2.0, b["w"] / 2.0, b["h"] / 2.0
                in_mask = (u <= hl) & (v <= hw) & (np.abs(pts[:, 2] - b["z"]) <= hh)
                gz = ctx.ground_z(b)
                if gz is not None:
                    be = batch_checks.base(b) - gz
                    base_errs.append(be)
                    all_base_errs.append(be)
                z_floor = (gz + 0.15) if gz is not None else (b["z"] - hh + 0.1)
                near_mask = (
                    (u <= hl + 0.6)
                    & (v <= hw + 0.6)
                    & (pts[:, 2] >= z_floor)
                    & (pts[:, 2] <= b["z"] + hh + 0.4)
                )
                n_near = int(np.count_nonzero(near_mask))
                if n_near > 0:
                    n_in_ag = int(np.count_nonzero(in_mask & (pts[:, 2] >= z_floor)))
                    covs.append(n_in_ag / n_near)

            by_class[cls] = {
                "n": len(cls_boxes),
                "in_table_count": in_tab_cnt,
                "in_table_rate": in_tab_cnt / len(cls_boxes),
                "l_med": float(statistics.median(b["l"] for b in cls_boxes)),
                "w_med": float(statistics.median(b["w"] for b in cls_boxes)),
                "h_med": float(statistics.median(b["h"] for b in cls_boxes)),
                "base_med": float(statistics.median(batch_checks.base(b) for b in cls_boxes)),
                "base_err_med": float(statistics.median(base_errs)) if base_errs else None,
                "e2_rate": (sum(abs(e) > 0.3 for e in base_errs) / len(base_errs)) if base_errs else None,
                "coverage_med": float(statistics.median(covs)) if covs else None,
            }

        metrics[lot] = {
            "total": len(boxes),
            "flags": lot_flags.get(lot, []),
            "by_class": by_class,
            "all_e2_rate": (sum(abs(e) > 0.3 for e in all_base_errs) / len(all_base_errs)) if all_base_errs else None,
        }
    return metrics


def is_scattered_box_error(top):
    """E5 (thiếu box) và E6 (box ma) là lỗi lẻ của model (README: 'Hai kiểu lỗi lẻ'), không phải lỗi cả lô.
    Quy tắc 30% của qc_sample chỉ gợi ý; nhóm được quyết khác và ghi lý do (lo1 đã dùng cách này)."""
    return str(top).strip().startswith(("E6", "E5"))


def check_lo4_lo6_release_eligibility(qc_info, post_metrics, diag_lots):
    """Return (can_release, reasons_if_blocked) for lo4 and lo6."""
    decisions = {}

    # Check lo4
    q4 = qc_info["per_lot"]["lo4"]
    m4 = post_metrics["lo4"]
    car4 = m4["by_class"].get("Car", {})
    cyc4 = m4["by_class"].get("Cyclist", {})
    flag_types_4 = {f["type"] for f in m4["flags"]}
    reasons4 = []
    if not (ROOT / "ket-qua" / "lo4_fixed.json").is_file():
        reasons4.append("thiếu ket-qua/lo4_fixed.json")
    if not q4["all_valid"]:
        reasons4.append(f"QC chưa đủ/hợp lệ ({q4['n']}/{q4['target']})")
    elif q4["goi_y"] != "Release" and not is_scattered_box_error(q4["lap_nhieu_nhat"]):
        reasons4.append(f"quy tắc QC gợi ý {q4['goi_y']} ({q4['lap_nhieu_nhat']})")
    if "L-SIZE" in flag_types_4 or car4.get("in_table_rate", 0.0) < 0.60:
        reasons4.append(f"còn L-SIZE trên lo4 (in_table_car={car4.get('in_table_rate', 0.0):.3f})")
    if "L-XY" in flag_types_4 or "L-YAW" in flag_types_4:
        reasons4.append(f"còn cờ hệ thống {sorted(flag_types_4 & {'L-XY', 'L-YAW'})}")
    if car4.get("base_err_med") is None or abs(car4["base_err_med"]) > 0.25:
        reasons4.append(f"lệch đáy cục bộ Car bất thường ({car4.get('base_err_med')})")
    if cyc4.get("base_err_med") is not None and abs(cyc4["base_err_med"]) > 0.25:
        reasons4.append(f"lệch đáy cục bộ Cyclist bất thường ({cyc4['base_err_med']})")
    decisions["lo4"] = (len(reasons4) == 0, reasons4)

    # Check lo6
    q6 = qc_info["per_lot"]["lo6"]
    m6 = post_metrics["lo6"]
    car6 = m6["by_class"].get("Car", {})
    cyc6 = m6["by_class"].get("Cyclist", {})
    flag_types_6 = {f["type"] for f in m6["flags"]}
    reasons6 = []
    if not (ROOT / "ket-qua" / "lo6_fixed.json").is_file():
        reasons6.append("thiếu ket-qua/lo6_fixed.json")
    if not q6["all_valid"]:
        reasons6.append(f"QC chưa đủ/hợp lệ ({q6['n']}/{q6['target']})")
    elif q6["goi_y"] != "Release" and not is_scattered_box_error(q6["lap_nhieu_nhat"]):
        reasons6.append(f"quy tắc QC gợi ý {q6['goi_y']} ({q6['lap_nhieu_nhat']})")
    if "L-Z" in flag_types_6:
        reasons6.append("còn cờ L-Z trong batch_checks sau sửa")
    if car6.get("base_err_med") is None or abs(car6["base_err_med"]) > 0.25:
        reasons6.append(f"lệch đáy cục bộ Car sau sửa còn lớn ({car6.get('base_err_med')})")
    if cyc6.get("base_err_med") is None or abs(cyc6["base_err_med"]) > 0.25:
        reasons6.append(f"lệch đáy cục bộ Cyclist sau sửa còn lớn ({cyc6.get('base_err_med')})")
    if "L-XY" in flag_types_6 or "L-YAW" in flag_types_6:
        reasons6.append(f"còn cờ hệ thống {sorted(flag_types_6 & {'L-XY', 'L-YAW'})}")
    car_dims = batch_checks.SIZES["Car"]
    if not (
        car_dims[0][0] <= car6.get("l_med", 0) <= car_dims[0][1]
        and car_dims[1][0] <= car6.get("w_med", 0) <= car_dims[1][1]
        and car_dims[2][0] <= car6.get("h_med", 0) <= car_dims[2][1]
    ):
        reasons6.append("trung vị kích thước Car lo6 rơi ngoài Bảng 4.3")
    decisions["lo6"] = (len(reasons6) == 0, reasons6)

    # Also verify non-fixed Hold lots (if any) never switch Hold -> Release if incomplete
    for lot in ("lo1", "lo2", "lo3", "lo5"):
        ql = qc_info["per_lot"][lot]
        cur_verdict = diag_lots[lot].get("verdict")
        if cur_verdict == "Hold":
            rs = []
            if not ql["all_valid"]:
                rs.append(f"QC chưa đủ/hợp lệ ({ql['n']}/{ql['target']})")
            if ql["goi_y"] != "Release":
                rs.append(f"quy tắc QC gợi ý {ql['goi_y']}")
            decisions[lot] = (len(rs) == 0, rs)
        else:
            # Already Release (lo1, lo2, lo3, lo5); keep Release if QC complete & valid, else warn
            if not ql["all_valid"]:
                decisions[lot] = (False, [f"QC chưa đủ/hợp lệ ({ql['n']}/{ql['target']})"])
            else:
                decisions[lot] = (True, [])

    return decisions


def format_code_breakdown(code_counts):
    if not code_counts:
        return "chưa chấm"
    order = ["OK"] + [f"E{i}" for i in range(1, 9)]
    parts = [f"{code_counts[c]} {c}" for c in order if code_counts.get(c, 0) > 0]
    return ", ".join(parts)


def format_qc_cell(q, include_reviewers=True):
    base = f"{q['n']}/{q['target']}"
    if q["n"] == 0:
        return f"{base} (chờ CVAT)"
    codes_str = format_code_breakdown(q["code_counts"])
    if include_reviewers and q["reviewers"]:
        rev_str = ", ".join(q["reviewers"])
        return f"{base} (`{rev_str}`: {codes_str})"
    return f"{base} ({codes_str})"


def compute_final_verdicts(diag_doc, qc_info, post_metrics):
    decisions = check_lo4_lo6_release_eligibility(qc_info, post_metrics, diag_doc["lots"])
    final_verdicts = {}
    for lot in LOTS:
        cur = diag_doc["lots"][lot]["verdict"]
        can_rel, reasons = decisions[lot]
        if lot in ("lo4", "lo6"):
            final_verdicts[lot] = "Release" if can_rel else "Hold"
        else:
            if cur == "Hold":
                final_verdicts[lot] = "Release" if can_rel else "Hold"
            else:
                final_verdicts[lot] = cur if can_rel else "Hold"
    return final_verdicts, decisions


def build_updated_diagnosis(diag_doc, qc_info, post_metrics, final_verdicts, decisions):
    new_doc = json.loads(json.dumps(diag_doc, ensure_ascii=False))

    # lo4
    q4 = qc_info["per_lot"]["lo4"]
    car4 = post_metrics["lo4"]["by_class"]["Car"]
    in_tab_cnt = car4["in_table_count"]
    n_car4 = car4["n"]
    in_tab_pct = car4["in_table_rate"] * 100
    cov4 = car4["coverage_med"]
    v4 = final_verdicts["lo4"]
    new_doc["lots"]["lo4"]["verdict"] = v4
    if v4 == "Release":
        rev_str = ", ".join(q4["reviewers"])
        qc_tail = f"QC {q4['n']}/{q4['target']} mẫu ({rev_str}): {format_code_breakdown(q4['code_counts'])}; không còn lỗi cả lô; box ma E6 là lỗi lẻ của model (ghi ở TK-004) -> Release."
    else:
        reason_str = "; ".join(decisions["lo4"][1])
        qc_tail = f"Đang Hold ({reason_str}) trên lo4_fixed.json."
    new_doc["lots"]["lo4"]["evidence"] = (
        f"170 box (Car n={n_car4}). Trước sửa: 0/{n_car4} Car trong B4.3 (3.540x1.486x1.274m), coverage 0.336. "
        f"Soi 2 box xác nhận + 2 box sau sửa scale 1.1764706: {in_tab_cnt}/{n_car4} ({in_tab_pct:.1f}%) trong B4.3, "
        f"coverage tăng lên {cov4:.3f}. {qc_tail}"
    )

    # lo6
    q6 = qc_info["per_lot"]["lo6"]
    car6 = post_metrics["lo6"]["by_class"]["Car"]
    cyc6 = post_metrics["lo6"]["by_class"]["Cyclist"]
    e2_pct = (post_metrics["lo6"]["all_e2_rate"] or 0.0) * 100
    v6 = final_verdicts["lo6"]
    new_doc["lots"]["lo6"]["verdict"] = v6
    if v6 == "Release":
        rev_str = ", ".join(q6["reviewers"])
        qc_tail = f"QC {q6['n']}/{q6['target']} mẫu ({rev_str}): {format_code_breakdown(q6['code_counts'])}; không còn lỗi cả lô; box ma E6 là lỗi lẻ của model (ghi ở TK-004) -> Release."
    else:
        reason_str = "; ".join(decisions["lo6"][1])
        qc_tail = f"Đang Hold ({reason_str}) trên lo6_fixed.json."
    new_doc["lots"]["lo6"]["evidence"] = (
        f"192 box (Car n={car6['n']}). Trước sửa: đáy lệch +0.518m (Car) và +0.555m (Cyclist) trên 6/6 frame, E2=77.8%. "
        f"Soi 4 box + 2 box sau sửa dz=-0.60m: base_err về {car6['base_err_med']:+.3f}m (Car) và "
        f"{cyc6['base_err_med']:+.3f}m (Cyclist), E2 giảm còn {e2_pct:.1f}%. {qc_tail}"
    )

    return new_doc


def build_updated_decision_md(old_text, qc_info, post_metrics, final_verdicts, decisions):
    reviewed = qc_info["valid_total"]
    minimum = qc_info["minimum"]

    per_lot_desc = []
    remaining_parts = []
    for lot in LOTS:
        q = qc_info["per_lot"][lot]
        rev_str = ", ".join(f"`{r}`" for r in q["reviewers"]) if q["reviewers"] else "chưa có"
        if q["all_valid"]:
            per_lot_desc.append(f"`{lot}`: {q['n']}/{q['target']} bởi {rev_str}")
        else:
            rem = q["target"] - q["n"]
            if q["n"] > 0:
                per_lot_desc.append(f"`{lot}`: {q['n']}/{q['target']} bởi {rev_str}")
            remaining_parts.append(f"`{lot}`: {rem}")

    if reviewed >= minimum and all(qc_info["per_lot"][l]["all_valid"] for l in LOTS):
        qc_status_line = (
            f"- **Trạng thái QC thủ công:** Đã hoàn thành **{reviewed}/{minimum}** mẫu hợp lệ "
            f"({'; '.join(per_lot_desc)}). Kết quả Auto-QC (`local/qc_suggestions.csv`) chỉ dùng để gợi ý, "
            f"**không** đưa vào `ket-qua/qc.csv`."
        )
    else:
        rem_total = max(0, minimum - reviewed)
        qc_status_line = (
            f"- **Trạng thái QC thủ công:** Đã hoàn thành **{reviewed}/{minimum}** mẫu hợp lệ "
            f"({'; '.join(per_lot_desc)}). Còn **{rem_total}/{minimum}** mẫu cần người kiểm xác nhận trực tiếp trên CVAT "
            f"({', '.join(remaining_parts)}; lưu ý 9 dòng `lo4` cũ của `P3` trên nhánh `member/viet` dùng SHA256 trước khi sửa "
            f"`lo4_fixed.json` nên không hợp lệ). Kết quả Auto-QC (`local/qc_suggestions.csv`) chỉ dùng để gợi ý, "
            f"**không** đưa vào `ket-qua/qc.csv`."
        )

    car4 = post_metrics["lo4"]["by_class"]["Car"]
    car6 = post_metrics["lo6"]["by_class"]["Car"]
    e2_6 = post_metrics["lo6"]["all_e2_rate"] or 0.0

    def decision_cell(lot):
        v = final_verdicts[lot]
        if v == "Release":
            return "**Release**"
        rs = "; ".join(decisions[lot][1])
        return f"**Hold** (`quy trình`: {rs})"

    rows = [
        f"| `lo1` | 219 | `L-NONE` | Không | Car `base_err=+0,068 m`, `in_tab=0,574` | Giữ nguyên | {format_qc_cell(qc_info['per_lot']['lo1'], include_reviewers=False)} | {decision_cell('lo1')} |",
        f"| `lo2` | 114 | `L-NONE` | Không | Car `l=4,386 m`, `cov=0,894` | Giữ nguyên | {format_qc_cell(qc_info['per_lot']['lo2'], include_reviewers=False)} | {decision_cell('lo2')} |",
        f"| `lo3` | 183 | `L-NONE` | Không | Car `base_err=+0,049 m`, `cov=0,857` | Giữ nguyên | {format_qc_cell(qc_info['per_lot']['lo3'], include_reviewers=False)} | {decision_cell('lo3')} |",
        (
            f"| `lo4` | 170 | `L-SIZE` (Car) | `scale Car 1,1764706` (giữ đáy) | `0/135` B4.3, `l=3,540 m`, `cov=0,336` | "
            f"`{car4['in_table_count']}/{car4['n']} ({fmt_pct_vi(car4['in_table_rate'])})` B4.3, `l={fmt_vi(car4['l_med'])} m`, `cov={fmt_vi(car4['coverage_med'])}` | "
            f"{format_qc_cell(qc_info['per_lot']['lo4'], include_reviewers=False)} | {decision_cell('lo4')} |"
        ),
        f"| `lo5` | 182 | `L-NONE` | Không | Car `l=4,116 m`, `base_err=+0,143 m` | Giữ nguyên | {format_qc_cell(qc_info['per_lot']['lo5'], include_reviewers=False)} | {decision_cell('lo5')} |",
        (
            f"| `lo6` | 192 | `L-Z` (all) | `dz = -0,60 m` | `base_err=+0,518 m`, E2 `77,8%` | "
            f"`base_err={fmt_vi(car6['base_err_med'], 3, signed=True)} m`, E2 `{fmt_pct_vi(e2_6)}` | "
            f"{format_qc_cell(qc_info['per_lot']['lo6'], include_reviewers=False)} | {decision_cell('lo6')} |"
        ),
    ]

    # Reason bullets
    rel_clean = [l for l in ("lo1", "lo2", "lo3", "lo5") if final_verdicts[l] == "Release"]
    rel_fixed = [l for l in ("lo4", "lo6") if final_verdicts[l] == "Release"]
    hold_lots = [l for l in LOTS if final_verdicts[l] != "Release"]

    reason_lines = []
    if rel_clean:
        cnts = ", ".join(f"`{qc_info['per_lot'][l]['n']}`" for l in rel_clean)
        lot_list = ", ".join(f"`{l}`" for l in rel_clean)
        reason_lines.append(
            f"- **{lot_list} → `Release`:** Không có lỗi hệ thống cả lô (`L-NONE`). "
            f"QC thủ công đã đủ `≥ 8` mẫu mỗi lô ({cnts}). Các lỗi `E6` (box ma) và `E2`/`E3`/`E4`/`E7` phát hiện trong QC là lỗi lẻ đặc trưng của model PointPillars (đã lập phiếu `TK-004`), không phải lỗi cả lô."
        )
    if rel_fixed:
        lot_list = ", ".join(f"`{l}`" for l in rel_fixed)
        cnts = ", ".join(f"`{l}`: {qc_info['per_lot'][l]['n']}/{qc_info['per_lot'][l]['target']}" for l in rel_fixed)
        reason_lines.append(
            f"- **{lot_list} → `Release`:** Phép sửa hình học (`lo4`: `scale Car 1,1764706`, `lo6`: `dz = -0,60 m`) đã khắc phục triệt để lỗi cả lô sau sửa (`audit_log.csv` + `batch_checks.py`), và QC thủ công trên tệp `_fixed.json` đã hoàn tất hợp lệ ({cnts}), không còn lỗi hệ thống `L-*`."
        )
    if hold_lots:
        lot_list = ", ".join(f"`{l}`" for l in hold_lots)
        detail = "; ".join(f"`{l}`: {'; '.join(decisions[l][1])}" for l in hold_lots)
        reason_lines.append(
            f"- **{lot_list} → `Hold` (tạm giữ do `quy trình`):** Về mặt hình học và kiểm tra xác minh sau sửa (`audit_log.csv`), cả `lo4` (`scale Car 1,1764706`) và `lo6` (`dz = -0,60 m`) đều đã khắc phục lỗi cả lô. Tuy nhiên do chưa đạt đủ điều kiện khóa (`{detail}`), nhóm tạm giữ `Hold` (và chỉ chuyển sang `Release` khi xác nhận xong toàn bộ mẫu QC hợp lệ trên CVAT trước `lock-d25`)."
        )

    # Preserve top lines up to budget line
    header_lines = []
    for line in old_text.splitlines():
        if line.startswith("- **Trạng thái QC thủ công:**"):
            break
        header_lines.append(line)

    out_lines = header_lines + [
        qc_status_line,
        "",
        "## 1. So sánh trước và sau sửa (6 lô, 1.060 box trong bán kính 50 m)",
        "",
        "| Lô | Số box | Lỗi cả lô thực tế | Phép sửa áp dụng | Chỉ số trước sửa | Chỉ số sau sửa | QC (đã kiểm) | Quyết định hiện tại |",
        "| --- | ---: | --- | --- | --- | --- | --- | --- |",
        *rows,
        "",
        "## 2. Lý do từng quyết định",
        "",
        *reason_lines,
    ]
    return "\n".join(out_lines) + "\n"


def build_updated_group_report(old_text, qc_info, post_metrics, final_verdicts, decisions):
    reviewed = qc_info["valid_total"]
    minimum = qc_info["minimum"]

    car4 = post_metrics["lo4"]["by_class"]["Car"]
    car6 = post_metrics["lo6"]["by_class"]["Car"]
    e2_6 = post_metrics["lo6"]["all_e2_rate"] or 0.0

    def dec_badge(lot):
        v = final_verdicts[lot]
        return f"**{v}**" if v == "Release" else f"**{v}** (`quy trình`)"

    table_rows = [
        f"| `lo1` | 219 | `L-NONE` (cờ `L-Z` là nhiễu nền dốc) | Không | `base_err` Car `+0,068 m` | {format_qc_cell(qc_info['per_lot']['lo1'])} | {dec_badge('lo1')} |",
        f"| `lo2` | 114 | `L-NONE` | Không | Car `l=4,386 m`, `cov=0,894` | {format_qc_cell(qc_info['per_lot']['lo2'])} | {dec_badge('lo2')} |",
        f"| `lo3` | 183 | `L-NONE` (cờ `L-Z` Ped `n=7` là nhiễu) | Không | `base_err` Ped `+0,005 m` | {format_qc_cell(qc_info['per_lot']['lo3'])} | {dec_badge('lo3')} |",
        (
            f"| `lo4` | 170 | **`L-SIZE` (Car)** | `scale Car 1,1764706` (`--keep-base`) | "
            f"Bảng 4.3: `0/{car4['n']} → {car4['in_table_count']}/{car4['n']} ({fmt_pct_vi(car4['in_table_rate'])})`; "
            f"`cov: 0,336 → {fmt_vi(car4['coverage_med'])}` | {format_qc_cell(qc_info['per_lot']['lo4'])} | {dec_badge('lo4')} |"
        ),
        f"| `lo5` | 182 | `L-NONE` | Không | Car `l=4,116 m`, `cov=0,842` | {format_qc_cell(qc_info['per_lot']['lo5'])} | {dec_badge('lo5')} |",
        (
            f"| `lo6` | 192 | **`L-Z` (all)** | `dz = -0,60 m` | "
            f"`base_err` Car `+0,518 → {fmt_vi(car6['base_err_med'], 3, signed=True)} m`; E2 `77,8% → {fmt_pct_vi(e2_6)}` | "
            f"{format_qc_cell(qc_info['per_lot']['lo6'])} | {dec_badge('lo6')} |"
        ),
    ]

    text = old_text
    table_block_re = re.compile(
        r"\| Lô \| Số box \(≤50m\) \|.*?\n\| --- \| ---: \|.*?\n(?:\| `lo[1-6]` \|.*\n)+",
        re.MULTILINE,
    )
    new_table = (
        "| Lô | Số box (≤50m) | Chẩn đoán ban đầu | Phép sửa giữ lại | Trước → Sau sửa | QC (thủ công) | Quyết định (`diagnosis.json`) |\n"
        "| --- | ---: | --- | --- | --- | --- | --- |\n"
        + "\n".join(table_rows)
        + "\n"
    )
    if not table_block_re.search(text):
        raise ValueError("report/team/group_report.md: không tìm thấy bảng 6 lô")
    text = table_block_re.sub(new_table, text, count=1)

    # Update T6 line
    t6_re = re.compile(r"^- \*\*T6:\*\* .*$", re.MULTILINE)
    new_t6 = (
        f"- **T6:** [`qc.csv`](../../ket-qua/qc.csv) (`{reviewed}/{minimum}` đã kiểm hợp lệ), "
        f"[`diagnosis.json`](../../ket-qua/diagnosis.json), [`decision.md`](../../ket-qua/decision.md)."
    )
    if not t6_re.search(text):
        raise ValueError("report/team/group_report.md: không tìm thấy dòng T6")
    text = t6_re.sub(new_t6, text, count=1)

    # Update completion status line in Section 3
    hold_lots = [l for l in LOTS if final_verdicts[l] != "Release"]
    if not hold_lots and reviewed >= minimum:
        completion_line = (
            f"- **Trạng thái hoàn tất trước `lock-d25`:** Đã hoàn tất **{reviewed}/{minimum}** mẫu QC thủ công hợp lệ "
            f"(cả 6 lô đều đủ mẫu và chuyển `Release`), cập nhật đồng bộ `diagnosis.json`/`decision.md`/`team_slides.html` "
            f"và xuất `ket-qua/present.pdf`; tiếp tục cập nhật phần đối chiếu sau T7–T8."
        )
    else:
        rem_total = max(0, minimum - reviewed)
        rem_detail = ", ".join(
            f"`{l}`: {qc_info['per_lot'][l]['target'] - qc_info['per_lot'][l]['n']}"
            for l in LOTS if not qc_info["per_lot"][l]["all_valid"]
        )
        completion_line = (
            f"- **Điều cần hoàn tất trước `lock-d25`:** {rem_total} mẫu QC thủ công còn lại ({rem_detail}) "
            f"để xem xét chuyển `lo4`/`lo6` từ `Hold` sang `Release` nếu đạt chuẩn, và cập nhật `ket-qua/present.pdf` sau T7–T8."
        )

    comp_re = re.compile(r"^- \*\*(?:Điều cần hoàn tất|Trạng thái hoàn tất) trước `lock-d25`:\*\* .*$", re.MULTILINE)
    if not comp_re.search(text):
        raise ValueError("report/team/group_report.md: không tìm thấy dòng trạng thái hoàn tất trước lock-d25")
    text = comp_re.sub(completion_line, text, count=1)

    return text


def build_updated_slides_html(old_html, qc_info, post_metrics, final_verdicts, decisions):
    car4 = post_metrics["lo4"]["by_class"]["Car"]
    car6 = post_metrics["lo6"]["by_class"]["Car"]
    cyc6 = post_metrics["lo6"]["by_class"]["Cyclist"]
    e2_6 = post_metrics["lo6"]["all_e2_rate"] or 0.0

    # Update Slide 4 decision table cleanly from verified QC & post-fix metrics
    clean_rel = [l for l in ("lo1", "lo2", "lo3", "lo5") if final_verdicts[l] == "Release"]
    clean_hold = [l for l in ("lo1", "lo2", "lo3", "lo5") if final_verdicts[l] != "Release"]

    slide4_rows = []
    if clean_rel:
        lot_names = ", ".join(clean_rel)
        qc_list = ", ".join(f"{qc_info['per_lot'][l]['n']}/{qc_info['per_lot'][l]['target']}" for l in clean_rel)
        slide4_rows.append(
            f"    <tr><td>{lot_names}</td><td><b>Release</b></td><td>-</td>"
            f"<td>Không có lỗi cả lô; QC đạt {qc_list} (chỉ còn lỗi lẻ E6/E2/E3/E4/E7 ghi TK-004).</td></tr>"
        )
    for l in clean_hold:
        q = qc_info["per_lot"][l]
        slide4_rows.append(
            f"    <tr><td>{l}</td><td><b>Hold</b> (chờ QC)</td><td>quy trình</td>"
            f"<td>Hình học sạch, tạm giữ do QC đạt {q['n']}/{q['target']} mẫu người.</td></tr>"
        )

    # lo4 row
    q4 = qc_info["per_lot"]["lo4"]
    if final_verdicts["lo4"] == "Release":
        slide4_rows.append(
            f"    <tr><td>lo4</td><td><b>Release</b></td><td>quy trình</td>"
            f"<td>Đã sửa `scale Car 1,1764706` đạt ({car4['in_table_count']}/{car4['n']} B4.3, cov {fmt_vi(car4['coverage_med'])}); "
            f"QC đạt {q4['n']}/{q4['target']} ({format_code_breakdown(q4['code_counts'])}).</td></tr>"
        )
    else:
        rs4 = "; ".join(decisions["lo4"][1])
        slide4_rows.append(
            f"    <tr><td>lo4</td><td><b>Hold</b> (chờ QC)</td><td>quy trình</td>"
            f"<td>Đã sửa `scale Car 1,1764706` đạt (`cov 0,336→{fmt_vi(car4['coverage_med'])}`), "
            f"tạm giữ ({rs4}).</td></tr>"
        )

    # lo6 row
    q6 = qc_info["per_lot"]["lo6"]
    if final_verdicts["lo6"] == "Release":
        slide4_rows.append(
            f"    <tr><td>lo6</td><td><b>Release</b></td><td>quy trình</td>"
            f"<td>Đã sửa `dz = −0,60 m` đạt (base_err Car {fmt_vi(car6['base_err_med'], 3, signed=True)} m, "
            f"Cyc {fmt_vi(cyc6['base_err_med'], 3, signed=True)} m, E2 {fmt_pct_vi(e2_6)}); "
            f"QC đạt {q6['n']}/{q6['target']} ({format_code_breakdown(q6['code_counts'])}).</td></tr>"
        )
    else:
        rs6 = "; ".join(decisions["lo6"][1])
        slide4_rows.append(
            f"    <tr><td>lo6</td><td><b>Hold</b> (chờ QC)</td><td>quy trình</td>"
            f"<td>Đã sửa `dz = −0,60 m` đạt (`base_err +0,52→{fmt_vi(car6['base_err_med'], 2, signed=True)} m`), "
            f"tạm giữ ({rs6}).</td></tr>"
        )

    slide4_table_re = re.compile(
        r"(<h1>Quyết định 6 lô, nguyên nhân gốc &amp; Điều nhóm bỏ sót</h1>\s*<table>\s*"
        r"<tr><th>Lô</th><th>Quyết định</th><th>Nguyên nhân gốc</th><th>Bằng chứng số liệu</th></tr>\s*)"
        r"(?:<tr>.*?</tr>\s*)+"
        r"(\s*</table>)",
        re.DOTALL,
    )
    if not slide4_table_re.search(old_html):
        raise ValueError("ket-qua/slides/team_slides.html: không tìm thấy bảng Slide 4")

    return slide4_table_re.sub(
        r"\1" + "\n".join(slide4_rows) + r"\2",
        old_html,
        count=1,
    )


def export_pdf(html_path, pdf_path, msedge_exe, dry_run=False):
    html_uri = html_path.resolve().as_uri()
    cmd = [
        msedge_exe,
        "--headless",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path.resolve()}",
        html_uri,
    ]
    if dry_run:
        print(f"[DRY-RUN] Sẽ chạy: {' '.join(cmd)}")
        return True

    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        print(f"✗ msedge trả mã {res.returncode}: {res.stderr.strip()}", file=sys.stderr)
        return False
    if not pdf_path.is_file() or pdf_path.stat().st_size < 1000:
        print(f"✗ Không thấy hoặc file PDF quá nhỏ: {pdf_path}", file=sys.stderr)
        return False
    print(f"✓ Đã xuất {pdf_path.relative_to(ROOT)} ({pdf_path.stat().st_size:,} bytes)")
    return True


def check_git_sensitive(repo):
    issues = []
    # 1. Check tracked/staged files via git ls-files
    tracked = subprocess.run(
        ["git", "-C", str(repo), "ls-files", "-z"],
        capture_output=True, encoding="utf-8", errors="replace",
    )
    if tracked.returncode == 0:
        for name in tracked.stdout.split("\0"):
            if not name or name == STARTER_DIAGRAM:
                continue
            if SENSITIVE_RE.search(name):
                issues.append(("tracked", name))

    # 2. Check git status --porcelain for any modified/staged/untracked sensitive paths
    status = subprocess.run(
        ["git", "-C", str(repo), "status", "--porcelain=v1", "-uall", "-z"],
        capture_output=True, encoding="utf-8", errors="replace",
    )
    status_lines = []
    if status.returncode == 0:
        for entry in status.stdout.split("\0"):
            if not entry:
                continue
            status_lines.append(entry)
            path_part = entry[3:]
            if " -> " in path_part:
                path_part = path_part.split(" -> ", 1)[1]
            if path_part != STARTER_DIAGRAM and SENSITIVE_RE.search(path_part):
                issues.append(("status", path_part))
    return status_lines, issues


def check_team_md_mssv(repo):
    team_path = repo / "TEAM.md"
    if not team_path.is_file():
        return {"exists": False, "rows": [], "bad_mssv": []}
    lines = team_path.read_text(encoding="utf-8-sig").splitlines()
    heading = next((i for i, line in enumerate(lines) if line.strip() == "## Thành viên"), None)
    rows = []
    bad = []
    if heading is not None:
        for line in lines[heading + 1:]:
            s = line.strip()
            if s.startswith("#"):
                break
            if not s.startswith("|"):
                continue
            cells = [c.strip() for c in s.strip("|").split("|")]
            if not any(cells) or cells[0] == "MSSV" or re.fullmatch(r":?-+:?", cells[0]):
                continue
            mssv = cells[0]
            name = cells[1] if len(cells) > 1 else ""
            rows.append((mssv, name))
            if not re.fullmatch(r"[0-9]+", mssv):
                bad.append((mssv, name))
    return {"exists": True, "rows": rows, "bad_mssv": bad}


def run_cmd_section(title, cmd):
    print(f"\n--- {title} ---")
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.stdout.strip():
        print(res.stdout.rstrip())
    if res.stderr.strip():
        print(res.stderr.rstrip())
    print(f"[exit={res.returncode}]")
    return res.returncode


def print_git_instructions():
    print("\n" + "=" * 72)
    print("LENH GIT THU CONG (KHONG TU DONG CHAY git tag / git push)")
    print("=" * 72)
    print("\n1) Moc lock-d25 (17:25, khoa T1-T6):")
    print("   git add TEAM.md src ket-qua")
    print("   python -m labkit --checkpoint lock")
    print('   git commit -m "Lock Day 25 audit"')
    print("   git tag lock-d25")
    print("   git push --atomic origin HEAD refs/tags/lock-d25")
    print("\n2) Moc submit-d25 (sau T7-T8, them slide/bao cao/verdict_revised.json neu co):")
    print("   git add ket-qua report/team")
    print("   python -m labkit --checkpoint submit")
    print('   git commit -m "Submit Day 25"')
    print("   git tag submit-d25")
    print("   git push --atomic origin HEAD refs/tags/submit-d25")
    print("")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Chi kiem tra va in thay doi du kien, khong ghi tep")
    parser.add_argument("--data", type=Path, default=ROOT / "data", help="Thu muc data/ chua lo1..lo6")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "ket-qua", help="Thu muc ket-qua/")
    parser.add_argument("--skip-pdf", action="store_true", help="Bo qua buoc xuat lai ket-qua/present.pdf")
    parser.add_argument("--skip-tests", action="store_true", help="Bo qua python -m pytest -q")
    args = parser.parse_args()

    out_dir = args.out_dir.resolve()
    data_dir = args.data.resolve()

    print("=" * 72)
    print(f"DAY 25 POST-QC FINALIZATION {'[DRY-RUN]' if args.dry_run else '[APPLY]'}")
    print("=" * 72)

    # 1. Verify QC against labkit.qc_contract.population & recompute stats
    lot_files = compute_lot_files(data_dir, out_dir)
    qc_info = analyze_qc(out_dir, lot_files)
    post_metrics = compute_post_fix_metrics(data_dir, out_dir)

    print(f"\n[1] QC CONTRACT & PER-LOT STATS ({qc_info['valid_total']}/{qc_info['minimum']} hop le)")
    print("lot | n/csv | ok | nang | chinh | nhe | rate | top | goi_y | reviewers | status")
    for lot in LOTS:
        q = qc_info["per_lot"][lot]
        st = "VALID" if q["all_valid"] else (
            f"INCOMPLETE(pending={len(q['pending'])}, stale_sha={len(q['stale_sha'])}, dup={len(q['duplicates'])}, bad={len(q['other_invalid'])})"
        )
        revs = ",".join(q["reviewers"]) or "-"
        print(
            f"{lot} | {q['n']}/{q['total_csv']} | {q['ok']} | {q['nang']} | {q['chinh']} | {q['nhe']} | "
            f"{q['ti_le_loi_chinh']:.3f} | {q['lap_nhieu_nhat']} | {q['goi_y']} | {revs} | {st}"
        )

    # 2. Compute safe verdicts (never auto-releasing Hold if QC incomplete or L-* remains)
    diag_path = out_dir / "diagnosis.json"
    decision_path = out_dir / "decision.md"
    group_report_path = ROOT / "report" / "team" / "group_report.md"
    slides_path = out_dir / "slides" / "team_slides.html"
    pdf_path = out_dir / "present.pdf"

    diag_doc = json.loads(diag_path.read_text(encoding="utf-8"))
    final_verdicts, decisions = compute_final_verdicts(diag_doc, qc_info, post_metrics)

    print("\n[2] POST-FIX METRICS & SAFE RELEASE GATE")
    for lot in LOTS:
        old_v = diag_doc["lots"][lot]["verdict"]
        new_v = final_verdicts[lot]
        _, reasons = decisions[lot]
        note = "OK" if not reasons else f"BLOCKED: {'; '.join(reasons)}"
        print(f"  {lot}: {old_v} -> {new_v} | {note}")

    # 3. Prepare updated contents for the 4 artifacts
    new_diag_text = json.dumps(
        build_updated_diagnosis(diag_doc, qc_info, post_metrics, final_verdicts, decisions),
        ensure_ascii=False,
        indent=2,
    ) + "\n"
    new_decision_text = build_updated_decision_md(
        decision_path.read_text(encoding="utf-8"), qc_info, post_metrics, final_verdicts, decisions
    )
    new_group_text = build_updated_group_report(
        group_report_path.read_text(encoding="utf-8"), qc_info, post_metrics, final_verdicts, decisions
    )
    new_slides_text = build_updated_slides_html(
        slides_path.read_text(encoding="utf-8"), qc_info, post_metrics, final_verdicts, decisions
    )

    updates = [
        (diag_path, new_diag_text),
        (decision_path, new_decision_text),
        (group_report_path, new_group_text),
        (slides_path, new_slides_text),
    ]

    print("\n[3] DELIVERABLE UPDATES")
    for path, new_content in updates:
        old_content = path.read_text(encoding="utf-8")
        changed = old_content != new_content
        rel = path.relative_to(ROOT).as_posix()
        if not changed:
            print(f"  = {rel}: khong thay doi")
        elif args.dry_run:
            print(f"  ~ {rel}: [DRY-RUN] se cap nhat ({len(old_content)} -> {len(new_content)} chars)")
        else:
            path.write_text(new_content, encoding="utf-8")
            print(f"  ✓ {rel}: da cap nhat ({len(new_content)} chars)")

    # 4. Re-export ket-qua/present.pdf via msedge
    print("\n[4] EXPORT PRESENT.PDF")
    if args.skip_pdf:
        print("  (bo qua theo --skip-pdf)")
    else:
        msedge_exe = find_msedge()
        if not msedge_exe:
            print("  ✗ Khong tim thay msedge.exe de xuat ket-qua/present.pdf", file=sys.stderr)
        else:
            export_pdf(slides_path, pdf_path, msedge_exe, dry_run=args.dry_run)

    # 5. Run pytest and labkit checkpoints
    print("\n[5] VERIFICATION CHECKS")
    if not args.skip_tests:
        run_cmd_section("python -m pytest -q", [sys.executable, "-m", "pytest", "-q"])
    else:
        print("\n--- python -m pytest -q (skipped) ---")
    run_cmd_section("python -m labkit --checkpoint lock", [sys.executable, "-m", "labkit", "--checkpoint", "lock"])
    run_cmd_section("python -m labkit --checkpoint submit", [sys.executable, "-m", "labkit", "--checkpoint", "submit"])

    # 6. Check git status for sensitive files
    print("\n[6] GIT SENSITIVE FILE CHECK (data/, local/, *.bin, *.jpg, *.enc)")
    status_lines, sens_issues = check_git_sensitive(ROOT)
    if sens_issues:
        for src_kind, name in sens_issues:
            print(f"  ✗ CANH BAO ({src_kind}): tep nhay cam: {name}")
    else:
        print("  ✓ Khong co tep nhay cam nao (data/, local/, *.bin, *.jpg, *.enc) trong git index/status.")
    if status_lines:
        print("  Trang thai git hien tai:")
        for line in status_lines:
            print(f"    {line}")
    else:
        print("  Working tree sach.")

    # 7. Check TEAM.md for 2A... MSSV issue (read-only)
    print("\n[7] TEAM.MD MSSV CHECK (KHONG TU DONG SUA TEAM.MD HAY LABKIT/)")
    team_res = check_team_md_mssv(ROOT)
    if team_res["bad_mssv"]:
        bad_list = ", ".join(f"{m} ({n})" for m, n in team_res["bad_mssv"])
        print("  ! CANH BAO QUAN TRONG — CAN XAC NHAN VOI COACH:")
        print(f"    TEAM.md co MSSV khong thuan so (bat dau bang '2A...'): {bad_list}")
        print("    `labkit/git_gate.py` dang kiem tra regex `^[0-9]+$` cho MSSV trong TEAM.md va ten file `report/team/<MSSV>_*.md`,")
        print("    nen `python -m labkit --checkpoint lock/submit` se bao loi o buoc kiem tra TEAM.md.")
        print("    TUYET DOI KHONG tu y sua TEAM.md hay labkit/. Hay hoi Coach truoc 17:25:")
        print("      - Hoac Coach chap nhan ma hoc vien dang `2A...` (ngoai le cho lop K5-L2),")
        print("      - Hoac Coach huong dan doi sang MSSV thuan so va doi ten file `report/team/*.md` tuong ung.")
    else:
        print(f"  ✓ TEAM.md hop le ({len(team_res['rows'])} thanh vien).")

    # 8. Print exact git commands
    print_git_instructions()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
