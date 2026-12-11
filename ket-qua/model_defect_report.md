# Báo cáo lỗi model · Nhóm VietThinhHungLong

Nguồn số liệu: `scripts/model_tables.py` (1.060 box trong bán kính 50 m), `scripts/deep_audit.py`, `ket-qua/audit_log.csv` (18/40 lượt mở box), `ket-qua/fix_log.csv`, và `ket-qua/qc.csv` (32/60 mẫu QC đã xác nhận trên CVAT ở `lo2`, `lo3`, `lo5`).

## 1. Bảng lớp × khoảng cách × lô (tổng hợp trước sửa và các điểm nổi bật)

| Lô | Lớp | Khoảng cách | Số box | E2 | Tỉ lệ E2 | E3 | E6 (<5đ) | Nhận xét |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| lo1 | Car | 0–20 / 20–35 / 35–50 m | 43 / 60 / 38 | 11 / 24 / 15 | 0,26 / 0,40 / 0,39 | 0 / 1 / 0 | 3 / 7 / 2 | Nền đường dốc; lệch đáy cục bộ Car chỉ +0,07 m |
| lo1 | Cyclist | 0–20 / 20–35 / 35–50 m | 23 / 34 / 12 | 17 / 16 / 2 | 0,74 / 0,47 / 0,17 | 0 / 0 / 0 | 0 / 3 / 1 | Cờ E2 cao ở cự ly gần (cần đối chiếu ground_z) |
| lo2 | Car | 0–20 / 20–35 / 35–50 m | 24 / 18 / 19 | 2 / 4 / 1 | 0,08 / 0,22 / 0,05 | 0 / 0 / 1 | 0 / 0 / 0 | Kích thước Car ổn định (trung vị dài 4,39 m) |
| lo2 | Cyclist | 0–20 / 20–35 / 35–50 m | 8 / 13 / 9 | 1 / 4 / 0 | 0,12 / 0,31 / 0,00 | 0 / 5 / 3 | 0 / 0 / 0 | 8/30 Cyclist ngắn/thấp nhẹ (rìa dưới B4.3) |
| lo3 | Car | 0–20 / 20–35 / 35–50 m | 47 / 42 / 49 | 5 / 9 / 16 | 0,11 / 0,21 / 0,33 | 1 / 0 / 0 | 0 / 3 / 1 | E2 tăng nhẹ theo khoảng cách; E6 rải rác |
| lo4 | Car | 0–20 / 20–35 / 35–50 m | 47 / 49 / 39 | 14 / 13 / 9 | 0,30 / 0,27 / 0,23 | **21 / 16 / 11** | 2 / 3 / 4 | **Lỗi cả lô L-SIZE**: 48/135 E3, 0/135 trong B4.3 |
| lo5 | Car | 0–20 / 20–35 / 35–50 m | 40 / 40 / 43 | 11 / 13 / 12 | 0,28 / 0,33 / 0,28 | 0 / 0 / 0 | 1 / 8 / 1 | 8 box ít điểm ở 20–35 m |
| lo6 | Car | 0–20 / 20–35 / 35–50 m | 51 / 46 / 31 | **43 / 28 / 20** | **0,84 / 0,61 / 0,65** | 0 / 0 / 0 | 2 / 2 / 4 | **Lỗi cả lô L-Z**: 91/128 Car bị E2 ở mọi khoảng cách |
| lo6 | Cyclist | 0–20 / 20–35 / 35–50 m | 18 / 29 / 12 | **18 / 18 / 4** | **1,00 / 0,62 / 0,33** | 0 / 0 / 0 | 0 / 0 / 0 | **Lỗi cả lô L-Z**: 40/59 Cyclist bị E2 |

## 2. Phân tách lỗi cả lô và lỗi lẻ của model

**Lỗi cả lô đã xác nhận và đã sửa:**
1. **`lo6` — `L-Z` (đáy box bay cao +0,52 m đến +0,67 m):** xuất hiện đồng loạt ở cả 6/6 frame và mọi lớp (`Car` 91/128 E2, `Cyclist` 40/59 E2). Đã sửa bằng `dz = -0,60 m` (`ket-qua/lo6_fixed.json`), đưa độ lệch đáy Car về `-0,08 m` và tỉ lệ E2 giảm từ `77,8%` xuống `35,0%`. Xem [TK-001](tickets/TK-001.md).
2. **`lo4` — `L-SIZE` (Car bị co ~0,85×):** `0/135` Car trong Bảng 4.3, trung vị `3,540 × 1,486 × 1,274 m`, độ bao phủ LiDAR chỉ `0,336`. Đã sửa bằng `scale Car 1,1764706` giữ đáy (`ket-qua/lo4_fixed.json`), đưa `87/135 (64,4%)` vào Bảng 4.3 và độ bao phủ lên `0,895`. Xem [TK-002](tickets/TK-002.md).

**Lỗi lẻ của model (xuất hiện trên các lô sạch `lo2`, `lo3`, `lo5` và đã xác nhận qua 32 mẫu QC):**
1. **Box ma (`E6`) có mật độ điểm LiDAR cao giả tạo (`TK-004`):** trong 32 mẫu QC đã kiểm ở `lo2, lo3, lo5`, phát hiện **9 box E6 nặng** (`lo2`: 3/10, `lo3`: 4/11, `lo5`: 2/11), nhiều box có 19–574 điểm (tường, hàng rào, cọc) nên lọt qua luật `< 5` điểm của script.
2. **Lệch đáy cục bộ `E2` ở Cyclist gần xe (`TK-003`):** `lo1` (`17/23 = 0,74`) và `lo6` trước sửa (`18/18 = 1,00`). Cần đối chiếu thêm trên CVAT để tách lỗi thật và nhiễu ước lượng `ground_z` ở vùng rìa xe.
3. **Lệch tâm `E7` và kích thước lẻ `E3`:** ghi nhận `lo3 s03f45 p33` (lệch tâm `0,70 m`), `lo5 s05f19 p9` (Car dài `3,27 m`).

## 3. Đối chiếu với điểm yếu của nhóm ở Day 24

1. **Độ chính xác cờ `E3` và `E2` của script:** Ở Day 24, cờ `E3` có precision chỉ `3,4% (1/29)` và `E2` có precision `16,9%`. Sang Day 25, khi dùng thống kê cả lô kết hợp kiểm tra LiDAR trên `lo4`, `E3` bắt đúng lỗi co kích thước `48/135` Car; tuy nhiên với `lo1`/`lo3` (chỉ có E2 lẻ hoặc nền đường dốc), cờ `E2` vẫn gây báo động giả nếu không đối chiếu `ground_z`.
2. **Bỏ sót box ma (`E6`) và lệch tâm (`E7`) khi có vật cản:** Ở Day 24, `E6` có recall `0% (0/11)` trên script đơn giản. Ở Day 25, thực tế QC trên `lo2, lo3, lo5` cho thấy `9/32 (28,1%)` mẫu QC là box ma `E6` (nhiều box có > 30 điểm như `lo3 s03f14 p15` 574 điểm) và `1` box `E7` (`lo3 s03f45 p33` lệch `0,70 m`) bị script bỏ sót.
3. **Bỏ sót vật bị che / Pedestrian (`E5`):** Ngay ở mốc T1 (`s04f00`), model bỏ sót `6/20` vật thật (`4 Pedestrian`, `2 Car`), chiếm `69,3%` tổng công sửa.

## 4. Nguyên nhân gốc và đề nghị cho đội model

| Vấn đề | Nguyên nhân gốc | Đề nghị cho đội model |
| --- | --- | --- |
| `lo6` nâng đáy `+0,5–0,7 m` (`TK-001`) | Lệch hệ quy chiếu Z / hiệu chuẩn mặt đất đầu vào khi sinh pre-label lô 6 | Kiểm tra pipeline tiền xử lý point cloud / offset Z của lô 6 |
| `lo4` co kích thước Car `~0,85×` (`TK-002`) | Sai hệ số scale hoặc chuẩn hóa anchor/kích thước lớp Car ở lô 4 | Kiểm tra tham số suy luận / post-processing kích thước lớp Car |
| Box ma `E6` có điểm nền (`TK-004`) | Ngưỡng `score` thấp hoặc không lọc cụm điểm thẳng đứng của hàng rào/công trình | Tăng ngưỡng lọc confidence theo khoảng cách, lọc hình dạng cụm điểm phẳng/thẳng đứng |
| Nhạy `E2` ở Cyclist gần xe (`TK-003`) | Ít điểm mặt đất quanh xe ego hoặc che khuất làm ước lượng `ground_z` nhiễu | Dùng mặt phẳng đường cục bộ ổn định hơn thay cho phân vị 5% vòng 0–4 m |
