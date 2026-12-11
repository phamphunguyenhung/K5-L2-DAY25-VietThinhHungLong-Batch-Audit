# Ghi chú script · VietThinhHungLong

Chạy: `python src/batch_checks.py data --out ket-qua/batch_report.json --flags ket-qua/flags.csv`

Kết quả chạy trên 6 lô: 516 box bị cờ theo luật box. Lô có cờ cả lô: lo1 (L-Z, L-SIZE), lo2 (L-SIZE), lo3 (L-Z), lo4 (L-Z, L-SIZE), lo5 (L-SIZE), lo6 (L-Z, L-SIZE). Số đo đầy đủ nằm trong terminal log, bảng theo lớp và tỉ lệ mã E.

## 1. Quy tắc cả lô bắt được gì, với ngưỡng nào

- **L-Z** (`batch_rule_base`): trung vị đáy box theo lớp so với `REF_BASE`, lệch quá 0,25 m. Ngưỡng 0,25 m là giá trị mặc định của bài, chưa khớp `audit_plan.md`.
- **L-SIZE** (`batch_rule_size`): tỉ lệ box nằm trong Bảng 4.3 dưới 0,6 (lớp có ít nhất 5 box). Ngưỡng 0,6 là đề xuất, chưa khớp `audit_plan.md`. Tín hiệu rõ nhất: lo4 Car có 0/135 box trong bảng, trung vị dài 3,54 m, cao 1,27 m (bảng: dài 3,8–5,3, cao 1,4–2,1).
- **L-YAW** (`batch_rule_yaw`): tỉ lệ Cyclist lệch yaw trên 135° so với Car gần nhất trong 8 m, cần ít nhất 5 cặp và tỉ lệ từ 0,5 trở lên. Không lô nào bị cờ. Đây chỉ là dấu hiệu, cần ảnh camera ít nhất 2 lần để xác nhận.
- **L-XY** (`batch_rule_xy`): trung vị lệch giữa tâm box và trung vị điểm LiDAR trong box, cần ít nhất 10 box có từ 20 điểm trở lên, ngưỡng 0,3 m. Không lô nào bị cờ.

## 2. Cảnh báo nhầm đã thấy hoặc nghi ngờ

- Luật E2 (đáy box lệch mặt đất quá 0,3 m) báo rất nhiều ở lo6 (Car 91/128, Cyclist 40/59). Có thể là lỗi thật của pre-label, cũng có thể do mặt đất ước lượng sai ở vùng ít điểm. Chưa kiểm chứng.
- L-YAW: người đi xe đạp đi ngược chiều xe hơi là chuyện thật. Tỉ lệ cao chỉ là lý do để mở box, không đủ kết luận.
- L-XY: điểm LiDAR bị che hoặc thưa làm trung vị lệch. Không dùng số này làm bằng chứng dịch chuyển.
- Lô ít box (ví dụ lo4 Pedestrian 5 box, lo2 Bus 2 box) không đủ để so sánh, nên luật lô bỏ qua các lớp dưới 5 box.

## 3. Script không bắt được gì, và cách bù

- Không đo được box ma hoặc box thiếu. Cách bù: mở box trong CVAT theo danh sách E6 và kiểm tra thủ công.
- Không chứng minh được dịch chuyển ngang chỉ bằng luật XY. Cách bù: xem ảnh camera và đối chiếu với điểm LiDAR.
- Ngưỡng hiện tại là giá trị đề xuất. Cần đưa đúng ngưỡng đã đăng ký vào `audit_plan.md` trước khi chạy lần cuối.
- Chưa so sánh chéo đầy đủ giữa các lô. Luật lô hiện chỉ nhìn một lô tại một thời điểm.
