# Báo cáo lỗi model · NHÁP (Viet, chờ xác nhận bằng CVAT)

Trạng thái: nháp từ số liệu. Mọi ticket đều ở mức "cần thêm bằng chứng" cho đến khi có người nhìn box trên CVAT.

## 1. Bảng lớp × khoảng cách × lô (số box, số cờ E2, E3, E6)

Nguồn: `scripts/model_tables.py` đọc `data/` và `ket-qua/flags.csv`. Bảng đầy đủ là đầu ra của lệnh đó. Dưới đây là các ô đáng chú ý.

| Lô | Lớp | Khoảng cách | Số box | E2 | Tỉ lệ E2 | E3 | E6 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| lo6 | Car | 0–20 m | 51 | 43 | 0,84 | 0 | 2 |
| lo6 | Car | 20–35 m | 46 | 28 | 0,61 | 0 | 2 |
| lo6 | Car | 35–50 m | 31 | 20 | 0,65 | 0 | 4 |
| lo6 | Cyclist | 0–20 m | 18 | 18 | 1,00 | 0 | 0 |
| lo6 | Cyclist | 20–35 m | 29 | 18 | 0,62 | 0 | 0 |
| lo4 | Car | 0–20 m | 47 | 14 | 0,30 | 21 | 2 |
| lo4 | Car | 20–35 m | 49 | 13 | 0,27 | 16 | 3 |
| lo4 | Car | 35–50 m | 39 | 9 | 0,23 | 11 | 4 |
| lo1 | Cyclist | 0–20 m | 23 | 17 | 0,74 | 0 | 0 |
| lo1 | Car | 20–35 m | 60 | 24 | 0,40 | 1 | 7 |
| lo5 | Car | 20–35 m | 40 | 13 | 0,33 | 0 | 8 |

Đọc bảng: lỗi E2 ở lo6 xuất hiện ở mọi khoảng cách, không chỉ gần xe. Lỗi E3 của lo4 cũng xuất hiện ở mọi khoảng cách. Đây là dấu hiệu lỗi cả lô, không phải lỗi lẻ.

## 2. Lỗi cả lô và lỗi lẻ

**Lỗi cả lô (nghi ngờ, chưa xác nhận):**
- **L-Z / E2 ở lo6:** 91/128 box Car và 40/59 box Cyclist bị cờ E2. Tỉ lệ cao ở mọi khoảng cách. Xem ticket TK-001.
- **L-SIZE ở lo4:** 48/135 box Car bị cờ E3. Trung vị dài 3,54 m, cao 1,27 m, dưới Bảng 4.3. Xem ticket TK-002.

**Lỗi lẻ hoặc chưa rõ:**
- **Cyclist gần xe (0–20 m):** lo1 17/23, lo6 18/18 bị E2. Có thể là lỗi model, cũng có thể là cờ nhiễu. Xem TK-003.

## 3. So với điểm yếu của Day 24

Số của Day 24 lấy từ `day24/ket-qua/script_report.md` và `day24/ket-qua/bai_hoc_vong1.md`.

**Chưa kiểm chứng (Viet, 11/12):** thư mục `day24/` không có trong repo này, nên các số Day 24 dưới đây chưa đối chiếu được với nguồn. Cần nhóm đối chiếu với bài Day 24 của mình trước khi nộp.

1. **Cờ E3 của script ở Day 24 có precision 3,4%** (1/29). Ở Day 25, lô 4 có 48 cờ E3 trên xe, nên cần kiểm xem đây có phải cờ đúng không trước khi kết luận. Đây là chỗ dễ nhầm nhất.
2. **Day 24 ghi nhận pre-label bỏ sót vật gần xe ego hoặc bị che** (bài học 6). Ở Day 25, box Cyclist gần xe (0–20 m) bị cờ E2 nhiều. Chưa rõ là lỗi tương tự hay không.
3. **Day 24 ghi nhận E6 có recall 0%** (0/11), tức script không bắt được box ma. Ở Day 25, E6 chỉ có vài trường hợp, nên chưa đủ dữ liệu để so.

## 4. Giả thuyết nguyên nhân gốc

| Giả thuyết | Bằng chứng hiện có | Độ tin cậy |
| --- | --- | --- |
| Pre-label của lo6 đặt đáy box cao hơn mặt đất (lỗi độ cao cả lô) | E2 ở mọi khoảng cách, 7/7 box có mặt đất lệch dương (số của Long trong issue #7) | Trung bình |
| Pre-label của lo4 đặt kích thước Car nhỏ hơn bảng | Trung vị dài 3,54 m, cao 1,27 m | Trung bình |
| Cờ E2 gần xe là cờ nhiễu của script | Day 24 có precision E2 16,9% | Thấp đến trung bình, cần kiểm |

## 5. Đề nghị cho đội model

1. Kiểm lại quy tắc đặt đáy box trên lo6 (TK-001).
2. Kiểm lại kích thước Car trong tập lo4 (TK-002).
3. Trước khi sửa script, kiểm cờ E2 gần xe trên camera để tách lỗi thật và cờ nhiễu (TK-003).

## 5b. Số đo LiDAR bổ sung (Viet, chưa mở CVAT)

Đo trên frame có LiDAR trong gói QC (6 frame mỗi lô), đáy box trừ mặt đất ước lượng, dương = box cao hơn đất:

| Lô | Lớp | Ví dụ box (khoảng cách, lệch, số điểm) |
| --- | --- | --- |
| lo6 | Car | s05f41 p1 (4,5 m, +0,63 m, 2679); s04f47 p8 (7,6 m, +0,60 m, 2380); s01f43 p19 (6,4 m, +0,56 m, 2132) |
| lo6 | Cyclist | s05f41 p22 (6,2 m, +0,95 m, 834); s03f57 p23 (12,1 m, +0,85 m, 386) |
| lo1 | Cyclist | s01f29 p37 (8,7 m, +0,49 m, 434); s03f49 p21 (14,2 m, +0,62 m, 249) |
| lo4 | Cyclist | s03f52 p17 (14,2 m, +0,83 m, 273); p6 (12,6 m, +0,66 m, 242) |
| lo4 | Car (E3) | s03f52 p14 (3,72 × 1,44 × 1,24 m); s02f06 p20 (3,72 × 1,43 × 1,21 m) |

Lệch dương đều, nhất quán ở lo6, ủng hộ giả thuyết lỗi độ cao cả lô. Chưa nhìn camera nên chưa xác nhận.

## 6. Việc còn lại

- Mở box trên CVAT để xác nhận từng ticket. Mỗi lần mở ghi một dòng vào `audit_log.csv`.
- Điền lại bảng này sau khi Task 4 (Thinh) có số liệu sau sửa.
