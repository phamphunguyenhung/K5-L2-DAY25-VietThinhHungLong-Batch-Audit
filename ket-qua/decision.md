# Quyết định 6 lô · Nhóm VietThinhHungLong

- **Seed rút mẫu QC:** `random.seed("VietThinhHungLong")` (lệnh `python scripts/qc_sample.py draw data --group VietThinhHungLong --fixed ket-qua --out ket-qua/qc.csv`).
- **Ngân sách mở box đã dùng:** **18/40** lượt (`audit_log.csv`, còn dư **22** lượt; `lo1`: 2, `lo2`: 2, `lo3`: 2, `lo4`: 4, `lo5`: 2, `lo6`: 6).
- **Trạng thái QC thủ công:** Đã hoàn thành **32/60** mẫu hợp lệ (`lo2`: 10/10 bởi `P1`, `lo3`: 11/11 bởi `P1`, `lo5`: 11/11 bởi `P4`). Còn **28/60** mẫu cần người kiểm xác nhận trực tiếp trên CVAT (`lo1`: 11, `lo4`: 9, `lo6`: 8). Kết quả Auto-QC (`local/qc_suggestions.csv`) chỉ dùng để gợi ý, **không** đưa vào `ket-qua/qc.csv`.

## 1. So sánh trước và sau sửa (6 lô, 1.060 box trong bán kính 50 m)

| Lô | Số box | Lỗi cả lô thực tế | Phép sửa áp dụng | Chỉ số trước sửa | Chỉ số sau sửa | QC (đã kiểm) | Quyết định hiện tại |
| --- | ---: | --- | --- | --- | --- | --- | --- |
| `lo1` | 219 | `L-NONE` | Không | Car `base_err=+0,068 m`, `in_tab=0,574` | Giữ nguyên | 0/11 | **Hold** (`quy trình`: chờ QC) |
| `lo2` | 114 | `L-NONE` | Không | Car `l=4,386 m`, `cov=0,894` | Giữ nguyên | 10/10 (5 OK, 3 E6, 2 E3) | **Release** |
| `lo3` | 183 | `L-NONE` | Không | Car `base_err=+0,049 m`, `cov=0,857` | Giữ nguyên | 11/11 (4 OK, 4 E6, 2 E3, 1 E7) | **Release** |
| `lo4` | 170 | `L-SIZE` (Car) | `scale Car 1,1764706` (giữ đáy) | `0/135` B4.3, `l=3,540 m`, `cov=0,336` | `87/135 (64,4%)` B4.3, `l=4,165 m`, `cov=0,895` | 0/9 | **Hold** (`quy trình`: đã sửa đạt, chờ QC) |
| `lo5` | 182 | `L-NONE` | Không | Car `l=4,116 m`, `base_err=+0,143 m` | Giữ nguyên | 11/11 (5 OK, 2 E6, 2 E2, 1 E3) | **Release** |
| `lo6` | 192 | `L-Z` (all) | `dz = -0,60 m` | `base_err=+0,518 m`, E2 `77,8%` | `base_err=-0,082 m`, E2 `35,0%` | 0/8 | **Hold** (`quy trình`: đã sửa đạt, chờ QC) |

## 2. Lý do từng quyết định

- **`lo2`, `lo3`, `lo5` → `Release`:** Cả ba lô không có lỗi hệ thống cả lô (`L-NONE`). QC thủ công đã đủ `≥ 8` mẫu mỗi lô (`10`, `11`, `11`). Các lỗi `E6` (box ma) và `E3`/`E7` phát hiện trong QC là lỗi lẻ đặc trưng của model PointPillars (đã lập phiếu `TK-004`), không phải lỗi cả lô.
- **`lo4`, `lo6` → `Hold` (tạm giữ do `quy trình`):** Về mặt hình học và kiểm tra xác minh sau sửa (`audit_log.csv`), cả `lo4` (`scale Car 1,1764706`) và `lo6` (`dz = -0,60 m`) đều đã khắc phục triệt để lỗi cả lô. Tuy nhiên do chưa hoàn tất 9 mẫu QC (`lo4`) và 8 mẫu QC (`lo6`) trên tệp `_fixed.json`, nhóm tạm giữ `Hold` (và sẽ chuyển sang `Release` ngay khi thành viên xác nhận xong trên CVAT trước `lock-d25`).
- **`lo1` → `Hold` (tạm giữ do `quy trình`):** Phân tích hình học cho thấy không có lỗi cả lô (cờ `L-Z` của script là nhiễu do nền đường dốc, `base_err` cục bộ chỉ `+0,068 m`), nhưng chưa có 11 mẫu QC xác nhận trực quan.
