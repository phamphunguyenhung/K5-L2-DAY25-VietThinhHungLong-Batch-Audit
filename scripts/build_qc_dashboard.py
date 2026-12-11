"""Generate local/qc_review_v3.html: QC workspace (BEV + Side + camera overlay), saves via qc_server.py.

Run: python scripts/build_qc_dashboard.py   (then scripts/qc_server.py)
"""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSIGNEE = {"lo1": "P3", "lo2": "P1", "lo3": "P1", "lo4": "P3/P2", "lo5": "P4", "lo6": "P4"}


def frame_index(lot, frame):
    fp = ROOT / "ket-qua" / f"{lot}_fixed.json"
    p = fp if fp.is_file() else ROOT / "data" / lot / "prelabel.json"
    frames = sorted(json.loads(p.read_text(encoding="utf-8"))["frames"])
    return frames.index(frame) if frame in frames else 0


def main():
    with (ROOT / "ket-qua" / "qc.csv").open(newline="", encoding="utf-8-sig") as f:
        qc_rows = list(csv.DictReader(f))
    with (ROOT / "local" / "qc_suggestions.csv").open(newline="", encoding="utf-8-sig") as f:
        sug = {(r["lot"], r["frame"], r["box_id"]): r for r in csv.DictReader(f)}
    proj_path = ROOT / "local" / "qc_cam_proj.json"
    proj = json.loads(proj_path.read_text(encoding="utf-8")) if proj_path.is_file() else {}

    items = []
    for r in qc_rows:
        k = (r["lot"], r["frame"], r["box_id"])
        key = f"{r['lot']}_{r['frame']}_{r['box_id']}"
        s = sug.get(k, {})
        p = proj.get(key, {})
        cams = sorted(c.stem for c in (ROOT / "data" / r["lot"] / "cameras" / r["frame"]).glob("*.jpg"))
        items.append({
            **{c: r[c] for c in ("lot", "frame", "box_id", "class", "reviewer", "code", "level", "note")},
            "assignee": ASSIGNEE.get(r["lot"], ""),
            "frame_idx": frame_index(r["lot"], r["frame"]),
            "pp_id": s.get("pp_id", ""),
            "sug": (s.get("suggested_code", "") + " " + s.get("suggested_level", "")).strip(),
            "evidence": s.get("evidence", ""),
            "bev": f"qc_thumbs_v3/{key}_bev.png",
            "side": f"qc_thumbs_v3/{key}_side.png",
            "best_cam": p.get("best_cam", ""),
            "corners": p.get("corners_2d", []),
            "img_size": p.get("image_size", [1920, 1020]),
            "verified": bool(p.get("projection_verified")),
            "cams": cams,
        })

    html = TEMPLATE.replace("__DATA__", json.dumps(items, ensure_ascii=False))
    out = ROOT / "local" / "qc_review_v3.html"
    out.write_text(html, encoding="utf-8")
    print(f"Generated {out} ({len(items)} rows)")


TEMPLATE = (ROOT / "scripts" / "qc_review_v3.template.html").read_text(encoding="utf-8")

if __name__ == "__main__":
    main()
