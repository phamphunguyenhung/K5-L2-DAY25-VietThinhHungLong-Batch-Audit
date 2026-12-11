# Báo cáo nhóm · Day 25 · VietThinhHungLong

- **Mã nhóm:** `VietThinhHungLong` · **Lớp:** `K5-L2`
- **Fork Public:** https://github.com/phamphunguyenhung/K5-L2-DAY25-VietThinhHungLong-Batch-Audit
- **Phân công:** Xem chi tiết trong [TEAM.md](../../TEAM.md) (`P1` THung, `P2` Thinh, `P3` Viet, `P4` Long, `P5` NHung).
- **Ngân sách audit đã dùng:** **18/40** lượt (`ket-qua/audit_log.csv`, còn dư 22 lượt).

## 1. Tổng hợp 6 lô (1.092 box tổng, 1.060 box trong bán kính 50 m)

| Lô | Số box (≤50m) | Chẩn đoán ban đầu | Phép sửa giữ lại | Trước → Sau sửa | QC (thủ công) | Quyết định (`diagnosis.json`) |
| --- | ---: | --- | --- | --- | --- | --- |
| `lo1` | 219 | `L-NONE` (cờ `L-Z` là nhiễu nền dốc) | Không | `base_err` Car `+0,068 m` | 11/11 (`P3`: 2 E2, 1 E4, 6 E6, 2 E7) | **Release** |
| `lo2` | 114 | `L-NONE` | Không | Car `l=4,386 m`, `cov=0,894` | 10/10 (`P1, P2`: 5 OK, 2 E3, 3 E6) | **Release** |
| `lo3` | 183 | `L-NONE` (cờ `L-Z` Ped `n=7` là nhiễu) | Không | `base_err` Ped `+0,005 m` | 11/11 (`P1, P2`: 4 OK, 3 E3, 1 E4, 2 E6, 1 E7) | **Release** |
| `lo4` | 170 | **`L-SIZE` (Car)** | `scale Car 1,1764706` (`--keep-base`) | Bảng 4.3: `0/135 → 87/135 (64,4%)`; `cov: 0,336 → 0,895` | 9/9 (`P1`: 2 OK, 1 E3, 6 E6) | **Release** |
| `lo5` | 182 | `L-NONE` | Không | Car `l=4,116 m`, `cov=0,842` | 11/11 (`P4`: 6 OK, 2 E2, 1 E3, 2 E6) | **Release** |
| `lo6` | 192 | **`L-Z` (all)** | `dz = -0,60 m` | `base_err` Car `+0,518 → -0,082 m`; E2 `77,8% → 43,8%` | 8/8 (`P1`: 2 OK, 4 E6, 2 E8) | **Release** |

## 2. Dẫn chứng trong thư mục bài nộp (`ket-qua/`)

- **T1:** [`prelabel_report.md`](../../ket-qua/prelabel_report.md) — Đo trên `s04f00` (Day 24): tiết kiệm `49,5%` công tới chuẩn Day 24 v1 (`10,1` vs `20`); `69,3%` công sửa đến từ `6` vật thật bỏ sót (`E5`).
- **T2:** [`audit_plan.md`](../../ket-qua/audit_plan.md) — Kế hoạch 4 giả thuyết và trần 40 lượt soi.
- **T3:** [`src/batch_checks.py`](../../src/batch_checks.py), [`batch_report.json`](../../ket-qua/batch_report.json), [`flags.csv`](../../ket-qua/flags.csv), [`script_note.md`](../../ket-qua/script_note.md).
- **T4:** [`audit_log.csv`](../../ket-qua/audit_log.csv) (`18` lượt), [`fix_log.csv`](../../ket-qua/fix_log.csv), [`lo4_fixed.json`](../../ket-qua/lo4_fixed.json), [`lo6_fixed.json`](../../ket-qua/lo6_fixed.json), [`batch_report_sau_sua.json`](../../ket-qua/batch_report_sau_sua.json).
- **T5:** [`model_defect_report.md`](../../ket-qua/model_defect_report.md) và 4 phiếu lỗi [`TK-001`](../../ket-qua/tickets/TK-001.md)–[`TK-004`](../../ket-qua/tickets/TK-004.md).
- **T6:** [`qc.csv`](../../ket-qua/qc.csv) (`60/60` đã kiểm hợp lệ), [`diagnosis.json`](../../ket-qua/diagnosis.json), [`decision.md`](../../ket-qua/decision.md).

## 3. Kết luận phản biện và điều nhóm có thể bỏ sót

- Nhóm giữ nguyên quy trình chỉ sửa lô khi có đồng thời tín hiệu thống kê và xác nhận trực quan trên LiDAR (`lo4`, `lo6`), không sửa mù các cờ giả của script (`lo1`, `lo3`).
- **Trạng thái hoàn tất trước `lock-d25`:** Đã hoàn tất **60/60** mẫu QC thủ công hợp lệ (cả 6 lô đều đủ mẫu và chuyển `Release`), cập nhật đồng bộ `diagnosis.json`/`decision.md`/`team_slides.html` và xuất `ket-qua/present.pdf`; tiếp tục cập nhật phần đối chiếu sau T7–T8.
