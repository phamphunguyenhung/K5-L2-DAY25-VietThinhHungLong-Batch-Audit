# Báo cáo cá nhân · Day 25 · Trần Thành Hùng

- MSSV: 2A202603247
- Nhóm: `VietThinhHungLong` · Lớp `K5-L2`
- Bí danh / mã vai: THung · P1
- Việc được giao (theo `TEAM.md`): QC thủ công trên CVAT (issue #7), kiểm lô **lo2** và **lo3** (không phải lô mình làm)

## 1. Việc tôi đã làm

- Kiểm **21 box** mẫu trong `qc_THung.csv` (lo2: 10 box, lo3: 11 box), theo `guideline_qc.md`: với mỗi box, xem LiDAR và ảnh camera rồi hỏi 3 câu (có vật thật không → đúng class không → đáy/kích thước/hướng/tâm có đúng không).
- Điền `reviewer`, `code`, `level`, `note` cho cả 21 dòng; không sửa các cột khác (`lot_sha256` giữ nguyên).
- Dùng gợi ý trong `qc_assist.csv` (rule-based, chỉ dựa trên số liệu) để xếp thứ tự xem: 8 box "xem kỹ" trước, 13 box "xem nhanh" sau. Mã do tôi tự quyết sau khi nhìn box.
- Gửi `qc_THung.csv` cho NHung.

## 2. Kết quả QC

| Lô | Số box | OK | E3 | E6 | E7 |
| --- | ---: | ---: | ---: | ---: | ---: |
| lo2 | 10 | 5 | 2 (nhe) | 3 (nang) | 0 |
| lo3 | 11 | 4 | 2 (1 nhe, 1 nang) | 4 (nang) | 1 (chinh) |
| **Tổng** | **21** | **9** | **4** | **7** | **1** |

Chi tiết các box có lỗi. Số đo lấy từ point cloud của frame: "điểm" là số điểm LiDAR nằm trong box; "đáy − mặt đất" là đáy box (z − h/2) trừ mặt đất ước lượng (phân vị 10% của điểm quanh box).

| Lô | Frame | Box | Class | Mã | Mức | Số đo đi kèm |
| --- | --- | --- | --- | --- | --- | --- |
| lo2 | s01f44 | p4 | Car | E6 | nang | 19 điểm, cách xe thu 21,4 m |
| lo2 | s01f44 | p34 | Cyclist | E3 | nhe | dài 1,00 m < 1,6 và cao 1,15 m < 1,4 (Bảng 4.3) |
| lo2 | s05f28 | p13 | Car | E6 | nang | 51 điểm; đáy − mặt đất −1,05 m |
| lo2 | s05f28 | p20 | Pedestrian | E6 | nang | 31 điểm |
| lo2 | s05f28 | p33 | Car | E3 | nhe | cao 1,38 m < 1,4 (Bảng 4.3) |
| lo3 | s01f33 | p5 | Car | E6 | nang | 50 điểm; đáy − mặt đất −0,85 m |
| lo3 | s01f33 | p6 | Cyclist | E6 | nang | 83 điểm; đáy − mặt đất −0,42 m |
| lo3 | s03f14 | p15 | Car | E6 | nang | 574 điểm, cách 10,7 m; dài 3,70 m, rộng 1,59 m dưới Bảng 4.3 |
| lo3 | s03f45 | p21 | Car | E3 | nhe | dài 3,61 m < 3,8 (Bảng 4.3) |
| lo3 | s03f45 | p33 | Car | E7 | chinh | tâm lệch 0,70 m |
| lo3 | s04f59 | p18 | Car | E6 | nang | 15 điểm |
| lo3 | s05f24 | p25 | Cyclist | E3 | nang | kích thước nằm trong Bảng 4.3; lệch so với vật thật trên camera |

## 3. Phiếu cá nhân

| Phần | Kết luận của tôi | Dấu hiệu tôi nhìn thấy | Cần xem thêm gì, làm gì tiếp |
| --- | --- | --- | --- |
| T1 · Frame đo mốc đối chiếu | Không phụ trách (Long làm T1) | | |
| Lô của tôi ở vòng 1 | QC lo2: 10 box, 5 OK, 3 E6 nặng, 2 E3 nhẹ | p34 và p33 có kích thước ngoài Bảng 4.3; p13 có đáy box thấp hơn mặt đất 1,05 m | Gửi các box E6 cho Viet ghi phiếu lỗi |
| Lô của tôi ở vòng 2 | QC lo3: 11 box, 4 OK, 4 E6 nặng, 2 E3, 1 E7 | p33 tâm lệch 0,70 m; p21 dài 3,61 m < 3,8 m | Gửi p33 (E7) và các box E6 cho Viet ghi phiếu lỗi |
| Lô của tôi ở vòng 3 | Không có vòng 3 (nhóm dồn lô về máy chung, xem `TEAM.md`) | | |
| Một cảnh báo của script mà tôi cho là nhầm | lo3 s04f59 p5: script gắn E2, tôi chấm OK | Đáy − mặt đất = +0,30 m, đúng ngưỡng, chưa vượt "> 0,3 m"; kích thước Car trong Bảng 4.3, 82 điểm | Đề xuất script dùng phép so sánh `>` thay vì `>=`, hoặc thêm khoảng đệm quanh ngưỡng |
| Một box tôi định giữ nguyên nhưng xem kỹ lại phải sửa | lo3 s03f45 p33: script xếp "xem nhanh, không có dấu hiệu", tôi chấm E7 chinh | Kích thước Car trong ngưỡng, 46 điểm, nhưng tâm box lệch 0,70 m so với xe | Script chỉ kiểm kích thước và độ cao nên không bắt được lệch tâm trên mặt bằng; cần nhìn camera |

Một điều tôi đổi hoặc vẫn còn phân vân sau khi tự đối chiếu:

## Exit ticket (BẢN DỰ THẢO — THung rà soát và xác nhận)

1. **Lỗi cả lô của lô khác lỗi một box thế nào? Nêu một mã `L-*` và một số đo đủ để người khác xác minh kết luận của bạn.**
   - Lỗi một box là sai lệch đơn lẻ trên từng vật thể (như các box ma `E6` hoặc lệch tâm `E7` `0,70 m` ở `lo3 s03f45 p33`), còn lỗi cả lô là sai lệch có hệ thống lặp trên cả một class hoặc toàn bộ lô.
   - Ví dụ **`lo6` (`L-Z`)**: trung vị đáy box Car là `-1,230 m` (lệch `+0,518 m` so với mặt đường cục bộ, `91/128` box bị `E2`), khác hẳn `lo2` (`-1,753 m`) và `lo3` (`-1,719 m`).

2. **Sau một phép sửa, bằng chứng nào cho bạn giữ hay hoàn tác? Nêu một chỉ số trước và sau sửa, và cách xác minh trên box khác.**
   - Giữ phép sửa khi chỉ số sau sửa trên `batch_report_sau_sua.json` cải thiện rõ rệt, không làm hỏng lớp khác, và mở lại ít nhất 2 box độc lập trên CVAT xác nhận khớp LiDAR/mặt đất.
   - Ví dụ **`lo6` (`dz = -0,60 m`)**: độ lệch đáy Car giảm từ `+0,518 m` về `-0,082 m` (tỉ lệ `E2` từ `77,8%` xuống `35,0%`), xác minh lại trên `s03f57 p34` (chênh `+0,00 m`) và `s01f56 p6` (`+0,01 m`).

3. **Nếu lô sau sửa chỉ còn 7 box đủ điều kiện QC, nhóm chọn quyết định gì và ghi ở đâu?**
   - Xem hết cả 7 box, chọn **`Hold`** (giữ nguyên đến `submit-d25`), và ghi trường **`"qc_shortfall"`** cùng **`"root_cause"`** vào **`ket-qua/diagnosis.json`** (và giải thích trong **`ket-qua/decision.md`**).
