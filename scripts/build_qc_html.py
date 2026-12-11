"""Build a local, numbers-only QC page: order of review, suggestions, and a form that exports qc.csv rows.

No camera image, BEV image or LiDAR is read or written. The page only shows box numbers and suggestions.
Reviewers open the box in CVAT on their own machine and type OK or E1–E8 here.

    python scripts/build_qc_html.py --out local/qc_review.html
"""

import argparse
import csv
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load():
    assist = list(csv.DictReader(open(ROOT / "ket-qua" / "qc_assist.csv", encoding="utf-8")))
    pre = {(r["lot"], r["frame"], r["box_id"]): r
           for r in csv.DictReader(open(ROOT / "local" / "qc_precheck.csv", encoding="utf-8"))}
    qc = {(r["lot"], r["frame"], r["box_id"]): r
          for r in csv.DictReader(open(ROOT / "ket-qua" / "qc.csv", encoding="utf-8"))}
    rows = []
    for a in assist:
        k = (a["lot"], a["frame"], a["box_id"])
        p = pre[k]
        rows.append({
            "lot": a["lot"], "frame": a["frame"], "box_id": a["box_id"], "class": a["class"],
            "suggestion": a["auto_suggestion"], "reason": a["reason"],
            "second_opinion": a.get("second_opinion", ""),
            "points": p["n_points_in_box"], "base_m": p["base_m"],
            "size": f"{p['length_m']} × {p['width_m']} × {p['height_m']} m",
            "pp_score": p["pp_score"] or "—", "lot_sha256": qc[k]["lot_sha256"],
        })
    rows.sort(key=lambda r: (r["suggestion"] != "xem kỹ", r["lot"], r["frame"], r["box_id"]))
    return rows


PAGE = """<!DOCTYPE html>
<html lang="vi"><head><meta charset="utf-8"><title>QC · số liệu</title>
<style>
body{font-family:system-ui,sans-serif;background:#fff;color:#111;margin:24px}
h1{font-size:20px;margin:0 0 8px} .note{background:#f4f6fa;border:1px solid #d8dee9;padding:10px;border-radius:6px;margin-bottom:12px}
table{border-collapse:collapse;width:100%;font-size:13px} th,td{border:1px solid #ccd3df;padding:5px 7px;text-align:left}
th{background:#eef2f8} tr.kys td:first-child{border-left:4px solid #b54708} tr.nhanh td:first-child{border-left:4px solid #2f8f5b}
input[type=text]{width:80px} select{font-size:13px} button{font-size:14px;padding:6px 12px;margin-top:10px}
.muted{color:#555}
</style></head><body>
<h1>QC · số liệu 60 box (chỉ số, không có ảnh)</h1>
<div class="note">
<b>Đây là số liệu và thứ tự xem, không phải kết quả QC.</b> Mở đúng box trong CVAT trên máy bạn (task <code>D25-VIETTHINHHUNGLONG-lo&lt;n&gt;</code>, tìm theo <code>frame</code> và <code>box_id</code>), xem LiDAR và ảnh, rồi chọn <b>OK</b> hoặc mã lỗi.<br>
Điền mã vai (ví dụ <code>Viet</code>), bấm <b>Xuất CSV</b> và gửi file cho NHung. Trang không gửi dữ liệu đi đâu.
</div>
<label>Mã vai người kiểm: <input type="text" id="who" placeholder="Viet / THung / Long"></label>
<table><thead><tr>
<th>Thứ tự</th><th>Lô</th><th>Frame</th><th>box_id</th><th>Lớp</th><th>Điểm LiDAR</th><th>Kích thước (D×R×C)</th><th>Điểm model</th><th>Đề xuất tự động</th><th>Subagent</th><th>Lý do</th><th>Kết quả (OK/E1–E8)</th><th>Mức độ</th><th>Ghi chú</th>
</tr></thead><tbody id="rows"></tbody></table>
<button onclick="exportCsv()">Xuất CSV</button>
<script>
const ROWS = __ROWS__;
const tbody = document.getElementById('rows');
const CODES = ['', 'OK', 'E1', 'E2', 'E3', 'E4', 'E5', 'E6', 'E7', 'E8'];
const LEVELS = ['', 'nang', 'chinh', 'nhe'];
ROWS.forEach((r, i) => {
  const tr = document.createElement('tr');
  tr.className = r.suggestion === 'xem kỹ' ? 'kys' : 'nhanh';
  const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  tr.innerHTML = `<td>${i + 1}</td><td>${esc(r.lot)}</td><td>${esc(r.frame)}</td><td>${esc(r.box_id)}</td>
    <td>${esc(r.class)}</td><td>${esc(r.points)}</td><td>${esc(r.size)}</td><td>${esc(r.pp_score)}</td>
    <td>${esc(r.suggestion)}</td><td>${esc(r.second_opinion)}</td><td class="muted">${esc(r.reason)}</td>
    <td><select data-i="${i}" data-f="code">${CODES.map(c => `<option>${c}</option>`).join('')}</select></td>
    <td><select data-i="${i}" data-f="level">${LEVELS.map(c => `<option>${c}</option>`).join('')}</select></td>
    <td><input type="text" data-i="${i}" data-f="note"></td>`;
  tbody.appendChild(tr);
});
function exportCsv() {
  const who = document.getElementById('who').value.trim();
  if (!who) { alert('Điền mã vai trước khi xuất.'); return; }
  const val = (i, f) => { const el = document.querySelector(`[data-i="${i}"][data-f="${f}"]`); return el ? el.value : ''; };
  const head = ['lot','frame','box_id','class','lot_sha256','reviewer','code','level','note'];
  const lines = [head.join(',')];
  ROWS.forEach((r, i) => {
    const code = val(i, 'code');
    if (!code) return;
    const cells = [r.lot, r.frame, r.box_id, r.class, r.lot_sha256, who, code, code === 'OK' ? '' : val(i, 'level'), val(i, 'note')];
    lines.push(cells.map(c => `"${String(c).replace(/"/g, '""')}"`).join(','));
  });
  const blob = new Blob(['\\ufeff' + lines.join('\\n') + '\\n'], {type: 'text/csv;charset=utf-8'});
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `qc_${who}.csv`; a.click();
}
</script></body></html>
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / "local" / "qc_review.html")
    args = parser.parse_args()
    rows = load()
    payload = json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(PAGE.replace("__ROWS__", payload), encoding="utf-8")
    print(f"{len(rows)} box -> {args.out}")


if __name__ == "__main__":
    main()
