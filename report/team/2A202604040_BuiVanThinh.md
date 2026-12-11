# Báo cáo cá nhân · Day 25 · Bùi Văn Thịnh (BẢN DỰ THẢO — chờ Thinh xác nhận)

- **MSSV:** `2A202604040`
- **Nhóm:** `VietThinhHungLong` · **Lớp:** `K5-L2`
- **Bí danh / mã vai:** Thinh · `P2`
- **Phần việc được giao:** Task 2 kế hoạch (`ket-qua/audit_plan.md`, issue #2) và Task 4 mở box kiểm sâu, sửa lô và xác minh sau sửa (`audit_log.csv`, `fix_log.csv`, `lo4_fixed.json`, `lo6_fixed.json`, issue #4).

## 1. Việc đã làm (số liệu thật)

- **Task 2 (`ket-qua/audit_plan.md`):** Lập 4 giả thuyết có thể bác bỏ (`L-Z`, `L-SIZE`, `L-YAW`, `L-XY`) và phân bổ trần ngân sách 40 lượt mở box cho 6 lô.
- **Task 4 (`ket-qua/audit_log.csv`, `ket-qua/fix_log.csv`):**
  - Mở tổng cộng **18/40** lượt (còn dư **22** lượt): `lo1` (2), `lo2` (2), `lo3` (2), `lo4` (4), `lo5` (2), `lo6` (6).
  - Xác nhận **`lo4` (`L-SIZE` Car)** qua `s03f52 p30` và `s04f07 p8`, áp dụng `scale Car 1,1764706` (`--keep-base`) → `ket-qua/lo4_fixed.json`, và xác minh sau sửa trên 2 box độc lập (`s04f27 p7`, `s05f09 p5`).
  - Xác nhận **`lo6` (`L-Z` all)** qua `s01f43 p10` (`+0,53 m`) và `s05f41 p1` (`+0,63 m`), áp dụng `dz = -0,60 m` → `ket-qua/lo6_fixed.json`, và xác minh sau sửa trên 2 box độc lập (`s03f57 p34` chênh `+0,00 m`, `s01f56 p6` chênh `+0,01 m`).
  - Kết luận `lo1`, `lo2`, `lo3`, `lo5` không có lỗi cả lô sau khi đối chiếu box mở và `ground_z`.

## 2. Phiếu cá nhân theo chặng

| Phần | Kết luận của tôi | Dấu hiệu tôi nhìn thấy | Cần xem thêm gì, làm gì tiếp |
| --- | --- | --- | --- |
| T2 · Kế hoạch | Giữ nguyên ngưỡng và ngân sách 40 lượt | Tổng đã dùng `18/40` | Không phát sinh thay đổi |
| T4 · Vòng 2 (mở & sửa) | `lo4` (`L-SIZE`) và `lo6` (`L-Z`) là 2 lô lỗi thật | `lo4` `0/135` Bảng 4.3; `lo6` lệch dương `+0,53..+0,63 m` | Hoàn tất QC trên `lo4_fixed.json` và `lo6_fixed.json` |
| T4 · Vòng 3 (xác minh) | Cả 2 phép sửa đều cải thiện rõ rệt | `lo4` `87/135` vào bảng, `cov` `0,895`; `lo6` `base_err` về `-0,082 m` | Chờ chốt `lock-d25` |

## 3. Exit ticket (DỰ THẢO — Thinh rà soát và xác nhận)

1. **Lỗi cả lô của lô khác lỗi một box thế nào? Nêu một mã `L-*` và một số đo đủ để người khác xác minh kết luận của bạn.**
   - Lỗi một box chỉ xảy ra đơn lẻ trên từng đối tượng (như `lo1 s04f15 p4` lệch đáy đơn lẻ), không lặp đồng loạt; lỗi cả lô lặp cùng chiều trên cả một lớp hoặc cả lô.
   - Ví dụ **`lo4` (`L-SIZE`)**: `0/135` Car nằm trong Bảng 4.3, trung vị `3,540 × 1,486 × 1,274 m` (nhỏ hơn `~0,85×` các lô khác).
2. **Sau một phép sửa, bằng chứng nào cho bạn giữ hay hoàn tác? Nêu một chỉ số trước và sau sửa, và cách xác minh trên box khác.**
   - Dựa vào `batch_report_sau_sua.json` (chỉ số lô hết lệch, không hỏng lớp khác) và mở lại ít nhất 2 box chưa dùng để chẩn đoán.
   - Ví dụ **`lo6` (`dz = -0,60 m`)**: trung vị đáy Car đổi từ `-1,23 m` (lệch `+0,52 m`) về `-1,83 m` (lệch `-0,08 m`), tỉ lệ `E2` giảm từ `77,8%` xuống `35,0%`; xác minh trên `s03f57 p34` (chênh `+0,00 m`) và `s01f56 p6` (`+0,01 m`).
3. **Nếu lô sau sửa chỉ còn 7 box đủ điều kiện QC, nhóm chọn quyết định gì và ghi ở đâu?**
   - Kiểm hết 7 box, chọn **`Hold`** (giữ đến `submit-d25`), ghi `"qc_shortfall"` và `"root_cause"` vào `ket-qua/diagnosis.json`, nêu lý do trong `ket-qua/decision.md`.
