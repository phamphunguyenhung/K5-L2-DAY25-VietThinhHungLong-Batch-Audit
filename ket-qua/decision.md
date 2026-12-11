# Quyết định 6 lô · Nhóm VietThinhHungLong

- **Seed rút mẫu QC:** `random.seed("VietThinhHungLong")` (lệnh `python scripts/qc_sample.py draw data --group VietThinhHungLong --fixed ket-qua --out ket-qua/qc.csv`).
- **Ngân sách mở box đã dùng:** **18/40** lượt (`audit_log.csv`, còn dư **22** lượt; `lo1`: 2, `lo2`: 2, `lo3`: 2, `lo4`: 4, `lo5`: 2, `lo6`: 6).
- **Trạng thái QC thủ công:** Đã hoàn thành **60/60** mẫu hợp lệ (`lo1`: 11/11 bởi `P3`; `lo2`: 10/10 bởi `P1`, `P2`; `lo3`: 11/11 bởi `P1`, `P2`; `lo4`: 9/9 bởi `P1`; `lo5`: 11/11 bởi `P4`; `lo6`: 8/8 bởi `P1`). Kết quả Auto-QC (`local/qc_suggestions.csv`) chỉ dùng để gợi ý, **không** đưa vào `ket-qua/qc.csv`.

## 1. So sánh trước và sau sửa (6 lô, 1.060 box trong bán kính 50 m)

| Lô | Số box | Lỗi cả lô thực tế | Phép sửa áp dụng | Chỉ số trước sửa | Chỉ số sau sửa | QC (đã kiểm) | Quyết định hiện tại |
| --- | ---: | --- | --- | --- | --- | --- | --- |
| `lo1` | 219 | `L-NONE` | Không | Car `base_err=+0,068 m`, `in_tab=0,574` | Giữ nguyên | 11/11 (2 E2, 1 E4, 6 E6, 2 E7) | **Release** |
| `lo2` | 114 | `L-NONE` | Không | Car `l=4,386 m`, `cov=0,894` | Giữ nguyên | 10/10 (5 OK, 2 E3, 3 E6) | **Release** |
| `lo3` | 183 | `L-NONE` | Không | Car `base_err=+0,049 m`, `cov=0,857` | Giữ nguyên | 11/11 (4 OK, 3 E3, 1 E4, 2 E6, 1 E7) | **Release** |
| `lo4` | 170 | `L-SIZE` (Car) | `scale Car 1,1764706` (giữ đáy) | `0/135` B4.3, `l=3,540 m`, `cov=0,336` | `87/135 (64,4%)` B4.3, `l=4,165 m`, `cov=0,895` | 9/9 (2 OK, 1 E3, 6 E6) | **Release** |
| `lo5` | 182 | `L-NONE` | Không | Car `l=4,116 m`, `base_err=+0,143 m` | Giữ nguyên | 11/11 (6 OK, 2 E2, 1 E3, 2 E6) | **Release** |
| `lo6` | 192 | `L-Z` (all) | `dz = -0,60 m` | `base_err=+0,518 m`, E2 `77,8%` | `base_err=-0,082 m`, E2 `43,8%` | 8/8 (2 OK, 4 E6, 2 E8) | **Release** |

## 2. Lý do từng quyết định

- **`lo1`, `lo2`, `lo3`, `lo5` → `Release`:** Không có lỗi hệ thống cả lô (`L-NONE`). QC thủ công đã đủ `≥ 8` mẫu mỗi lô (`11`, `10`, `11`, `11`). Các lỗi `E6` (box ma) và `E2`/`E3`/`E4`/`E7` phát hiện trong QC là lỗi lẻ đặc trưng của model PointPillars (đã lập phiếu `TK-004`), không phải lỗi cả lô.
- **`lo4`, `lo6` → `Release`:** Phép sửa hình học (`lo4`: `scale Car 1,1764706`, `lo6`: `dz = -0,60 m`) đã khắc phục triệt để lỗi cả lô sau sửa (`audit_log.csv` + `batch_checks.py`), và QC thủ công trên tệp `_fixed.json` đã hoàn tất hợp lệ (`lo4`: 9/9, `lo6`: 8/8), không còn lỗi hệ thống `L-*`.
