# Báo cáo cá nhân · Long (P4)

> **Lưu ý tên tệp nộp `labkit`:** Bản báo cáo cá nhân chuẩn tên theo `SUBMISSION.md` và `labkit/git_gate.py` đã được tạo tại [`report/team/2A202604058_TranNguyenPhiLong.md`](2A202604058_TranNguyenPhiLong.md). Khi gộp bài và khóa `submit-d25`, giữ tệp `2A202604058_TranNguyenPhiLong.md` (và xóa tệp `Long.md` nếu cần tránh trùng).

- Bí danh: Long (`Trần Nguyễn Phi Long`)
- MSSV: `2A202604058`
- Mã vai: `P4`
- Phần việc: Task 1 chi phí baseline (`ket-qua/prelabel_report.md`, issue #1); QC thủ công 19 box `lo5`/`lo6` (issue #7); nhắc giờ, tên tệp, 1 slide (issue #9).
- Issue liên quan: #1, #7, #9

## Việc đã làm

- Hoàn thành **Task 1** (`ket-qua/prelabel_report.md`) trên frame Day 24 `s04f00` (`L4`), giữ **0/40** lượt ngân sách audit cho T1 (đúng `ngay-25/lab-25.md` và bảng ngân sách trong `audit_plan.md`).
- Chạy `scripts/prelabel.py cost` (3 phép so sánh) và `ket-qua/checks.py` Day 24 trên `local/t1_pre.csv` với `--data-vf` (`sequence_04`).
- Hoàn thiện 3 câu **Exit ticket** trong [`report/team/2A202604058_TranNguyenPhiLong.md`](2A202604058_TranNguyenPhiLong.md).
- Rà soát cổng `labkit`: phát hiện 2 điểm chặn cần xử lý trước `lock-d25` / `submit-d25` (bảng `## Thành viên` có cột MSSV trong `TEAM.md`, quy ước tên file `<MSSV>_<HoTen>.md`, và việc cần rút lại `qc.csv` sau khi có `lo*_fixed.json`).

## Thay đổi đã thử ở vòng 2 / QC

- Chưa thực hiện mở box vòng 2 hoặc QC thủ công 19 box (`lo5`: 11, `lo6`: 8) vì 6 task CVAT nằm trên máy chung của NHung và cần chờ hoàn tất sửa lô Task 4 để chốt `lot_sha256` cuối.

## Số liệu (Task 1 · `s04f00`)

| So sánh (`--frame s04f00`) | Giữ nguyên | Sửa | Xóa | Thêm | Công sửa | Tiết kiệm |
|---|---:|---:|---:|---:|---:|---:|
| pre-label → bản sửa vòng 1 (`r1_L4_T`) | 11 | 2 | 2 | 7 | 8,6 | 57,0% |
| pre-label → Day 24 v1 (`r2_L4_K2`) | 8 | 5 | 2 | 7 | 10,1 | 49,5% |
| bản sửa vòng 1 → Day 24 v1 | 17 | 3 | 0 | 0 | 1,5 | 92,5% |

- `checks.py` Day 24 trên `s04f00`: `4` cờ `E2 (R_DAY)` (`p4`, `p12`, `p13`, `p14`); bắt trúng `3` ca cần hạ đáy/tăng chiều cao, bỏ sót `E6` (`p14` hàng rào xanh, `243` điểm), `E4` (`p15`), `E3` (`p10`, `l = 3,50 m`), và `6` vật thật thiếu box (`E5`).

Trạng thái: xong Task 1 + Exit ticket; chờ máy chung/Task 4 để làm QC 19 box (`lo5`, `lo6`) và cập nhật sau T7–T8.
