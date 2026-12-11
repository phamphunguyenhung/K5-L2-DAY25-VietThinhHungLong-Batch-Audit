"""Generate local/qc_review.html: interactive Auto-QC -> Human Verification dashboard."""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ASSIGNEE = {
    "lo1": "P3 (Viet)",
    "lo2": "P1 (THung)",
    "lo3": "P1 (THung)",
    "lo4": "P3 (Viet) / P2 (Thinh)",
    "lo5": "P4 (Long)",
    "lo6": "P4 (Long)",
}


def main():
    qc_path = ROOT / "ket-qua" / "qc.csv"
    sug_path = ROOT / "local" / "qc_suggestions.csv"
    out_path = ROOT / "local" / "qc_review.html"

    with qc_path.open(newline="", encoding="utf-8-sig") as f:
        qc_rows = list(csv.DictReader(f))
    with sug_path.open(newline="", encoding="utf-8-sig") as f:
        sug_map = {(r["lot"], r["frame"], r["box_id"]): r for r in csv.DictReader(f)}

    items = []
    for idx, r in enumerate(qc_rows):
        key = (r["lot"], r["frame"], r["box_id"])
        s = sug_map.get(key, {})
        items.append({
            "idx": idx,
            "lot": r["lot"],
            "frame": r["frame"],
            "box_id": r["box_id"],
            "class": r["class"],
            "lot_sha256": r["lot_sha256"],
            "reviewer": r["reviewer"],
            "code": r["code"],
            "level": r["level"],
            "note": r["note"],
            "assignee": ASSIGNEE.get(r["lot"], ""),
            "pp_id": s.get("pp_id", ""),
            "suggested_code": s.get("suggested_code", ""),
            "suggested_level": s.get("suggested_level", ""),
            "confidence": s.get("confidence", ""),
            "evidence": s.get("evidence", ""),
            "review_required": s.get("review_required", "Y"),
        })

    data_json = json.dumps(items, ensure_ascii=False)
    html = f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Day 25 · Auto-QC → Human Verification Dashboard</title>
<style>
  :root {{ --bg:#f8fafc; --card:#ffffff; --border:#cbd5e1; --text:#0f172a; --muted:#475569; --accent:#1d4ed8; --ok:#15803d; --warn:#b45309; --bad:#b91c1c; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif; background:var(--bg); color:var(--text); font-size:14px; }}
  .wrap {{ width:100%; padding:16px 24px; }}
  .header {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; background:var(--card); border:1px solid var(--border); border-radius:8px; padding:14px 18px; margin-bottom:14px; }}
  .title {{ font-size:20px; font-weight:800; margin:0; }}
  .stats {{ display:flex; gap:14px; flex-wrap:wrap; font-weight:600; }}
  .badge {{ padding:4px 10px; border-radius:6px; border:1px solid var(--border); background:#f1f5f9; }}
  .controls {{ display:flex; flex-wrap:wrap; gap:10px; align-items:center; margin-bottom:14px; }}
  select, input, button {{ height:38px; padding:0 12px; border:1px solid var(--border); border-radius:6px; font-size:14px; background:#fff; color:var(--text); }}
  button {{ cursor:pointer; font-weight:600; }}
  button.primary {{ background:var(--accent); color:#fff; border-color:var(--accent); }}
  button.ok {{ background:#dcfce7; color:var(--ok); border-color:#86efac; }}
  button.err {{ background:#fee2e2; color:var(--bad); border-color:#fca5a5; }}
  button.active {{ outline:2px solid var(--accent); }}
  .table-box {{ width:100%; overflow-x:auto; background:var(--card); border:1px solid var(--border); border-radius:8px; }}
  table {{ width:100%; border-collapse:collapse; min-width:1100px; }}
  th, td {{ padding:9px 10px; border-bottom:1px solid #e2e8f0; text-align:left; vertical-align:top; }}
  th {{ background:#f1f5f9; font-weight:700; position:sticky; top:0; }}
  tr.selected {{ background:#eff6ff; }}
  tr.done {{ background:#f0fdf4; }}
  .ev {{ font-size:12px; color:var(--muted); max-width:340px; }}
  .kbd {{ display:inline-block; padding:1px 6px; border:1px solid var(--border); border-radius:4px; background:#f1f5f9; font-family:monospace; font-size:12px; }}
  .btn-group {{ display:flex; flex-wrap:wrap; gap:4px; }}
  .btn-sm {{ height:30px; padding:0 8px; font-size:12px; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="header">
    <div>
      <h1 class="title">Day 25 · Auto-QC → Human Verification (60 mẫu chính thức)</h1>
      <div style="color:var(--muted);margin-top:4px;">
        Mở CVAT tại <code>http://localhost:8080</code> (Tasks 85–90: lo1–lo6), tìm theo <b>frame</b> + <b>pp_id</b>. Phím tắt: <span class="kbd">O</span> OK · <span class="kbd">1..8</span> E1..E8 · <span class="kbd">J/K</span> Dòng sau/trước.
      </div>
    </div>
    <div class="stats">
      <div class="badge" id="prog">Tiến độ: 0/60</div>
      <div class="badge" id="lot-prog"></div>
    </div>
  </div>

  <div class="controls">
    <select id="filter-lot"><option value="">Tất cả lô (60)</option></select>
    <select id="filter-status">
      <option value="">Tất cả trạng thái</option>
      <option value="PENDING">Chờ xác nhận</option>
      <option value="DONE">Đã xác nhận</option>
    </select>
    <input id="reviewer-input" placeholder="Mã vai (vd: P1, P3, P4)" value="" style="width:180px;">
    <button class="primary" onclick="exportCSV()">Xuất ket-qua/qc.csv</button>
  </div>

  <div class="table-box">
    <table>
      <thead>
        <tr>
          <th>#</th><th>Lô / Phụ trách</th><th>Frame · Box · pp_id</th><th>Class</th>
          <th>Auto-QC Đề xuất (Tham khảo)</th><th>Số liệu hình học</th>
          <th>Xác nhận người kiểm</th><th>Mức & Ghi chú</th>
        </tr>
      </thead>
      <tbody id="tbody"></tbody>
    </table>
  </div>
</div>

<script>
const ROWS = {data_json};
let selectedIdx = 0;

function init() {{
  const lots = [...new Set(ROWS.map(r => r.lot))];
  const fl = document.getElementById('filter-lot');
  lots.forEach(l => {{
    const o = document.createElement('option');
    o.value = l; o.textContent = l + ' (' + ROWS.filter(r => r.lot === l).length + ')';
    fl.appendChild(o);
  }});
  fl.onchange = render;
  document.getElementById('filter-status').onchange = render;
  render();
}}

function isDone(r) {{
  return Boolean(r.reviewer && (r.code === 'OK' || (r.code && r.level)));
}}

function setVerdict(idx, code) {{
  const r = ROWS[idx];
  const rev = document.getElementById('reviewer-input').value.trim() || r.reviewer || r.assignee.split(' ')[0];
  r.reviewer = rev;
  r.code = code;
  if (code === 'OK') {{
    r.level = '';
  }} else if (!r.level) {{
    r.level = r.suggested_level || 'chinh';
  }}
  render();
}}

function setLevel(idx, lvl) {{
  ROWS[idx].level = lvl;
  render();
}}

function setNote(idx, val) {{
  ROWS[idx].note = val;
}}

function render() {{
  const lotF = document.getElementById('filter-lot').value;
  const stF = document.getElementById('filter-status').value;
  const tbody = document.getElementById('tbody');
  tbody.innerHTML = '';

  const doneTotal = ROWS.filter(isDone).length;
  document.getElementById('prog').textContent = `Tiến độ: ${{doneTotal}}/${{ROWS.length}}`;
  const byLot = ['lo1','lo2','lo3','lo4','lo5','lo6'].map(l => `${{l}}:${{ROWS.filter(r=>r.lot===l && isDone(r)).length}}/${{ROWS.filter(r=>r.lot===l).length}}`).join(' · ');
  document.getElementById('lot-prog').textContent = byLot;

  ROWS.forEach((r, i) => {{
    if (lotF && r.lot !== lotF) return;
    if (stF === 'PENDING' && isDone(r)) return;
    if (stF === 'DONE' && !isDone(r)) return;

    const tr = document.createElement('tr');
    tr.className = (i === selectedIdx ? 'selected ' : '') + (isDone(r) ? 'done' : '');
    tr.onclick = () => {{ selectedIdx = i; }};

    const codes = ['OK','E1','E2','E3','E4','E5','E6','E7','E8'];
    const btns = codes.map(c => `<button class="btn-sm ${{c==='OK'?'ok':'err'}} ${{r.code===c?'active':''}}" onclick="event.stopPropagation();setVerdict(${{i}},'${{c}}')">${{c}}</button>`).join('');
    const lvls = r.code && r.code !== 'OK' ? ['nhe','chinh','nang'].map(l => `<button class="btn-sm ${{r.level===l?'active':''}}" onclick="event.stopPropagation();setLevel(${{i}},'${{l}}')">${{l}}</button>`).join('') : '';

    tr.innerHTML = `
      <td>${{i+1}}</td>
      <td><b>${{r.lot}}</b><br><span style="color:var(--muted);font-size:12px;">${{r.assignee}}</span></td>
      <td><code>${{r.frame}}</code> · <b>${{r.box_id}}</b><br><span style="color:var(--accent);font-size:12px;">pp_id=${{r.pp_id}}</span></td>
      <td>${{r.class}}</td>
      <td><b>${{r.suggested_code}}</b> ${{r.suggested_level}}<br><span style="font-size:12px;color:var(--muted);">conf=${{r.confidence}}</span></td>
      <td class="ev">${{r.evidence}}</td>
      <td><div class="btn-group">${{btns}}</div><div style="font-size:12px;margin-top:4px;">Reviewer: <b>${{r.reviewer || '-'}}</b></div></td>
      <td><div class="btn-group">${{lvls}}</div><input style="height:30px;margin-top:4px;width:180px;font-size:12px;" value="${{(r.note||'').replace(/"/g,'&quot;')}}" onchange="setNote(${{i}},this.value)" placeholder="Ghi chú..."></td>
    `;
    tbody.appendChild(tr);
  }});
}}

function csvCell(v) {{
  const s = String(v ?? '');
  return /[",\\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
}}

function exportCSV() {{
  const hdr = ['lot','frame','box_id','class','lot_sha256','reviewer','code','level','note'];
  const lines = [hdr.join(',')];
  ROWS.forEach(r => lines.push(hdr.map(k => csvCell(r[k])).join(',')));
  const blob = new Blob([lines.join('\\n') + '\\n'], {{type:'text/csv;charset=utf-8;'}});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'qc.csv';
  a.click();
}}

document.addEventListener('keydown', e => {{
  if (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT') return;
  if (e.key === 'j' || e.key === 'ArrowDown') {{ selectedIdx = Math.min(ROWS.length - 1, selectedIdx + 1); render(); }}
  else if (e.key === 'k' || e.key === 'ArrowUp') {{ selectedIdx = Math.max(0, selectedIdx - 1); render(); }}
  else if (e.key.toLowerCase() === 'o') setVerdict(selectedIdx, 'OK');
  else if (/^[1-8]$/.test(e.key)) setVerdict(selectedIdx, 'E' + e.key);
}});

init();
</script>
</body>
</html>"""
    out_path.write_text(html, encoding="utf-8")
    print(f"Generated {out_path} ({len(items)} rows)")


if __name__ == "__main__":
    main()
