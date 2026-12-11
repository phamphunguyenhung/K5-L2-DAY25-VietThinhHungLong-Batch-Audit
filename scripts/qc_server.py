"""Local HTTP server for Day 25 QC Experience V3 (127.0.0.1:8765).

Features:
  - Serves repo static files (local/qc_review_v3.html, local/qc_thumbs_v3/, data/<lot>/cameras/...)
  - GET /api/qc-state: returns 60 QC rows merged with Auto-QC V3 & camera projection metadata
  - POST /api/save-qc: validates and atomically writes human-verified rows to --qc-csv (never touches lot_sha256)
  - GET /api/cvat-info: probes http://localhost:8080/api/tasks (2s timeout) and maps lo1..lo6 to CVAT tasks
"""

import argparse
import csv
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TASKS = {"lo1": 85, "lo2": 86, "lo3": 87, "lo4": 88, "lo5": 89, "lo6": 90}
CSV_LOCK = threading.Lock()


def probe_cvat(cvat_url="http://localhost:8080"):
    tasks = dict(DEFAULT_TASKS)
    online = False
    try:
        req = urllib.request.Request(f"{cvat_url}/api/tasks?page_size=50", headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=2.0) as resp:
            if resp.status == 200:
                online = True
                data = json.loads(resp.read().decode("utf-8"))
                for t in data.get("results", []):
                    name = (t.get("name") or "").lower()
                    for i in range(1, 7):
                        if f"lo{i}" in name:
                            tasks[f"lo{i}"] = t["id"]
    except Exception:
        pass
    return {
        "cvat_online": online,
        "cvat_url": cvat_url,
        "tasks": tasks,
        "lo4_final": (ROOT / "ket-qua" / "lo4_fixed.json").is_file(),
        "lo6_final": (ROOT / "ket-qua" / "lo6_fixed.json").is_file(),
    }


def make_handler(qc_csv_path: Path):
    class QCHandler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(ROOT), **kwargs)

        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def _send_json(self, code, payload):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/" or self.path == "":
                self.send_response(302)
                self.send_header("Location", "/local/qc_review_v3.html")
                self.end_headers()
                return
            if self.path == "/api/cvat-info":
                self._send_json(200, probe_cvat())
                return
            if self.path == "/api/qc-state":
                with CSV_LOCK:
                    with qc_csv_path.open(newline="", encoding="utf-8-sig") as f:
                        rows = list(csv.DictReader(f))
                self._send_json(200, {"qc_csv": str(qc_csv_path.name), "rows": rows})
                return
            super().do_GET()

        def do_POST(self):
            if self.path != "/api/save-qc":
                self._send_json(404, {"error": "Not found"})
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8")
            try:
                payload = json.loads(raw)
                updates = payload.get("rows", [])
                allow_overwrite = bool(payload.get("allow_overwrite", False))
            except Exception as exc:
                self._send_json(400, {"error": str(exc)})
                return

            with CSV_LOCK:
                with qc_csv_path.open(newline="", encoding="utf-8-sig") as f:
                    cur_rows = list(csv.DictReader(f))
                    fields = list(cur_rows[0].keys())
                upd_map = {(u["lot"], u["frame"], u["box_id"]): u for u in updates}
                saved = 0
                skipped = []
                for r in cur_rows:
                    k = (r["lot"], r["frame"], r["box_id"])
                    u = upd_map.get(k)
                    if not u:
                        continue
                    already = bool(r["reviewer"].strip() and (r["code"].strip() == "OK" or (r["code"].strip() and r["level"].strip())))
                    if already and not allow_overwrite:
                        skipped.append(f"{k[1]} {k[2]}: đã có kết quả của {r['reviewer']}")
                        continue
                    rev = (u.get("reviewer") or "").strip()
                    code = (u.get("code") or "").strip().upper()
                    lvl = (u.get("level") or "").strip()
                    note = (u.get("note") or "").strip()
                    if not rev or (code != "OK" and not (code.startswith("E") and lvl in ("nhe", "chinh", "nang"))):
                        skipped.append(f"{k[1]} {k[2]}: thiếu người kiểm/mã/mức độ")
                        continue
                    r["reviewer"] = rev
                    r["code"] = code
                    r["level"] = "" if code == "OK" else lvl
                    r["note"] = note
                    saved += 1

                tmp = qc_csv_path.with_suffix(".tmp")
                with tmp.open("w", newline="", encoding="utf-8") as f:
                    w = csv.DictWriter(f, fieldnames=fields)
                    w.writeheader()
                    w.writerows(cur_rows)
                tmp.replace(qc_csv_path)

            self._send_json(200, {"ok": True, "saved": saved, "skipped": skipped, "requested": len(upd_map)})

        def log_message(self, format, *args):
            pass

    return QCHandler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--qc-csv", type=Path, default=ROOT / "ket-qua" / "qc.csv")
    args = parser.parse_args()

    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(args.qc_csv))
    print(f"QC V3 server running at http://127.0.0.1:{args.port}/local/qc_review_v3.html (target: {args.qc_csv})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
