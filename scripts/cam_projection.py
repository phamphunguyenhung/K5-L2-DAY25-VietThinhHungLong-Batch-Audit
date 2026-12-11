"""Verify LiDAR-to-Camera calibration and project 3D boxes onto the best camera for QC samples.

Outputs:
  local/qc_cam_proj.json
"""

import csv
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
LOTS = tuple(f"lo{i}" for i in range(1, 7))


def box_corners_3d(x, y, z, l, w, h, yaw):
    hl, hw, hh = l / 2.0, w / 2.0, h / 2.0
    # 8 corners in box local frame
    xs = np.array([hl, hl, -hl, -hl, hl, hl, -hl, -hl])
    ys = np.array([hw, -hw, -hw, hw, hw, -hw, -hw, hw])
    zs = np.array([-hh, -hh, -hh, -hh, hh, hh, hh, hh])
    c, s = math.cos(yaw), math.sin(yaw)
    xw = c * xs - s * ys + x
    yw = s * xs + c * ys + y
    zw = zs + z
    return np.vstack([xw, yw, zw, np.ones(8)])  # 4x8


def project_points(pts_4xN, cam_to_velo, cam_intrinsic):
    velo_to_cam = np.linalg.inv(np.array(cam_to_velo, dtype=float))
    K = np.array(cam_intrinsic, dtype=float)
    pts_cam = velo_to_cam @ pts_4xN  # 4xN
    z_cam = pts_cam[2, :]
    if np.any(z_cam <= 0.3):
        return None, z_cam
    uvw = K @ pts_cam[:3, :]
    u = uvw[0, :] / uvw[2, :]
    v = uvw[1, :] / uvw[2, :]
    return np.vstack([u, v]).T, z_cam


def main():
    data_dir = ROOT / "data"
    fixed_dir = ROOT / "ket-qua"
    qc_path = fixed_dir / "qc.csv"

    with qc_path.open(newline="", encoding="utf-8-sig") as f:
        qc_rows = list(csv.DictReader(f))

    # Load calibs and boxes per lot
    lot_calibs = {}
    lot_boxes = {}
    for lot in LOTS:
        lot_calibs[lot] = json.loads((data_dir / lot / "calib.json").read_text(encoding="utf-8"))
        fp = fixed_dir / f"{lot}_fixed.json"
        p = fp if fp.is_file() else (data_dir / lot / "prelabel.json")
        doc = json.loads(p.read_text(encoding="utf-8"))
        lot_boxes[lot] = {}
        for frame, items in doc["frames"].items():
            for n, raw in enumerate(items, 1):
                lot_boxes[lot][(frame, f"p{n}")] = raw

    out = {}
    verified_count = 0
    for r in qc_rows:
        lot, frame, box_id = r["lot"], r["frame"], r["box_id"]
        seq = frame[:3]  # e.g., s04 from s04f00
        cal_seq = lot_calibs[lot].get(seq)
        raw = lot_boxes[lot].get((frame, box_id))
        key = f"{lot}_{frame}_{box_id}"
        if not cal_seq or not raw:
            out[key] = {"best_cam": "cam01", "projection_verified": False, "valid_cams": []}
            continue

        W, H = cal_seq["meta_info"]["image_size"]
        x, y, z = float(raw["x"]), float(raw["y"]), float(raw["z"])
        l, w, h = float(raw["length"]), float(raw["width"]), float(raw["height"])
        yaw = float(raw["yaw"])

        center_4 = np.array([[x], [y], [z], [1.0]])
        corners_4 = box_corners_3d(x, y, z, l, w, h, yaw)

        candidates = []
        for cam_name, cam_cal in sorted(cal_seq["calib"].items()):
            uv_c, z_c = project_points(center_4, cam_cal["cam_to_velo"], cam_cal["cam_intrinsic"])
            if uv_c is None:
                continue
            cu, cv = float(uv_c[0, 0]), float(uv_c[0, 1])
            if not (0 <= cu < W and 0 <= cv < H):
                continue
            margin = min(cu, W - cu, cv, H - cv)
            uv_8, z_8 = project_points(corners_4, cam_cal["cam_to_velo"], cam_cal["cam_intrinsic"])
            proj_ok = False
            bbox_2d = None
            corners_2d = None
            if uv_8 is not None and np.all(np.isfinite(uv_8)):
                x1, y1 = float(np.min(uv_8[:, 0])), float(np.min(uv_8[:, 1]))
                x2, y2 = float(np.max(uv_8[:, 0])), float(np.max(uv_8[:, 1]))
                bw, bh = x2 - x1, y2 - y1
                # Sanity check: reasonable 2D box dimensions and overlaps image
                if 8 < bw < W * 1.5 and 8 < bh < H * 1.5 and x2 > 0 and x1 < W and y2 > 0 and y1 < H:
                    proj_ok = True
                    bbox_2d = [round(x1, 1), round(y1, 1), round(x2, 1), round(y2, 1)]
                    corners_2d = [[round(float(u), 1), round(float(v), 1)] for u, v in uv_8]
            candidates.append({
                "cam": cam_name,
                "margin": round(margin, 1),
                "center_uv": [round(cu, 1), round(cv, 1)],
                "proj_ok": proj_ok,
                "bbox_2d": bbox_2d,
                "corners_2d": corners_2d,
            })

        candidates.sort(key=lambda c: c["margin"], reverse=True)
        # Prefer actual existing camera files (cam01, cam03, cam05, cam06, cam07, cam08, cam09)
        cam_dir = data_dir / lot / "cameras" / frame
        candidates = [c for c in candidates if (cam_dir / f"{c['cam']}.jpg").is_file()]
        if candidates:
            best = candidates[0]
            if best["proj_ok"]:
                verified_count += 1
            out[key] = {
                "best_cam": best["cam"],
                "image_size": [W, H],
                "projection_verified": best["proj_ok"],
                "center_uv": best["center_uv"],
                "bbox_2d": best["bbox_2d"],
                "corners_2d": best["corners_2d"],
                "valid_cams": [c["cam"] for c in candidates],
            }
        else:
            avail = sorted(p.stem for p in cam_dir.glob("cam*.jpg")) if cam_dir.is_dir() else ["cam01"]
            out[key] = {
                "best_cam": avail[0] if avail else "cam01",
                "image_size": [W, H],
                "projection_verified": False,
                "valid_cams": [],
            }

    out_path = ROOT / "local" / "qc_cam_proj.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Camera projections computed for {len(out)} QC boxes ({verified_count} verified 3D->2D) -> {out_path}")


if __name__ == "__main__":
    main()
