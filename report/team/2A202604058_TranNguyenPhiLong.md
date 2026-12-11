# Báo cáo cá nhân · Trần Nguyễn Phi Long (`2A202604058`)

- **Họ và tên:** Trần Nguyễn Phi Long (`Long`)
- **MSSV:** `2A202604058`
- **Mã vai:** `P4`
- **Nhóm:** `VietThinhHungLong` · Lớp `K5-L2`
- **Phần việc:** Task 1 chi phí baseline (`ket-qua/prelabel_report.md`, issue #1); QC thủ công 19 box `lo5`/`lo6` (issue #7); nhắc giờ, soát tên tệp `labkit`, làm 1 slide (issue #9).

## 1. Việc đã làm (số liệu thật)

- **Task 1 — Đo mốc đối chiếu chi phí pre-label ([`ket-qua/prelabel_report.md`](../../ket-qua/prelabel_report.md)):**
  - Đo trên frame Day 24 `s04f00` (`L4 / sequence_04`), **không** mở box thuộc 6 lô Day 25 nên giữ **0/40** lượt ngân sách audit cho T1 (khớp `ngay-25/lab-25.md` và bảng ngân sách của `audit_plan.md`).
  - `pre-label → bản sửa vòng 1 (r1_L4_T)`: giữ `11`, sửa `2`, xóa `2`, thêm `7` → công sửa `8,6 / 20` (tiết kiệm **57,0%**).
  - `pre-label → Day 24 v1 (r2_L4_K2)`: giữ `8`, sửa `5`, xóa `2`, thêm `7` → công sửa `10,1 / 20` (tiết kiệm **49,5%**).
  - `bản sửa vòng 1 → Day 24 v1`: giữ `17`, sửa `3` (`5931`, `5938`, `5939` chỉnh `z`/`h`), xóa `0`, thêm `0` → công sửa còn lại `1,5 / 20` (`7,5%`).
  - Chạy `checks.py` Day 24 trên `local/t1_pre.csv` với `--data-vf` (`sequence_04`): bắt được `4` cờ `E2 (R_DAY)` (`p4`, `p12`, `p13`, `p14`), nhưng bỏ sót `E6` box ma trên hàng rào xanh (`p14`, `243` điểm dựng đứng), `E4` sai class (`p15` Pedestrian bị gán Cyclist), `E3` xe ngắn (`p10`, `l = 3,50 m` lọt biên `±15%` của `R_SIZE`) và `6` vật thật thiếu box (`E5`).
- **Soát tên tệp & cổng kiểm tra `labkit` (việc phụ):**
  - Phát hiện `TEAM.md` trên `main` hiện đã bỏ bảng `## Thành viên` có cột MSSV số, và các nhánh cá nhân đang dùng `report/team/<bí danh>.md` thay vì `report/team/<MSSV>_<HoTen>.md` — cả hai sẽ làm `python -m labkit --checkpoint lock` / `submit` báo lỗi nếu chưa chỉnh lại trước khi tag.
  - Phát hiện `ket-qua/qc.csv` trên `main` được rút trước khi có `lo*_fixed.json`; các lô có sửa ở Task 4 sẽ đổi `lot_sha256` nên cần rút lại mẫu QC sau sửa trước khi chốt.

## 2. Phiếu cá nhân theo chặng

| Phần | Kết luận của tôi | Dấu hiệu tôi nhìn thấy | Cần xem thêm gì, làm gì tiếp |
| --- | --- | --- | --- |
| T1 · Frame đo mốc đối chiếu (`s04f00`) | Pre-label giảm **49,5%** công tới Day 24 v1 (`10,1` vs `20`), nhưng điểm yếu lớn nhất là bỏ sót `E5` (`6` vật thật, chiếm gần `70%` công sửa). | `7/8` Car `score ≥ 0,88` giữ nguyên được hình học; `p14` (`0,61`) là box ma trên rào, `p15` (`0,54`) sai class, `p10` (`0,86`) cụt chiều dài do che khuất. | Dùng kết quả T1 làm nền khi đọc lỗi model ở T5 (không tin `score < 0,65` và luôn quét sót Pedestrian/vật bị che). |
| T4 · Mở box / QC thủ công (`lo5`, `lo6`) | Chưa mở box trên CVAT máy chung. | Từ `batch_report.json` sơ bộ: `lo6` có `median_base` nâng đều `+0,51–0,67 m` trên cả 3 class (`L-Z` rõ); `lo5` có `Car` `in_table = 0,69`, chỉ `Pedestrian` (`n=10`) bị cờ `L-SIZE`. | Chờ Task 4 hoàn tất sửa lô và rút lại `qc.csv` theo bản JSON cuối, sau đó kiểm trực tiếp 19 box (`lo5`: 11, `lo6`: 8) trên CVAT máy chung (task 89–90). |
| Một cảnh báo của script mà tôi cho là nhầm | Cần xác minh cờ `L-SIZE` trên `lo1` (`in_table_car = 0,57`), `lo2` (`0,51`), `lo6` (`0,53`) — ngưỡng `0,60` dễ nhạy với sai số tự nhiên quanh rìa Bảng 4.3 (khác hẳn `lo4` có `0/135 = 0,00`). | Trung vị Car của `lo1/lo2/lo6` vẫn là `3,99–4,39 m` (nằm trong khoảng `3,8–5,3 m`), chỉ có `lo4` tụt xuống `3,54 m` (`0%` trong bảng). | Đối chiếu với `audit_plan.md` và mở box thực tế trước khi gán `L-SIZE` để tránh bị trừ điểm chẩn đoán nhầm lô sạch. |
| Một box tôi định giữ nguyên nhưng xem kỹ lại phải sửa | `s04f00` `p4` (`5931`), `p11` (`5938`), `p12` (`5939`) ở T1: vòng 1 giữ nguyên vì nhìn BEV ôm khít, nhưng vòng 2 phải hạ đáy / tăng chiều cao `h` thêm `0,24–0,30 m`. | `checks.py` báo `E2 (R_DAY)` cho `p4` và `p12`, cho thấy không được chỉ nhìn BEV mà bỏ qua mặt bên (side view). | Luôn kiểm tra mặt bên khi soát `E2` và xác minh sau sửa `L-Z`. |

Một điều tôi đổi hoặc vẫn còn phân vân sau khi tự đối chiếu: _Chờ cập nhật sau T7 (công bố đáp án) và T8 (phản biện)._

## 3. Exit ticket

1. **Lỗi cả lô của lô khác lỗi một box thế nào? Nêu một mã `L-*` và một số đo đủ để người khác xác minh kết luận của bạn.**
   - **Lỗi một box** là sai lệch rời rạc trên từng đối tượng riêng lẻ (ví dụ xe bị che nên ngắn chiều dài `E3`, một box ma trên hàng rào `E6`, hoặc nhầm class `E4`), không làm dịch chuyển toàn bộ phân bố của lớp và phải sửa thủ công hoặc ghi phiếu lỗi model.
   - **Lỗi cả lô** là sai lệch có hệ thống cùng chiều, lặp lại trên hàng loạt box của cùng một class hoặc cả lô, tạo độ lệch rõ rệt so với mốc vật lý (mặt đường LiDAR, Bảng 4.3) và so với các lô khác của cùng model — thường khắc phục được bằng một phép biến đổi hàng loạt (`scripts/fix_lot.py`).
   - **Ví dụ xác minh được từ `ket-qua/batch_report.json`:** Mã **`L-SIZE`** trên **`lo4`** (`Car`, `n = 135`): tỉ lệ box nằm trong Bảng 4.3 là **`in_table_car = 0,00` (`0/135`)**, trung vị kích thước `(dài, rộng, cao) = (3,540; 1,486; 1,274) m` — nhỏ hơn đồng loạt khoảng `0,80–0,83×` so với chuẩn Car (`4,42 × 1,80 × 1,55 m`, khoảng Bảng 4.3 `3,8–5,3 × 1,7–2,1 × 1,4–2,1 m`) và so với các lô khác như `lo2` (`4,386 × 1,827 × 1,559 m`). *(Bổ sung thêm tín hiệu `L-Z` rõ trên `lo6`: `median_base_car = -1,230 m` với `n = 128`, cao hơn mốc `-1,74 m` tới `+0,510 m`, và lặp cùng chiều trên `Cyclist` `-0,890 m` (`+0,670 m`, `n = 59`) và `Pedestrian` `-0,852 m` (`+0,608 m`, `n = 5`).)*

2. **Sau một phép sửa, bằng chứng nào cho bạn giữ hay hoàn tác? Nêu một chỉ số trước và sau sửa, và cách xác minh trên box khác.**
   - Chỉ **giữ** phép sửa khi đồng thời có: (a) **bằng chứng định lượng** trên `ket-qua/batch_report_sau_sua.json` cho thấy chỉ số lỗi lô cải thiện rõ rệt (hết cờ `L-*` hoặc trung vị về sát mốc chuẩn/lô khác, không làm hỏng class khác, và công sửa không vượt `1,2×` lô gốc); và (b) **bằng chứng trực quan độc lập** khi mở lại ít nhất **2 box mới chưa từng dùng để chẩn đoán** (ghi `opened=Y` vào `audit_log.csv`) thấy hộp ôm sát cụm điểm LiDAR/mặt đường và đúng hướng trên camera. Nếu chỉ số xấu đi hoặc box xác minh bị lệch nặng hơn thì **hoàn tác ngay** (rút bản thử khỏi `ket-qua/`).
   - **Ví dụ chỉ số trước/sau và cách xác minh:** Với `lo6` (`L-Z`), trước sửa `median_base_car = -1,230 m` (lệch `+0,510 m` so với mốc `-1,74 m`, tỉ lệ cờ `E2` là `91/128 = 71,1%`). Sau khi chạy `scripts/fix_lot.py` với `--dz` âm ra tệp tạm trong `local/` rồi chạy lại `src/batch_checks.py --fixed`, chỉ giữ khi `median_base_car` về sát `-1,74 m` (`|lệch| ≤ 0,25 m`) và tỉ lệ cờ `E2` giảm mạnh về mức nền các lô khác; đồng thời đẩy JSON đã sửa vào task CVAT trống và mở **2 box ở 2 frame khác** (không trùng 2 box vòng 2) ở **góc nhìn mặt bên (side view)** để xác nhận đáy hộp chạm đúng mặt đường LiDAR.

3. **Nếu lô sau sửa chỉ còn 7 box đủ điều kiện QC, nhóm chọn quyết định gì và ghi ở đâu?**
   - Vì `7 < 8` (không đủ mức tối thiểu `8 box/lô` trong bán kính ngang `50 m`):
     1. Vẫn kiểm hết cả `7` box của lô đó (`scripts/qc_sample.py draw` sẽ tự lấy hết `7` box và bù từ lô khác cho đủ `60` box).
     2. Chọn quyết định **`Hold`** và **giữ nguyên `Hold` đến lúc nộp (`submit-d25`)**.
     3. Ghi trường **`"qc_shortfall"`** (ví dụ `"qc_shortfall": "Còn 7 box trong bán kính 50 m sau sửa"`) cùng **`"root_cause"`** hợp lệ (`nhãn`, `model`, `cảm biến` hoặc `quy trình`) trong **`ket-qua/diagnosis.json`** tại mục của lô đó, và ghi rõ lý do trong **`ket-qua/decision.md`**.
