# Hướng dẫn QC · Day 25

Dành cho: Viet, THung, Long (người kiểm QC). Việc này làm sau khi lô đã sửa xong.

## 1. Bạn cần gì

- File zip QC của bạn trên Drive: https://drive.google.com/drive/folders/19P8pAvXcjUsz6HGM-RN0GQjuKj7C2OZS
  - Viet: `Day25_QC_Viet.zip` (lo1, lo4)
  - THung: `Day25_QC_THung.zip` (lo2, lo3)
  - Long: `Day25_QC_Long.zip` (lo5, lo6)
- CVAT chạy trên máy của bạn. Import `cvat.zip` của từng lô trong zip vào CVAT.
- File `qc_<tên>.csv` trong zip: danh sách box bạn phải kiểm.

## 2. Cách tìm một box

1. Mở `qc_<tên>.csv`, lấy `lot`, `frame`, `box_id`.
2. Trong CVAT, mở task của lô đó.
3. Chuyển tới `frame`.
4. `box_id` là số thứ tự của box trong frame (`p7` là box thứ 7, đếm từ 1). Nếu CVAT đánh số khác, đối chiếu bằng kích thước và vị trí.

## 3. Cách kiểm một box

Xem LiDAR và ảnh camera. Hỏi 3 câu:

1. Box có ôm đúng một vật thật không? Nếu không có vật thì là E6 (box ma).
2. Box có đúng class không (Car, Truck, Bus, Cyclist, Pedestrian)? Sai thì là E4.
3. Đáy, kích thước, hướng, tâm box có đúng không? Dùng bảng mã lỗi bên dưới.

Đừng kiểm theo số liệu trong trang hay trong script. Số liệu chỉ để sắp thứ tự xem, không thay được việc nhìn box.

## 4. Mã lỗi

| Mã | Nghĩa |
| --- | --- |
| OK | Box đúng, không có lỗi |
| E1 | Ngược hướng, lệch yaw > 90° |
| E2 | Đáy box lệch mặt đất > 0,3 m |
| E3 | Kích thước lệch > 15% hoặc ra ngoài Bảng 4.3 |
| E4 | Sai class |
| E5 | Thiếu box cho vật có thật |
| E6 | Box ma, không có vật |
| E7 | Tâm lệch > 0,3 m |
| E8 | Đánh dấu bị che (occluded) sai |

Mức lỗi: `nang` (nặng), `chinh` (đáng kể), `nhe` (nhỏ). Box đúng thì để trống `level`.

## 5. Cách điền

Trong `qc_<tên>.csv`, mỗi dòng điền 3 cột:

- `reviewer`: mã vai của bạn (`Viet`, `THung` hoặc `Long`).
- `code`: `OK` hoặc một mã E1–E8.
- `level`: `nang`, `chinh` hoặc `nhe` (nếu code không phải OK).
- `note` (tùy chọn): ghi ngắn lý do nếu cần.

Không sửa các cột khác, đặc biệt là `lot_sha256`.

## 6. Gửi lại

- Lưu file và gửi cho NHung (qua Drive hoặc commit lên nhánh của bạn nếu có git).
- Comment vào issue #7: đã kiểm bao nhiêu box, còn lại bao nhiêu, box nào khó quyết định.

## 7. Quy tắc

- Không kiểm box thuộc lô mình tự làm việc (theo phân công trong `TEAM.md`).
- Không đưa ảnh, LiDAR hay file gốc lên GitHub hoặc Drive chung.
- Box không chắc chắn thì ghi `note` và comment để NHung và người khác cùng xem, đừng tự đoán.
- Không dùng AI để điền mã. Mã phải do người kiểm quyết định sau khi nhìn box.
