# Báo cáo cá nhân · Day 25 · Nguyễn Xuân Việt (BẢN DỰ THẢO — chờ Viet xác nhận)

- **MSSV:** `2A202604045`
- **Nhóm:** `VietThinhHungLong` · **Lớp:** `K5-L2`
- **Bí danh / mã vai:** Viet · `P3`
- **Phần việc được giao:** Task 5 báo cáo lỗi model và phiếu lỗi (`ket-qua/model_defect_report.md`, `ket-qua/tickets/TK-001..004.md`); QC thủ công `lo1` / `lo4` (đang chờ xác nhận trên CVAT).

## 1. Việc đã làm (số liệu thật)

- Tổng hợp bảng **class × khoảng cách × lô** từ `scripts/model_tables.py` và `ket-qua/flags.csv` trên 1.060 box (bán kính ≤ 50 m).
- Đối chiếu kết quả Day 25 với điểm yếu của nhóm ở Day 24 (precision `E3` 3,4%, `E2` 16,9%, recall `E6` 0%, bỏ sót `E5` gần xe/bị che).
- Lập 4 phiếu lỗi cho đội model: `TK-001` (`lo6` L-Z), `TK-002` (`lo4` L-SIZE), `TK-003` (`Cyclist` 0–20 m E2), `TK-004` (`E6` box ma nhiều điểm và `E7` lệch tâm trên `lo2, lo3, lo5`).

## 2. Phiếu cá nhân theo chặng

| Phần | Kết luận của tôi | Dấu hiệu tôi nhìn thấy | Cần xem thêm gì, làm gì tiếp |
| --- | --- | --- | --- |
| T5 · Báo cáo lỗi model | Chỉ `lo4` (`L-SIZE`) và `lo6` (`L-Z`) là lỗi cả lô; `E6` (9/32 mẫu QC) và `E2` gần xe là lỗi lẻ / nhiễu script | `lo4` Car 48/135 E3 ở cả 3 cự ly; `lo6` Car 91/128 E2 ở cả 3 cự ly | Hoàn tất QC 11 mẫu `lo1` và 9 mẫu `lo4` trên CVAT |
| Một cảnh báo script nghi nhầm | `lo1` Cyclist 0–20 m có 17/23 (0,74) cờ E2 | Trong QC `lo5`, `p25` bị cờ E2 giả do `ground_z` nhiễu `-0,74 m` | Đối chiếu trực quan mặt đường trên CVAT khi QC `lo1` |

## 3. Exit ticket (DỰ THẢO — Viet rà soát và xác nhận)

1. **Lỗi cả lô của lô khác lỗi một box thế nào? Nêu một mã `L-*` và một số đo đủ để người khác xác minh kết luận của bạn.**
   - Lỗi một box là sai lệch rời rạc trên từng đối tượng (như 1 box ma `E6` hay 1 xe bị cụt `E3`), còn lỗi cả lô là sai lệch có hệ thống lặp lại trên cả một lớp hoặc toàn bộ lô, làm dịch chuyển phân bố so với chuẩn vật lý và các lô khác.
   - Ví dụ: **`lo6` mắc `L-Z`** với trung vị đáy box Car `-1,230 m` (lệch `+0,518 m` so với `ground_z` cục bộ, `91/128` box bị `E2`), lặp đều trên cả 6/6 frame.
2. **Sau một phép sửa, bằng chứng nào cho bạn giữ hay hoàn tác? Nêu một chỉ số trước và sau sửa, và cách xác minh trên box khác.**
   - Chỉ giữ khi chỉ số lô cải thiện rõ trên `batch_report_sau_sua.json`, độ bao phủ LiDAR tăng, không làm hỏng lớp khác, và mở lại ít nhất 2 box mới độc lập thấy khớp LiDAR/mặt đường.
   - Ví dụ `lo4` (`scale Car 1,1764706`): tỉ lệ Car trong Bảng 4.3 tăng từ `0/135 (0%)` lên `87/135 (64,4%)`, độ bao phủ LiDAR tăng từ `0,336` lên `0,895`; xác minh thêm trên `lo4 s04f27 p7` (`2.490` điểm, `4,61 × 1,85 × 1,45 m`).
3. **Nếu lô sau sửa chỉ còn 7 box đủ điều kiện QC, nhóm chọn quyết định gì và ghi ở đâu?**
   - Kiểm hết cả 7 box, chọn **`Hold`** (giữ đến `submit-d25`), và ghi trường **`"qc_shortfall"`** kèm **`"root_cause"`** vào `ket-qua/diagnosis.json` (và giải thích trong `ket-qua/decision.md`).
