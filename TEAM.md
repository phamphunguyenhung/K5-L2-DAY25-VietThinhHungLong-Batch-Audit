# TEAM · Day 25

- Mã nhóm: `VietThinhHungLong`
- Lớp: `K5-L2`
- Fork Public: https://github.com/phamphunguyenhung/K5-L2-DAY25-VietThinhHungLong-BatchAudit

Mỗi người có một mã vai `P1` … `P5`; dùng đúng mã này trong mọi nhật ký. `lo1` … `lo6` là 6 lô.

Bí danh dùng trong nhóm: **Viet**, **Thinh**, **NHung** (Phạm Phú Nguyễn Hưng), **Long**, **THung** (Trần Thành Hùng).

## Thành viên

Mỗi người một dòng. Giữ nguyên cột MSSV vì `labkit` đối chiếu cột này với tên tệp báo cáo cá nhân.

| MSSV | Họ và tên | Mã vai | Phần việc |
| --- | --- | --- | --- |
| | Nguyễn Xuân Việt (Viet) | P3 | Phụ trách nhật ký: Task 5 báo cáo lỗi model và phiếu lỗi |
| | Bùi Văn Thịnh (Thinh) | P2 | Phụ trách hướng dẫn: Task 2 kế hoạch kiểm định, Task 4 audit và sửa |
| 2A202604062 | Phạm Phú Nguyễn Hưng (NHung) | P5 | Phụ trách script: Task 3; Phụ trách QC: Task 6; Git và tag milestone; giữ máy chung 6 lô |
| 2A202604058 | Trần Nguyễn Phi Long (Long) | P4 | Task 1 chi phí baseline; thành viên thứ 5 (nhắc giờ, tên tệp, slide) |
| 2A202603247 | Trần Thành Hùng (THung) | P1 | Kiểm tra lô và QC theo phân công của NHung |

Viet và THung không dùng git CLI. Hai bạn nộp file qua GitHub web upload hoặc gửi file cho NHung commit.

## Cách chia lô (đã chọn: dồn về một máy)

- **NHung giữ máy chung**, có đủ 6 lô trên CVAT (`RULES.md` cho phép một máy chung giữ đủ 6 lô để chạy script và QC).
- Cả nhóm làm việc trên máy chung của NHung, nên không chờ nhau qua các vòng và giảm số lần push.
- **Lệch so với mẫu chính thức:** mẫu `TEAM.md` gốc yêu cầu mỗi lô qua 3 người khác nhau theo vòng 1–3 (xem bảng dưới, để tham chiếu). Nhóm chọn dồn lô về một máy để giảm chờ đợi. Điều này cần coach xác nhận trước khi khóa kết quả.

Bảng vòng theo mẫu chính thức (tham chiếu, không áp dụng):

| Vòng | P1 | P2 | P3 | P4 | P5 |
| --- | --- | --- | --- | --- | --- |
| 1 · Đọc báo cáo script | lo1, lo2 | lo3 | lo4 | lo5 | lo6 |
| 2 · Mở box và sửa | lo6 | lo1, lo2 | lo3 | lo4 | lo5 |
| 3 · Xác minh sau sửa | lo5 | lo6 | lo1, lo2 | lo3 | lo4 |

## Vai trò

| Vai trò | Thành viên |
| --- | --- |
| Phụ trách hướng dẫn: kế hoạch, mã lỗi, luật quyết định, nguyên nhân gốc | Thinh (P2) |
| Phụ trách script: `batch_checks.py`, `fix_lot.py` | NHung (P5) |
| Phụ trách nhật ký: nhật ký mở box và sửa, ngân sách, báo cáo lỗi model, phiếu lỗi | Viet (P3) |
| Phụ trách QC: QC ≥ 60 box, `qc.csv`, `decision.md` | NHung (P5) |
| Thành viên thứ 5: nhắc giờ, tên tệp, slide | Long (P4) |

Mỗi người ghi một quyết định mình đã đổi sau khi mở box, đưa vào slide 4.
