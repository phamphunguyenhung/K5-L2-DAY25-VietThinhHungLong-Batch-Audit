# Pre-label có tiết kiệm công không · Nhóm VietThinhHungLong

- Người thực hiện: `P4` · Nguồn dữ liệu: **frame Day 24 của nhóm** (`s04f00`, thuộc `L4 / sequence_04`, **không** mở box thuộc 6 lô Day 25 nên tiêu tốn **0/40** lượt ngân sách audit).
- Frame Day 24 đã đo: `s04f00` · bản pre-label: `local/t1_pre.csv` (chuyển từ `local/t1_pp.json`, cấu hình PointPillars Day 14 `score_thr=0.5`, `range_m=50.0`, `15` box) · bản CSV sau khi sửa: `local/t1_final.csv` (bản sửa vòng 1 Day 24 `r1_L4_T.csv`, `20` box) · bản chuẩn Day 24 v1: `local/day24_v1.csv` (bản đã khóa nghiệm thu QC 5 `r2_L4_K2.csv`, `20` box).
- Lệnh đã chạy:
  - `python scripts/prelabel.py to-csv local/t1_pp.json --out local/t1_pre.csv`
  - `python scripts/prelabel.py cost local/t1_pre.csv local/t1_final.csv --frame s04f00`
  - `python scripts/prelabel.py cost local/t1_pre.csv local/day24_v1.csv --frame s04f00`
  - `python scripts/prelabel.py cost local/t1_final.csv local/day24_v1.csv --frame s04f00`

| So sánh | Giữ nguyên | Sửa | Xóa | Thêm | Công sửa (0,3·xóa + 1·thêm + 0,5·sửa) |
|---|---:|---:|---:|---:|---:|
| pre-label → bản bạn sửa (`r1_L4_T`) | 11 | 2 | 2 | 7 | 8,6 |
| pre-label → Day 24 v1 (`r2_L4_K2`) | 8 | 5 | 2 | 7 | 10,1 |
| bản bạn sửa → Day 24 v1 | 17 | 3 | 0 | 0 | 1,5 |

> **Ghi chú phân rã số liệu `s04f00`:**
> - Trong `2` box bị tính **xóa** và `7` box bị tính **thêm**: `p14` (`pp_id=13`) là box ma trên hàng rào xanh bị xóa thật (`1` xóa); `p15` (`pp_id=14`, `Cyclist`, `1,96 × 0,71 m`) bị đổi sang `Pedestrian` (`0,70 × 0,70 m`) làm BEV-IoU giảm dưới ngưỡng ghép `0,5`, nên `prelabel.py cost` tính thành `1` xóa + `1` thêm, cộng với `6` vật thật model bỏ sót (`4 Pedestrian` và `2 Car` ở cây xăng) thành tổng `7` thêm.
> - Giữa `bản bạn sửa` (`r1_L4_T`) và `Day 24 v1` (`r2_L4_K2`), `17/20` box khớp hoàn toàn; `3` box còn lệch (`p4/5931`, `p11/5938`, `p12/5939`) đều là tinh chỉnh hạ đáy / tăng chiều cao `h` thêm `0,24–0,30 m` ở vòng 2 (công sửa còn lại `1,5`).

Vẽ mới toàn bộ tốn `1 × 20 = 20,0` đơn vị công. Sửa pre-label tiết kiệm được: **57,0%** (`11,4/20` đơn vị công) so với bản sửa vòng 1 (`chi_phi_sua = 8,6`), và **49,5%** (`9,9/20` đơn vị công) tính tới chuẩn Day 24 v1 (`chi_phi_sua = 10,1`). Đóng góp lớn nhất vào chi phí sửa là **vẽ thêm vật bỏ sót (`7 × 1 = 7,0`, chiếm 69,3% tổng công sửa về v1)** chứ không phải xóa box ma (`0,6`).

Một lỗi `checks.py` bắt được: **`E2` (`R_DAY`) trên `p13` (`pp_id=12`, đáy `-1,32 m` cao hơn mặt đường cục bộ `0,37 m`), `p4` (`pp_id=3`) và `p12` (`pp_id=11`)** — chạy `ket-qua/checks.py` Day 24 trên `local/t1_pre.csv` với `--data-vf` (`sequence_04`) phát sinh `4` cờ `E2` trên `s04f00` (`p4`, `p12`, `p13`, `p14`), bắt trúng cả 3 ca cần hạ đáy/tăng chiều cao ở Day 24 v1. · Một lỗi nó bỏ sót: **`E6` box ma trên `p14` (`pp_id=13`, đặt trên hàng rào xanh với `243` điểm LiDAR dựng đứng nên lọt qua cả `R_PTS` lẫn `R_GROUND_ONLY`, chỉ bị gắn cờ `E2`)**, đồng thời bỏ sót **`E4` sai class trên `p15`** (nhầm `Pedestrian` đứng cạnh giá đo thành `Cyclist`), **`E3` thiếu chiều dài trên `p10`** (`l = 3,50 m < 3,80 m` Bảng 4.3 nhưng nằm trong biên `±15% = 3,23 m` của `R_SIZE`) và toàn bộ **`6` vật thật thiếu box (`E5`)**.

## 3 box tôi tin

| Frame | box_id | Class | pp_score | Vì sao tin |
|---|---|---|---:|---|
| s04f00 | p1 (`pp_id=0`) | Car | 0,96 | Cự ly gần `r = 9,3 m`, `1 265` điểm LiDAR rõ hình chữ L, kích thước `4,41 × 1,72 × 1,41 m` nằm gọn trong Bảng 4.3, đáy `-1,70 m` khớp mặt đường, 0 cờ `checks.py`, giữ nguyên đến Day 24 v1. |
| s04f00 | p3 (`pp_id=2`) | Car | 0,94 | Cự ly `r = 27,4 m`, `212` điểm LiDAR, kích thước `4,44 × 1,87 × 1,43 m`, đúng hướng làn ngược (`yaw = 1,60 rad`), 0 cờ `checks.py`, giữ nguyên hoàn toàn đến Day 24 v1. |
| s04f00 | p5 (`pp_id=4`) | Car | 0,94 | Cự ly `r = 24,5 m`, `215` điểm LiDAR, kích thước `4,48 × 1,80 × 1,49 m`, đúng hướng làn xuôi (`yaw = 4,71 rad`), 0 cờ `checks.py`, giữ nguyên hoàn toàn đến Day 24 v1. |

## 3 box tôi không tin

| Frame | box_id | Class | pp_score | Vì sao không tin |
|---|---|---|---:|---|
| s04f00 | p14 (`pp_id=13`) | Car | 0,61 | **Box ma (`E6`)** ở cự ly `r = 33,2 m`: dù có `243` điểm nhưng trên BEV chỉ là một vệt điểm thẳng của hàng rào xanh, camera không có xe; `checks.py` chỉ báo `E2`, phải xóa. |
| s04f00 | p15 (`pp_id=14`) | Cyclist | 0,54 | **Sai class (`E4`)** ở `r = 25,2 m` (`58` điểm): camera cho thấy người đứng đo đạc cạnh giá ba chân (`Pedestrian`), không phải xe hai bánh; phải đổi class và thu kích thước từ `1,96 × 0,71 m` về `0,70 × 0,70 m`. |
| s04f00 | p10 (`pp_id=9`) | Car | 0,86 | **Thiếu chiều dài (`E3`)** ở `r = 22,7 m` (`103` điểm): xe bị che một phần nên model cắt cụt còn `l = 3,50 m` (dưới ngưỡng dưới `3,80 m` của Car ở Bảng 4.3); dù `pp_score = 0,86` và `checks.py` không gắn cờ, phải kéo dài về `4,40 m` và bật `occluded=1`. |

Tôi tin model ở **lớp `Car` không bị che, cự ly `≤ 28 m`, `pp_score ≥ 0,88` và có cụm điểm LiDAR dày (`≥ 180` điểm)** vì trên `s04f00`, `7/8` box `Car` có `pp_score ≥ 0,88` giữ nguyên được vị trí, hướng và kích thước đến bản Day 24 v1 (chỉ riêng `p4` cần tinh chỉnh đáy `E2` ở vòng 2). Ngược lại, **không tin** ở các box `pp_score < 0,65` (dễ sinh box ma trên hàng rào như `p14` hoặc nhầm class như `p15`), xe bị che khuất (`p10` bị cụt `0,90 m` dù `score = 0,86`), và đặc biệt **không tin độ phủ (recall)** trên `Pedestrian` và vật gần biên/cây xăng vì model bỏ sót `6/20` (`30%`) vật thật trên `s04f00` (`4 Pedestrian`, `2 Car`), tạo ra gần `70%` tổng công sửa.
