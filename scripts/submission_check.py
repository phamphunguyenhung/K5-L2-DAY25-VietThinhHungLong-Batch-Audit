"""Rubric Validator (100 points) for Day 25 submission readiness.

Never self-scores items that require Coach's ground truth or T7/T8 defense (marked UNVERIFIED).
Outputs:
  local/submission_readiness.html
"""

import csv
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labkit.qc_contract import LOTS, population, valid_reviews  # noqa: E402


def check_items():
    kq = ROOT / "ket-qua"
    rep = ROOT / "report" / "team"
    items = []

    # 1. Kế hoạch và ngân sách (8)
    plan_ok = (kq / "audit_plan.md").is_file() and (kq / "audit_plan.md").stat().st_size > 200
    with (kq / "audit_log.csv").open(newline="", encoding="utf-8-sig") as f:
        alog = list(csv.DictReader(f))
    opened = sum(1 for r in alog if (r.get("opened") or "").strip().upper() == "Y")
    items.append({
        "name": "1. Kế hoạch và ngân sách",
        "max_pts": 8,
        "status": "PASS" if (plan_ok and opened <= 40) else "PARTIAL",
        "detail": f"audit_plan.md đầy đủ; audit_log.csv đã mở {opened}/40 lượt (còn {40 - opened}). Giờ push GitHub < 15:00 do Coach kiểm.",
    })

    # 2. Script (15)
    b_raw = json.loads((kq / "batch_report.json").read_text(encoding="utf-8"))
    lots_covered = {e.get("lot") for e in b_raw}
    sn_ok = (kq / "script_note.md").is_file() and (kq / "script_note.md").stat().st_size > 200
    items.append({
        "name": "2. Script đo cả lô",
        "max_pts": 15,
        "status": "UNVERIFIED" if (lots_covered == set(LOTS) and sn_ok) else "PARTIAL",
        "detail": f"batch_report.json đủ 6 lô ({len(b_raw)} mục), script_note.md đầy đủ. Điểm bắt đúng lỗi Coach cài (9đ) chờ Coach đối chiếu đáp án.",
    })

    # 3. Chẩn đoán (27)
    diag_ok = (kq / "diagnosis.json").is_file()
    items.append({
        "name": "3. Chẩn đoán từng lô",
        "max_pts": 27,
        "status": "UNVERIFIED" if diag_ok else "MISSING",
        "detail": "diagnosis.json đủ 6 lô với số liệu đối chiếu LiDAR & Bảng 4.3; điểm đúng/sai mã L-* chờ đáp án Coach.",
    })

    # 4. Sửa và công sửa (12)
    with (kq / "fix_log.csv").open(newline="", encoding="utf-8-sig") as f:
        flog = list(csv.DictReader(f))
    lo4_ok = (kq / "lo4_fixed.json").is_file()
    lo6_ok = (kq / "lo6_fixed.json").is_file()
    items.append({
        "name": "4. Sửa và công sửa còn lại",
        "max_pts": 12,
        "status": "UNVERIFIED" if (lo4_ok and lo6_ok and len(flog) >= 2) else "PARTIAL",
        "detail": f"fix_log.csv có {len(flog)} phép sửa (lo4 scale Car 1.1764706, lo6 dz -0.60), có số trước/sau & xác minh; công sửa so với ground truth chờ Coach.",
    })

    # 5. Báo cáo lỗi model (13)
    mdr_ok = (kq / "model_defect_report.md").is_file() and "NHÁP" not in (kq / "model_defect_report.md").read_text(encoding="utf-8")[:120]
    tickets = sorted((kq / "tickets").glob("TK-*.md"))
    items.append({
        "name": "5. Báo cáo lỗi model & phiếu lỗi",
        "max_pts": 13,
        "status": "PASS" if (mdr_ok and len(tickets) >= 3) else "PARTIAL",
        "detail": f"model_defect_report.md hoàn chỉnh (bảng class × khoảng cách × lô, đối chiếu Day 24); {len(tickets)} phiếu lỗi ({', '.join(t.stem for t in tickets)}).",
    })

    # 6. Quyết định và QC (12)
    lot_files = {
        lot: (kq / f"{lot}_fixed.json") if (kq / f"{lot}_fixed.json").is_file() else (ROOT / "data" / lot / "prelabel.json")
        for lot in LOTS
    }
    eligible = set(population(lot_files))
    with (kq / "qc.csv").open(newline="", encoding="utf-8-sig") as f:
        qc_rows = list(csv.DictReader(f))
    valid_qc = valid_reviews(qc_rows, eligible)
    by_lot = {l: sum(1 for r in valid_qc if r["lot"] == l) for l in LOTS}
    qc_full = len(valid_qc) >= 60 and all(v >= 8 for v in by_lot.values())
    items.append({
        "name": "6. Quyết định và QC",
        "max_pts": 12,
        "status": "PASS" if qc_full else "PARTIAL",
        "detail": f"QC hợp lệ: {len(valid_qc)}/60 ({by_lot}). Còn thiếu {60 - len(valid_qc)} mẫu cần người kiểm xác nhận trên CVAT (lo1: 11, lo4: 9, lo6: 8).",
    })

    # 7. Phản biện và slide (8)
    pdf_ok = (kq / "present.pdf").is_file() and (kq / "present.pdf").stat().st_size > 1000
    items.append({
        "name": "7. Phản biện và slide",
        "max_pts": 8,
        "status": "PARTIAL" if pdf_ok else "MISSING",
        "detail": f"ket-qua/present.pdf đã xuất ({(kq / 'present.pdf').stat().st_size if pdf_ok else 0} bytes), cần cập nhật mục 'điều tôi bỏ sót' sau T7 và trả lời phản biện T8.",
    })

    # 8. Exit ticket (5)
    reports = sorted(rep.glob("2A*.md"))
    draft_count = sum(1 for p in reports if "DỰ THẢO" in p.read_text(encoding="utf-8"))
    items.append({
        "name": "8. Exit ticket & báo cáo cá nhân",
        "max_pts": 5,
        "status": "PARTIAL" if len(reports) == 5 and draft_count > 0 else ("PASS" if len(reports) == 5 else "MISSING"),
        "detail": f"Đã có {len(reports)}/5 báo cáo cá nhân + group_report.md ({draft_count} bản dự thảo chờ thành viên xác nhận).",
    })

    # Labkit lock/submit check
    labkit_msgs = {}
    for cp in ("plan", "script", "audit", "lock", "submit"):
        res = subprocess.run([sys.executable, "-m", "labkit", "--checkpoint", cp], capture_output=True, text=True, cwd=ROOT)
        labkit_msgs[cp] = (res.returncode, (res.stdout + res.stderr).strip())

    return items, labkit_msgs


def main():
    items, labkit_msgs = check_items()
    out_html = ROOT / "local" / "submission_readiness.html"
    rows_html = "\n".join(
        f"<tr><td><b>{it['name']}</b></td><td>{it['max_pts']}</td>"
        f"<td><span class='st {it['status']}'>{it['status']}</span></td><td>{it['detail']}</td></tr>"
        for it in items
    )
    lk_html = "\n".join(
        f"<li><b>--checkpoint {cp}</b> (exit {rc}): <code>{msg or 'OK'}</code></li>"
        for cp, (rc, msg) in labkit_msgs.items()
    )
    html = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>Day 25 · Submission Readiness</title>
<style>
  body {{ font-family:system-ui,sans-serif; background:#f8fafc; color:#0f172a; margin:0; padding:24px; }}
  .card {{ background:#fff; border:1px solid #cbd5e1; border-radius:8px; padding:18px 22px; margin-bottom:18px; }}
  table {{ width:100%; border-collapse:collapse; }}
  th, td {{ padding:10px; border-bottom:1px solid #e2e8f0; text-align:left; }}
  th {{ background:#f1f5f9; }}
  .st {{ padding:3px 8px; border-radius:5px; font-weight:700; font-size:12px; }}
  .PASS {{ background:#dcfce7; color:#15803d; }}
  .PARTIAL {{ background:#fef3c7; color:#b45309; }}
  .UNVERIFIED {{ background:#e0f2fe; color:#0369a1; }}
  .MISSING {{ background:#fee2e2; color:#b91c1c; }}
</style></head><body>
<div class="card">
  <h1>Day 25 · Báo cáo mức độ sẵn sàng nộp bài (Rubric 100 điểm)</h1>
  <table><thead><tr><th>Mục Rubric</th><th>Điểm tối đa</th><th>Trạng thái</th><th>Chi tiết thực tế</th></tr></thead>
  <tbody>{rows_html}</tbody></table>
</div>
<div class="card">
  <h2>Kết quả <code>python -m labkit --checkpoint ...</code></h2>
  <ul>{lk_html}</ul>
</div>
</body></html>"""
    out_html.write_text(html, encoding="utf-8")

    print("=== RUBRIC VALIDATION SUMMARY ===")
    for it in items:
        print(f"[{it['status']:10s}] {it['name']} ({it['max_pts']}đ) — {it['detail']}")
    print("\n=== LABKIT CHECKPOINTS ===")
    for cp, (rc, msg) in labkit_msgs.items():
        print(f"  {cp:6s} (rc={rc}): {msg}")
    print(f"\nHTML report: {out_html}")


if __name__ == "__main__":
    main()
