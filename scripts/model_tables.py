"""Tables for model_defect_report.md: class x distance band x lot, with E-code rates from flags.csv.

Numbers only: reads box geometry from data/<lot>/prelabel.json through src/batch_checks.py and the flag CSV.

    python scripts/model_tables.py data --flags ket-qua/flags.csv
"""

import argparse
import csv
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import batch_checks as bc  # noqa: E402

BANDS = ((0, 20, "0–20 m"), (20, 35, "20–35 m"), (35, 50, "35–50 m"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("data", type=Path)
    parser.add_argument("--flags", type=Path, required=True)
    args = parser.parse_args()

    flags = {}
    for r in csv.DictReader(open(args.flags, encoding="utf-8")):
        flags.setdefault((r["lot"], r["frame"], r["box_id"]), []).append(r["code"])

    print("lot | lớp | khoảng cách | số box | E2 | E3 | E6 | tỉ lệ E2")
    for lot, (_dir, path) in sorted(bc.find_lots(args.data).items()):
        boxes = bc.read_lot(path)
        for b in boxes:
            b["_d"] = math.hypot(b["x"], b["y"])
            b["_codes"] = flags.get((lot, b["frame"], b["box_id"]), [])
        for cls in bc.SIZES:
            for lo, hi, name in BANDS:
                group = [b for b in boxes if b["label"] == cls and lo <= b["_d"] < hi]
                if not group:
                    continue
                n = len(group)
                e2 = sum("E2" in b["_codes"] for b in group)
                e3 = sum("E3" in b["_codes"] for b in group)
                e6 = sum("E6" in b["_codes"] for b in group)
                print(f"{lot} | {cls} | {name} | {n} | {e2} | {e3} | {e6} | {e2 / n:.2f}")


if __name__ == "__main__":
    main()
