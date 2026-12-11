# TEAM · Day 25

- Mã nhóm: `VietThinhHungLong`
- Lớp: `K5-L2`
- Fork Public: https://github.com/phamphunguyenhung/K5-L2-DAY25-VietThinhHungLong-Batch-Audit

## Thành viên

Mỗi người một dòng. Cột MSSV giữ nguyên để `labkit` đối chiếu với tên file báo cáo cá nhân.

| MSSV | Họ và tên | Mã vai | Bí danh |
| --- | --- | --- | --- |
| CHƯA CÓ (Viet cung cấp) | Nguyễn Xuân Việt | P3 | Viet |
| CHƯA CÓ (Thinh cung cấp) | Bùi Văn Thịnh | P2 | Thinh |
| 2A202604062 | Phạm Phú Nguyễn Hưng | P5 | NHung |
| 2A202604058 | Trần Nguyễn Phi Long | P4 | Long |
| 2A202603247 | Trần Thành Hùng | P1 | THung |

## Tên gọi trong nhóm

- **Viet** = Nguyễn Xuân Việt
- **Thinh** = Bùi Văn Thịnh
- **NHung** = Phạm Phú Nguyễn Hưng
- **Long** = Trần Nguyễn Phi Long
- **THung** = Trần Thành Hùng

Mã vai (P1–P5) dùng trong nhật ký và file: P1 THung, P2 Thinh, P3 Viet, P4 Long, P5 NHung.

Lô là 6 bộ dữ liệu cần kiểm tra: lo1, lo2, lo3, lo4, lo5, lo6. Task là 6 việc lớn của bài, đánh số Task 1 đến Task 6.

## Ai làm gì

| Người | Việc chính | Việc phụ |
| --- | --- | --- |
| **Long** | Task 1: đo chi phí gán nhãn ban đầu (issue #1) | Nhắc giờ, tên file, slide |
| **Thinh** | Task 2: kế hoạch kiểm định, push trước 15:00 (issue #2). Task 4: kiểm sâu và sửa lô (issue #4) | |
| **NHung** | Task 3: viết script đo lô (issue #3). Task 6: chốt quyết định Release/Hold/Rework (issue #6). Git: tag và gộp PR (issue #8) | Giữ máy chung có đủ 6 lô |
| **Viet** | Task 5: báo cáo lỗi model và phiếu lỗi (issue #5) | QC thủ công (issue #7) |
| **THung** | QC thủ công trên CVAT (issue #7) | |
| **Cả nhóm** | Báo cáo cá nhân và 1 slide mỗi người (issue #9) | |

QC thủ công (issue #7): Viet, THung, Long cùng kiểm các box mẫu. Mỗi người không kiểm box thuộc lô mình làm. NHung chỉ tổng hợp và chốt quyết định, không tự kiểm hết.

## Làm việc ở đâu

- **Máy chung:** NHung giữ CVAT có đủ 6 task (task 85–90). Cả nhóm làm trên máy này để không phải chờ nhau chuyển lô.
- **Việc trên GitHub:** mỗi phần việc có một issue, có người phụ trách. Mỗi người có một PR cá nhân để thêm file `report/team/<bí danh>.md`.
- **Viet và THung không dùng git dòng lệnh.** Hai bạn nộp file bằng GitHub web upload, hoặc gửi file cho NHung commit.

## Quy tắc làm việc

1. Làm xong phần việc của mình thì comment vào issue: đã làm gì, còn gì, cần ai giúp.
2. Chỉ ghi số liệu đo thật. Không ước lượng và không bịa lỗi cho đủ số.
3. Mỗi lần mở box để kiểm tra, ghi một dòng vào `ket-qua/audit_log.csv` với `opened=Y` và mã vai ở cột `reviewer`. Ngân sách chung là 40 lần mở box.
4. Không commit file dữ liệu gốc (ảnh camera, LiDAR, BEV, calib, file `.enc`, mật khẩu).
5. Các mốc: 15:00 push kế hoạch kiểm định (Task 2). 17:25 tag `lock-d25` (NHung làm).

## Lệch so với mẫu chính thức

Mẫu `TEAM.md` gốc của bài yêu cầu mỗi lô qua 3 người khác nhau theo vòng. Nhóm chọn dồn lô về máy chung để giảm chờ đợi. Điều này cần coach xác nhận trước khi khóa kết quả.

## Trạng thái

- [ ] Coach xác nhận cách chia lô
- [ ] Mỗi người chấp nhận lời mời và mở PR cá nhân
- [ ] Mỗi người comment tiến độ vào issue của mình

## Cách trao đổi

- Mọi thắc mắc và tiến độ đều viết vào issue của phần việc đó trên GitHub, không chỉ nhắn riêng.
- Nếu cần ai trả lời, ghi tên bạn đó bằng `@tên-github` trong comment để họ nhận thông báo.
- Hướng dẫn QC: `docs/guideline_qc.md`. Số liệu QC đã xuất: file trong thư mục Drive chung.
- Việc đã xong thì commit hoặc gửi file, rồi comment lên issue để người khác biết.
