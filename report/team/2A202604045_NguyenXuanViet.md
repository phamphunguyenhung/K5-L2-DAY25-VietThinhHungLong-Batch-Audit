# Báo cáo cá nhân · Viet (P3)

- Bí danh: Viet
- Mã vai: P3
- Phần việc: Task 5 báo cáo lỗi model và phiếu lỗi; QC lo1 và lo4
- Issue liên quan: #5, #7, #9

## Việc đã làm

- **Task 5 (#5):** làm tiếp bản nháp `ket-qua/model_defect_report.md` và 3 phiếu `ket-qua/tickets/TK-001..003.md` của P5. Thêm box ví dụ cụ thể cho mỗi phiếu, đo từ LiDAR trên các frame có sẵn trong gói QC (lo1, lo4, lo6). Đánh dấu các số Day 24 trong bản nháp là chưa đối chiếu được, vì không có `day24/` trong repo.
- **QC (#7):** điền 16/20 box lo1 và lo4 vào `ket-qua/qc.csv`: 7 OK, 5 E2, 3 E6, 1 E3. 4 box chưa kết luận, cần nhìn camera.
- **Cách làm và giới hạn:** mã QC và box ví dụ dựa trên số liệu LiDAR (đáy box so với mặt đất, số điểm trong box, kích thước so với Bảng 4.3), có AI hỗ trợ tính. Không đưa ảnh camera hay CVAT cho AI. Tôi chưa nhìn camera, chưa mở box nào trên CVAT, chưa ghi dòng nào vào `audit_log.csv`. Vì vậy các phiếu vẫn ở trạng thái "cần thêm bằng chứng" và mã QC chỉ là tạm cho đến khi có người xem camera.

## Thay đổi đã thử ở vòng 2

Không có. Tôi không làm Task 4 (sửa lô là việc của P2), nên không thử phép sửa nào và không có chỉ số sau sửa.

## Số liệu

Trung vị đáy box trừ mốc tham chiếu (`REF_BASE`: Car −1,74; Cyclist −1,56; Pedestrian −1,46), ngưỡng cờ 0,25 m. Nguồn: `ket-qua/batch_report.json`, trước sửa. Dương nghĩa là box cao hơn mốc.

| Lô | Car | Cyclist | Pedestrian |
| --- | ---: | ---: | ---: |
| lo1 | +0,11 (n=141) | +0,38 (n=69) | +0,32 (n=9) |
| lo3 | +0,02 (n=138) | +0,01 (n=38) | −0,27 (n=7) |
| lo4 | +0,04 (n=135) | +0,42 (n=30) | −0,11 (n=5) |
| lo6 | +0,51 (n=128) | +0,67 (n=59) | +0,61 (n=5) |

lo2 và lo5 không có cờ L-Z nên báo cáo không in số này.

Lo4 Car: 0/135 box nằm trong Bảng 4.3, trung vị dài 3,54 m, cao 1,27 m.

Box ví dụ đo LiDAR (đáy box trừ mặt đất, số điểm): lo6 Car s05f41 p1 (+0,63 m, 2679 điểm), lo6 Cyclist s05f41 p22 (+0,95 m, 834 điểm), lo4 Car s03f52 p14 (3,72 × 1,44 × 1,24 m).

QC lo1 và lo4 (20 box): OK 7, E2 5, E6 3, E3 1, chưa kết luận 4.

## Exit ticket

1. **Lỗi cả lô khác lỗi một box thế nào?** Lỗi một box chỉ ảnh hưởng một vật, còn lỗi cả lô làm lệch cùng một chiều trên nhiều box. Mã L-Z: ở lo6, trung vị đáy Car là −1,23 m so với mốc −1,74 m (lệch +0,51 m, n=128), và 91/128 Car bị cờ E2. Ở lo3, trung vị Car chỉ lệch +0,02 m. Ai cũng xác minh được bằng cách chạy `python src/batch_checks.py` và đọc `median_base_car` của lo6.
2. **Bằng chứng nào để giữ hay hoàn tác một phép sửa?** Tôi chưa có phép sửa nào của mình nên chưa có số trước và sau sửa thật, và không bịa số. Cách tôi sẽ làm khi có `lo6_fixed.json` của P2: so `median_base_car` của lo6 trước (−1,23 m) với sau sửa trong `batch_report_sau_sua.json`. Giữ phép sửa nếu trung vị về trong 0,25 m quanh −1,74 m, rồi mở vài box khác (không dùng box đã chẩn đoán) và xem đáy box có chạm mặt đường trên camera không. Hoàn tác nếu số tốt lên mà các box khác vẫn lệch.
3. **Nếu lô sau sửa chỉ còn 7 box đủ điều kiện QC?** Theo `CHECKPOINTS.md`, thiếu box thì ghi `qc_shortfall`. Tôi đề xuất nhóm không Release lô đó khi chưa đủ mẫu: ghi `qc_shortfall` trong `ket-qua/decision.md` và chọn Hold hoặc Rework thay vì Release, vì 7 box chưa đủ để kết luận lô sạch. Quyết định cuối do P5 chốt.

Trạng thái: các phần số liệu và phiếu đã điền từ số đo thật; mã QC và phiếu lỗi chờ xác nhận bằng camera.
