"""Build ket-qua/slides/team_slides.html (5 slide 16:9) and ket-qua/present.pdf from qc.csv, audit_log.csv, diagnosis.json.

    python scripts/build_slides.py [--no-pdf]
"""

import argparse
import csv
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LOTS = [f"lo{i}" for i in range(1, 7)]
CLR = {"OK": "#15803d", "E6": "#b91c1c", "E2": "#b45309", "Khác": "#64748b"}


def load():
    qc = list(csv.DictReader((ROOT / "ket-qua/qc.csv").open(encoding="utf-8-sig")))
    audit = list(csv.DictReader((ROOT / "ket-qua/audit_log.csv").open(encoding="utf-8-sig")))
    diag = json.loads((ROOT / "ket-qua/diagnosis.json").read_text(encoding="utf-8"))
    return qc, audit, diag


def bar_chart(items, width=620, row=46, title="", legend=True):
    """items: [(label, {cat: n})] -> horizontal stacked bars (inline SVG)."""
    h = row * len(items) + 40
    mx = max(sum(d.values()) for _, d in items) or 1
    scale = (width - 120) / mx
    out = [f'<svg viewBox="0 0 {width} {h}" width="100%" role="img" aria-label="{title}">']
    for i, (lab, d) in enumerate(items):
        y = 10 + i * row
        out.append(f'<text x="0" y="{y + 24}" font-size="20" font-weight="700" fill="#0f172a">{lab}</text>')
        x = 60
        for cat in ("OK", "E6", "E2", "Khác"):
            n = d.get(cat, 0)
            if not n:
                continue
            w = n * scale
            out.append(f'<rect x="{x}" y="{y}" width="{w:.1f}" height="32" fill="{CLR[cat]}"/>')
            out.append(f'<text x="{x + w / 2:.1f}" y="{y + 22}" font-size="18" font-weight="700" text-anchor="middle" fill="#fff">{n}</text>')
            x += w
    if not legend:
        out.append("</svg>")
        return "".join(out).replace(f'viewBox="0 0 {width} {h}"', f'viewBox="0 0 {width} {h - 30}"')
    ly = h - 14
    lx = 60
    for cat in ("OK", "E6", "E2", "Khác"):
        out.append(f'<rect x="{lx}" y="{ly - 12}" width="14" height="14" fill="{CLR[cat]}"/><text x="{lx + 20}" y="{ly}" font-size="16" fill="#334155">{ {"Khác": "Lỗi khác"}.get(cat, cat)}</text>')
        lx += 120
    out.append("</svg>")
    return "".join(out)


def build():
    qc, audit, diag = load()
    done = [r for r in qc if r["reviewer"] and r["code"]]
    per = {l: Counter() for l in LOTS}
    for r in done:
        c = r["code"]
        per[r["lot"]]["OK" if c == "OK" else c if c in ("E6", "E2") else "Khác"] += 1
    opened = Counter(r["lot"] for r in audit if r.get("opened") == "Y")
    total_open = sum(opened.values())
    e6 = Counter(r["lot"] for r in done if r["code"] == "E6")
    verdict = {l: diag["lots"][l]["verdict"] for l in LOTS}
    qc_chart = bar_chart([(l, per[l]) for l in LOTS], title="Kết quả QC theo lô")
    open_chart = bar_chart([(l, {"OK": opened[l]}) for l in LOTS], title="Lượt mở box theo lô", legend=False)

    def s(n, tag, title, body):
        return f'<section class="slide"><div class="tag">Slide {n} / 5 · {tag}</div><h1>{title}</h1>{body}</section>'

    s1 = s(1, "Lô hỏng và số liệu", "2 trong 6 lô hỏng cả lô, 4 lô sạch", """
<div class="two">
 <div class="card"><div class="big">lo4 · L-SIZE</div>
  <p>Car co còn <b>0,85×</b>: <b>0/135</b> Car nằm trong Bảng 4.3, độ bao phủ LiDAR 0,336.</p>
  <p>Sửa: <b>scale 1,1764706</b> giữ đáy.</p>
  <p class="res">Sau sửa: <b>87/135 (64,4%)</b> trong bảng, bao phủ <b>0,895</b>.</p></div>
 <div class="card"><div class="big">lo6 · L-Z</div>
  <p>Đáy box bay cao <b>+0,52 m (Car)</b> và <b>+0,56 m (Cyclist)</b> ở cả 6/6 frame; E2 chiếm <b>77,8%</b>.</p>
  <p>Sửa: <b>dz = −0,60 m</b>.</p>
  <p class="res">Sau sửa: đáy Car lệch <b>−0,08 m</b>, E2 còn <b>43,8%</b>.</p></div>
</div>
<p class="foot">lo1, lo2, lo3, lo5: không có lỗi cả lô (L-NONE), chỉ còn lỗi lẻ ghi ở phiếu TK-004.</p>""")

    rows = "".join(f"<tr><td><b>{l}</b></td><td>{opened[l]}</td></tr>" for l in LOTS)
    s2 = s(2, "Ngân sách đã dùng", f"Mở {total_open} / 40 box, dư {40 - total_open} lượt", f"""
<div class="two">
 <div class="card">{open_chart}<p class="mu">Số box đã mở trên CVAT, theo lô</p></div>
 <div class="card"><ul>
  <li><b>Sàng lọc có chọn lọc:</b> mở 2 box lệch rõ nhất mỗi lô để phân biệt lỗi cả lô với nhiễu.</li>
  <li><b>lo4 và lo6 mở nhiều hơn</b> ({opened['lo4']} và {opened['lo6']} lượt) vì cần xác nhận lỗi cả lô và kiểm lại sau sửa.</li>
  <li>Phần dư <b>{40 - total_open} lượt</b> không tiêu hết vì script đã khoanh vùng đúng hai lô lỗi.</li></ul></div>
</div>""")

    s3 = s(3, "Script cảnh báo đúng và nhầm chỗ nào", "Đúng ở 2 lô lỗi thật, nhầm ở nhiễu địa hình, sót box ma", """
<div class="three">
 <div class="card g"><h2>Cảnh báo ĐÚNG</h2><ul>
  <li><b>lo4</b> L-SIZE: 0/135 Car trong Bảng 4.3.</li>
  <li><b>lo6</b> L-Z: đáy Car lệch −1,23 m, lặp ở mọi khoảng cách.</li></ul></div>
 <div class="card y"><h2>Cảnh báo NHẦM</h2><ul>
  <li><b>lo1, lo3</b> L-Z: nền đường dốc làm ước lượng mặt đất lệch, đáy Car thật chỉ lệch +0,07 m.</li>
  <li>L-SIZE ở lo1, lo2, lo6: chỉ là biến thiên tự nhiên quanh ngưỡng.</li></ul></div>
 <div class="card r"><h2>Script BỎ SÓT</h2><ul>
  <li><b>Box ma E6</b> có 19–574 điểm LiDAR (tường, cây, hàng rào) lọt qua luật &lt; 5 điểm.</li>
  <li><b>Lệch tâm E7</b> 0,70 m vẫn đủ điểm nên không bị cờ.</li></ul></div>
</div>""")

    def rc(l):
        return diag["lots"][l].get("root_cause") or "–"
    dec_rows = (
        f"<tr><td><b>lo1, lo2, lo3, lo5</b></td><td class='v'>Release</td><td>–</td><td>Không lỗi cả lô, lỗi lẻ ghi TK-004</td></tr>"
        f"<tr><td><b>lo4</b></td><td class='v'>{verdict['lo4']}</td><td>{rc('lo4')}</td><td>Đã sửa scale Car. Còn {e6['lo4']}/9 E6 lẻ</td></tr>"
        f"<tr><td><b>lo6</b></td><td class='v'>{verdict['lo6']}</td><td>{rc('lo6')}</td><td>Đã sửa dz. Còn {e6['lo6']}/8 E6 lẻ</td></tr>"
    )
    s4 = s(4, "Quyết định, nguyên nhân gốc và điều tôi bỏ sót", "Cả 6 lô Release, 10 box ma còn lại ở lo4 và lo6", f"""
<div class="two w">
 <div class="card"><table><tr><th>Lô</th><th>Quyết định</th><th>Nguyên nhân gốc</th><th>Bằng chứng</th></tr>{dec_rows}</table></div>
 <div class="card">{qc_chart}<p class="mu">QC thủ công 60 mẫu: OK / E6 box ma / E2 lệch đáy / khác</p></div>
</div>
<div class="card y"><b>Điều tôi bỏ sót:</b> sau khi sửa lỗi cả lô, <b>lo4 còn {e6['lo4']}/9</b> và <b>lo6 còn {e6['lo6']}/8</b> mẫu QC là box ma E6. Nhóm chưa xóa vì xóa đổi hash lô và phải QC lại. Giữ Release vì E6 rải rác trên nhiều frame, không phải lỗi hệ thống.
<span class="mu"> (Đối chiếu đáp án của Coach ở T7: bổ sung vào đây.)</span></div>""")

    s5 = s(5, "Một bài học về việc tin kết quả của model", "Đừng tin mù vào pre-label, cũng đừng tin mù vào script", """
<div class="three">
 <div class="card"><h2>1. Script gần đúng, không hoàn hảo</h2><p>Gần như cả 6 lô bị cờ, nhưng chỉ <b>2 lô</b> hỏng thật. Phải nhìn lại bằng mắt.</p></div>
 <div class="card"><h2>2. Ghép 3 tầng bằng chứng</h2><p>Thống kê cả lô, so sánh chéo 6 lô, rồi xác nhận từng box trên CVAT.</p></div>
 <div class="card"><h2>3. Box ma cần người nhìn</h2><p>Nhiều điểm LiDAR không có nghĩa là có vật: tường, cây và hàng rào cũng tạo điểm.</p></div>
</div>""")

    css = """
@page { size: 1280px 720px; margin: 0; }
* { box-sizing: border-box; }
body { margin:0; font-family:"Segoe UI",system-ui,sans-serif; color:#0f172a; background:#e2e8f0; }
.slide { width:1280px; height:720px; background:#fff; padding:36px 56px; page-break-after:always; overflow:hidden; margin:0 auto 12px; }
.tag { font-size:16px; font-weight:700; color:#1d4ed8; text-transform:uppercase; letter-spacing:.06em; }
h1 { font-size:38px; margin:8px 0 22px; line-height:1.15; }
h2 { font-size:28px; margin:0 0 8px; }
.two { display:grid; grid-template-columns:1fr 1fr; gap:22px; } .two.w { grid-template-columns:1.2fr 1fr; }
.three { display:grid; grid-template-columns:1fr 1fr 1fr; gap:20px; }
.card { background:#f8fafc; border:1px solid #cbd5e1; border-radius:10px; padding:20px 24px; font-size:26px; line-height:1.45; }
.card.y { font-size:22px; }
.card.g { border-color:#86efac; background:#f0fdf4; } .card.y { border-color:#fcd34d; background:#fffbeb; margin-top:16px; } .card.r { border-color:#fca5a5; background:#fef2f2; }
.big { font-size:40px; font-weight:800; color:#1d4ed8; margin-bottom:6px; }
.res { color:#15803d; font-size:28px; } .foot { font-size:26px; color:#334155; margin-top:18px; } .mu { color:#475569; font-size:17px; margin:6px 0 0; }
ul { margin:6px 0; padding-left:22px; } li { margin-bottom:8px; }
table { width:100%; border-collapse:collapse; font-size:20px; } th,td { padding:8px 8px; border-bottom:1px solid #e2e8f0; text-align:left; }
th { background:#f1f5f9; } td.v { color:#15803d; font-weight:800; }
@media print { body { background:#fff; } .slide { margin:0; } }
"""
    html = f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>Day 25 · Nhóm VietThinhHungLong · 5 slide</title><style>{css}</style></head><body>{s1}{s2}{s3}{s4}{s5}</body></html>'
    return html


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-pdf", action="store_true")
    args = ap.parse_args()
    html_path = ROOT / "ket-qua/slides/team_slides.html"
    html_path.write_text(build(), encoding="utf-8")
    print(f"✓ {html_path.relative_to(ROOT)}")
    if args.no_pdf:
        return
    sys.path.insert(0, str(ROOT / "scripts"))
    from finalize_submission import export_pdf, find_msedge
    export_pdf(html_path, ROOT / "ket-qua/present.pdf", find_msedge())


if __name__ == "__main__":
    main()
