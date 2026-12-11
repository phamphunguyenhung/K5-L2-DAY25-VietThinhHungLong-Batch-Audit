"""QC assistant: turn the 60 QC boxes into a review order. It never fills reviewer, code or level.

Only numbers leave the data folder: box size, height, base, LiDAR point count, model score and the
rule codes from src/batch_checks.py. No camera image, BEV image or raw LiDAR is read or written here.

    python scripts/qc_assist.py precheck data --qc ket-qua/qc.csv --out local/qc_precheck.csv
    python scripts/qc_assist.py rank local/qc_precheck.csv --out ket-qua/qc_assist.csv

`auto_suggestion` is a hint for the human reviewer. Final codes are typed by the reviewer on CVAT.
"""

import argparse
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import batch_checks as bc  # noqa: E402

MIN_POINTS = 10


def precheck(data_dir, qc_csv, out):
    rows = list(csv.DictReader(open(qc_csv, encoding="utf-8")))
    lots = bc.find_lots(data_dir)
    result = []
    for lot_name in sorted({r["lot"] for r in rows}):
        lot_dir, path = lots[lot_name]
        boxes = bc.read_lot(path)
        ctx = bc.LotContext(lot_dir, boxes)
        for r in (x for x in rows if x["lot"] == lot_name):
            box = next(b for b in boxes if b["frame"] == r["frame"] and b["box_id"] == r["box_id"])
            codes = bc.rule_base(box, ctx) + bc.rule_size(box, ctx) + bc.rule_points(box, ctx)
            result.append({
                "lot": lot_name, "frame": r["frame"], "box_id": r["box_id"], "class": r["class"],
                "auto_codes": " ".join(codes) or "none",
                "n_points_in_box": len(ctx.points_in(box)),
                "base_m": round(bc.base(box), 2),
                "length_m": round(box["l"], 2), "width_m": round(box["w"], 2), "height_m": round(box["h"], 2),
                "pp_score": box["score"] if box["score"] is not None else "",
            })
    write_csv(out, result)
    print(f"{len(result)} box -> {out}; có mã tự động: {sum(r['auto_codes'] != 'none' for r in result)}")


def rank(pre_csv, out):
    rows = list(csv.DictReader(open(pre_csv, encoding="utf-8")))
    result = []
    for r in rows:
        reasons = []
        if r["auto_codes"] != "none":
            reasons.append(f"mã tự động {r['auto_codes']}")
        if int(r["n_points_in_box"]) < MIN_POINTS:
            reasons.append(f"ít điểm LiDAR ({r['n_points_in_box']})")
        priority = "xem kỹ" if reasons else "xem nhanh"
        result.append({
            "lot": r["lot"], "frame": r["frame"], "box_id": r["box_id"], "class": r["class"],
            "auto_suggestion": priority, "reason": "; ".join(reasons) or "không có dấu hiệu tự động",
            "source": "rule-based, numbers only (src/batch_checks.py)",
        })
    result.sort(key=lambda r: (r["auto_suggestion"] != "xem kỹ", r["lot"], r["frame"], r["box_id"]))
    write_csv(out, result)
    print(f"xem kỹ: {sum(r['auto_suggestion'] == 'xem kỹ' for r in result)}, "
          f"xem nhanh: {sum(r['auto_suggestion'] == 'xem nhanh' for r in result)} -> {out}")


def write_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("precheck")
    p.add_argument("data", type=Path)
    p.add_argument("--qc", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    r = sub.add_parser("rank")
    r.add_argument("pre", type=Path)
    r.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.cmd == "precheck":
        precheck(args.data, args.qc, args.out)
    else:
        rank(args.pre, args.out)


if __name__ == "__main__":
    main()
