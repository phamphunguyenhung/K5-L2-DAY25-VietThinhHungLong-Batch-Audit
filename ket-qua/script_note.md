# Ghi chú script · VietThinhHungLong

Chạy bản gốc: `python src/batch_checks.py data --out ket-qua/batch_report.json --flags ket-qua/flags.csv`
Chạy sau sửa: `python src/batch_checks.py data --fixed ket-qua --out ket-qua/batch_report_sau_sua.json`
Kiểm tra hình học mở rộng (1.060 box trong bán kính 50 m): `python scripts/deep_audit.py`

Kết quả bản gốc trên 6 lô: **516 cờ box**, các lô bị script gắn cờ: `lo1 (L-Z, L-SIZE)`, `lo2 (L-SIZE)`, `lo3 (L-Z)`, `lo4 (L-Z, L-SIZE)`, `lo5 (L-SIZE)`, `lo6 (L-Z, L-SIZE)`. Sau khi kiểm định chéo bằng mặt đất cục bộ (`ground_z`), độ bao phủ cụm điểm LiDAR (`coverage`) và mở 18 box xác minh, nhóm xác định chỉ có **2 lô lỗi cả lô thật sự** là **`lo4` (`L-SIZE`)** và **`lo6` (`L-Z`)**.

## 1. Quy tắc cả lô bắt được gì, với ngưỡng nào

- **L-Z (`batch_rule_base`):** so trung vị đáy box `z − h/2` theo lớp với mốc cố định `REF_BASE`, ngưỡng lệch `> 0,25 m` (khớp `audit_plan.md`).
  - Bắt trúng **`lo6`**: Car `-1,230 m` (lệch `+0,510 m`, `n=128`), Cyclist `-0,890 m` (`+0,670 m`, `n=59`), Pedestrian `-0,852 m` (`+0,608 m`, `n=5`). Đối chiếu mặt đất cục bộ LiDAR xác nhận lệch thật `+0,518 m` (Car) và `+0,555 m` (Cyclist), lặp đều trên cả 6/6 frame (`+0,47` đến `+0,63 m`).
- **L-SIZE (`batch_rule_size`):** tỉ lệ box nằm trong Bảng 4.3 `< 0,60` (lớp `n ≥ 5`, khớp `audit_plan.md`).
  - Bắt trúng **`lo4` Car**: **`0/135` (`0,00`)** nằm trong Bảng 4.3; trung vị `3,540 × 1,486 × 1,274 m` (nhỏ hơn `~0,85×` các lô khác), độ bao phủ điểm LiDAR chỉ `0,336`. Sau khi nhân `1,1764706`, tỉ lệ trong bảng tăng lên `87/135 (0,644)` và độ bao phủ tăng lên `0,895`.
- **L-YAW (`batch_rule_yaw`):** tỉ lệ Cyclist lệch yaw `> 135°` so với Car gần nhất trong 8 m (`n ≥ 5`, ngưỡng `≥ 0,50`). Không lô nào vượt ngưỡng (`0,00` đến `0,41`).
- **L-XY (`batch_rule_xy`):** trung vị độ lệch XY giữa tâm box và trung vị điểm LiDAR (`n ≥ 10`, `≥ 20` điểm, ngưỡng `> 0,30 m`). Không lô nào bị gắn cờ trên các lớp đủ mẫu.

## 2. Cảnh báo nhầm đã thấy và nguyên nhân

- **Cảnh báo nhầm `L-Z` do dùng mốc tĩnh `REF_BASE` thay vì mặt đất cục bộ `ground_z`:**
  - **`lo1`**: bị gắn cờ `L-Z` ở Cyclist (`-1,183 m`) và Pedestrian (`-1,140 m`), nhưng độ lệch so với `ground_z` cục bộ chỉ là `+0,209 m` (Cyclist) và `+0,125 m` (Pedestrian); Car là `+0,068 m` (`n=141`). Nguyên nhân do địa hình dốc/nền đường cao hơn `-1,74 m`.
  - **`lo3`**: bị gắn cờ `L-Z` chỉ vì 7 Pedestrian có `median_base = -1,730 m` (so với `-1,46 m`), nhưng lệch so với `ground_z` cục bộ chỉ là **`+0,005 m`**.
  - **`lo4`**: Cyclist bị gắn cờ `L-Z` (`-1,139 m`), nhưng lệch `ground_z` chỉ là `+0,213 m`, Car là `+0,091 m`.
- **Cảnh báo nhầm `L-SIZE` quanh ngưỡng `0,60` của Bảng 4.3:**
  - **`lo1` (`in_table_car = 0,57`)**, **`lo2` (`0,51`)**, **`lo6_fixed` (`0,53`)**: đều có trung vị kích thước Car `3,99–4,39 × 1,72–1,83 × 1,50–1,56 m`, nằm gọn trong Bảng 4.3 (`3,8–5,3 × 1,7–2,1 × 1,4–2,1 m`). Tỉ lệ hơi dưới `0,60` là sai số tự nhiên của model PointPillars ở rìa dưới, khác hẳn `lo4` (`0,00`).
  - **`lo5` Pedestrian (`0,20`, `n=10`)** và **`lo2` Cyclist (`0,53`, `n=30`)**: kích thước trung vị vẫn sát chuẩn (`lo5` Ped dài `0,982 m` hơi nhỉnh hơn `0,90 m`; `lo2` Cyc cao `1,476 m` trong khoảng `1,4–2,0 m`), không phải co/giãn cả lô.
- **Cờ `E2` gần xe (`0–20 m`) và `L-XY` giả:**
  - Do điểm LiDAR chỉ quét một mặt của xe (mặt gần xe thu), trung vị điểm luôn lệch về phía xe thu (`du_local ≈ -0,57 m` đồng nhất ở `lo1, lo2, lo3`), không phải lỗi dịch tâm `L-XY`.

## 3. Script không bắt được gì, và cách bù

- **Box ma (`E6`) còn nhiều điểm tường/hàng rào và box thiếu (`E5`):** `rule_points` chỉ bắt `< 5` điểm; trong QC thực tế (`lo2, lo3, lo5`), nhiều box `E6` có `19–574` điểm (vd `lo3 s03f14 p15` có `574` điểm). Cách bù: dùng `scripts/auto_qc.py` kết hợp kiểm tra trực quan trên CVAT.
- **Sai class (`E4`), thiếu dấu che khuất (`E8`), lệch tâm trên mặt bằng (`E7`):** script cơ bản không phát hiện được `lo3 s03f45 p33` (lệch tâm `0,70 m`, vẫn đủ 46 điểm). Cách bù: mở mẫu QC có đối chiếu camera.
- **Ngưỡng và so sánh chéo:** `src/batch_checks.py` đã khớp ngưỡng `audit_plan.md` (`0,25 m`, `0,60`, `135°`, `0,30 m`), và được bổ sung `scripts/deep_audit.py` để so sánh chéo 6 lô theo MAD, IQR, `ground_z` và độ bao phủ điểm LiDAR.
