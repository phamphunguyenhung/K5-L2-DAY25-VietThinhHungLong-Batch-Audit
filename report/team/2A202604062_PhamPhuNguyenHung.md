# Báo cáo cá nhân · Day 25 · Phạm Phú Nguyễn Hưng 

- **MSSV:** `2A202604062`
- **Nhóm:** `VietThinhHungLong` · **Lớp:** `K5-L2`
- **Bí danh / mã vai:** NHung · `P5`
- **Phần việc được giao:** Task 3 viết script đo lô (`src/batch_checks.py`, `ket-qua/batch_report.json`, `ket-qua/script_note.md`), Task 6 chốt quyết định (`ket-qua/diagnosis.json`, `ket-qua/decision.md`), vận hành máy chung đủ 6 lô (tasks 85–90), tổng hợp QC, gộp PR và tag `lock-d25`/`submit-d25`.

## 1. Việc đã làm (số liệu thật)

- Chạy `src/batch_checks.py` trên cả 6 lô (1.060 box ≤ 50 m), xuất `ket-qua/batch_report.json`, `ket-qua/flags.csv` (516 cờ) và `ket-qua/batch_report_sau_sua.json`.
- Xây dựng pipeline phân tích hình học & Auto-QC (`scripts/deep_audit.py`, `scripts/auto_qc.py`, `local/qc_review.html`) để giảm tải thao tác QC trên CVAT mà vẫn giữ nguyên tính trung thực (chỉ ghi kết quả QC khi người kiểm xác nhận).
- Hợp nhất 21 dòng QC của `P1` (THung) vào `ket-qua/qc.csv` cùng 11 dòng của `P4` (Long) và các dòng của `P2`/`P3` → `60/60` mẫu hợp lệ (≥ 8 mỗi lô); lập `diagnosis.json` và `decision.md`.

## 2. Phiếu cá nhân theo chặng

| Phần | Kết luận của tôi | Dấu hiệu tôi nhìn thấy | Cần xem thêm gì, làm gì tiếp |
| --- | --- | --- | --- |
| T3 · Script đo lô | `batch_checks.py` bắt đúng `lo4` (`L-SIZE`) và `lo6` (`L-Z`), nhưng nhạy giả ở `lo1`/`lo3` | `lo1`/`lo3` `base_err` so với `ground_z` chỉ `+0,005..+0,068 m` dù lệch `REF_BASE` | Dùng `ground_z` cục bộ thay cho `REF_BASE` tĩnh ở các bài sau |
| T6 · Chốt quyết định | Cả 6 lô → `Release` (`lo4`, `lo6` sau sửa không còn lỗi cả lô; `qc.csv` đủ 60/60) | `lo4` Bảng 4.3 `0 → 87/135`, `lo6` `base_err +0,518 → -0,082 m`; QC người đủ `lo4` 9/9, `lo6` 8/8 | Sau T7 đối chiếu đáp án; nếu `lo6` còn lỗi (E2 `43,8%`) thì đổi bằng `verdict_revised.json` |

## 3. Exit ticket

1. **Lỗi cả lô của lô khác lỗi một box thế nào? Nêu một mã `L-*` và một số đo đủ để người khác xác minh kết luận của bạn.**
   - Lỗi một box là sai lệch cục bộ trên từng đối tượng riêng lẻ; lỗi cả lô là sai lệch hệ thống lặp đồng loạt trên cả một class hoặc toàn lô, có thể sửa bằng một phép biến đổi chung.
   - Ví dụ **`lo4` (`L-SIZE`)**: `0/135` Car nằm trong Bảng 4.3, trung vị `3,540 × 1,486 × 1,274 m`, độ bao phủ LiDAR `0,336`.
2. **Sau một phép sửa, bằng chứng nào cho bạn giữ hay hoàn tác? Nêu một chỉ số trước và sau sửa, và cách xác minh trên box khác.**
   - Giữ khi `batch_report_sau_sua.json` và phân tích hình học chứng minh cải thiện đồng loạt, không phá lớp khác, và ít nhất 2 box mới độc lập xác nhận đạt trên CVAT.
   - Ví dụ **`lo4`**: `in_table_car` tăng từ `0,00` lên `0,644` (`87/135`), độ bao phủ LiDAR tăng từ `0,336` lên `0,895`, xác minh trên `s04f27 p7` (`2.490` điểm).
3. **Nếu lô sau sửa chỉ còn 7 box đủ điều kiện QC, nhóm chọn quyết định gì và ghi ở đâu?**
   - Kiểm đủ 7 box, chọn **`Hold`** (giữ đến `submit-d25`), ghi `"qc_shortfall"` và `"root_cause"` trong `ket-qua/diagnosis.json` và lý do trong `ket-qua/decision.md`.
