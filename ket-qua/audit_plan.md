# Kế hoạch kiểm định · Nhóm VietThinhHungLong

**Ngưỡng và cách lấy mẫu của nhóm.** Ngân sách chung tối đa 40 lượt mở box. Trong checkout hiện tại chưa có lượt nào ghi trong `audit_log.csv`; nếu T1 đã mở box thuộc lo1–lo6 nhưng chưa ghi nhật ký, cập nhật cột T1 và trừ lượt tương ứng khỏi dự phòng trước khi push.

## 1. Giả thuyết (có thể bác bỏ)

- **H1 — L-Z:** Một lô có thể bị dịch cao/thấp đồng loạt nếu trung vị đáy box `z − h/2` của một class đủ mẫu lệch quá **0,25 m** so với mốc tham chiếu. Bác bỏ tín hiệu nếu mọi class có ít nhất 5 box lệch không quá 0,25 m; nếu có cờ, chỉ xác nhận lỗi lô sau khi mở box và nhìn mặt bên/đối chiếu mặt đường.
- **H2 — L-SIZE:** Một lô có thể bị co/giãn đồng loạt nếu dưới **60%** box của một class đủ mẫu nằm trong khoảng kích thước Bảng 4.3. Bác bỏ tín hiệu nếu tỷ lệ trong bảng từ 60% trở lên ở mọi class có ít nhất 5 box; box ngoại lệ rời rạc không đủ để kết luận lỗi lô.
- **H3 — L-YAW:** Có thể có hướng Cyclist bất thường nếu trong ít nhất **5 cặp** Cyclist–Car gần nhất (cùng frame, cách không quá 8 m), ít nhất **50%** Cyclist lệch yaw trên **135°** so với Car gần nhất. Bác bỏ tín hiệu nếu tỷ lệ dưới 50%; dù đạt ngưỡng, đây chỉ là dấu hiệu vì hai xe có thể đi ngược chiều. Cần xác nhận ít nhất 2 trường hợp bằng camera trước khi kết luận.
- **H4 — L-XY:** Có thể có dịch ngang đồng loạt nếu ít nhất **10 box** có từ **20 điểm LiDAR** bên trong trở lên và trung vị độ lệch XY giữa tâm box với trung vị điểm bên trong vượt **0,30 m**. Bác bỏ tín hiệu nếu độ lệch không quá 0,30 m hoặc hướng lệch không lặp lại; điểm thưa/che khuất cần kiểm tra trực quan.

Các giả thuyết áp dụng cho từng lô/class khi có đủ mẫu; **không nêu trước lô nào bị lỗi**. Mọi ngưỡng là ngưỡng sàng lọc, không tự động chứng minh lỗi. So sánh kết quả giữa các lô cùng model trước khi chốt chẩn đoán.

## 2. Thống kê sẽ tính (script)

| Chỉ số | Theo class | So với | Ngưỡng cảnh báo / cách dùng |
|---|---|---|---|
| Trung vị đáy box `z − h/2` | Mỗi class, chỉ khi `n ≥ 5` | Mốc đáy tham chiếu trong README | Lệch tuyệt đối `> 0,25 m` → dấu hiệu L-Z; mở box và đối chiếu mặt đường |
| Trung vị dài, rộng, cao; tỷ lệ box trong khoảng hợp lý | Mỗi class, chỉ khi `n ≥ 5` | Bảng kích thước 4.3 | Tỷ lệ trong bảng `< 0,60` → dấu hiệu L-SIZE |
| Góc lệch yaw Cyclist với Car gần nhất | Cặp cùng frame trong bán kính 8 m | Ngưỡng 135° | Cần `n ≥ 5`, tỷ lệ `> 135° ≥ 0,50` → dấu hiệu L-YAW; xác nhận bằng camera ít nhất 2 lần |
| Độ lệch XY giữa tâm box và trung vị điểm LiDAR trong box | Mỗi class; box có `≥ 20` điểm | Tâm box so với cụm điểm | Cần `n ≥ 10`, nếu `max(|median dx|, |median dy|) > 0,30 m` → dấu hiệu L-XY; kiểm tra hướng lệch và che khuất |
| Số/tỷ lệ cờ E do luật box phát hiện và QC ghi nhận | Theo class trong từng lô | Tổng số box của class trong lô | Ghi count/n và tỷ lệ để chọn box; script hiện phát E2/E3/E6. E6 (ít điểm) không tự chứng minh box ma; E4/E5/E8 cần xem thủ công |

Lô/class dưới ngưỡng số lượng sẽ được ghi là **chưa đủ mẫu**, không tự coi là đạt hay lỗi. So sánh mốc đáy và kích thước với các lô còn lại; dùng camera/LiDAR để phân biệt lỗi pre-label với tình huống thật.

## 3. Ngân sách tối đa 40 lần mở box

| Batch | T1 đã mở | Vòng 2: sàng lọc | Vòng 3: xác minh | Dự phòng | Tổng trần |
|---|---:|---:|---:|---:|---:|
| lo1 | 0 | 2 | 2 | 3 | 7 |
| lo2 | 0 | 2 | 2 | 3 | 7 |
| lo3 | 0 | 2 | 2 | 3 | 7 |
| lo4 | 0 | 2 | 2 | 3 | 7 |
| lo5 | 0 | 2 | 2 | 2 | 6 |
| lo6 | 0 | 2 | 2 | 2 | 6 |
| **Cộng** | **0** | **12** | **12** | **16** | **40** |

**Cách chọn:** ở vòng 2, mỗi lô mở 2 box: tối đa 2 box có độ lệch chỉ số lớn nhất (khác frame nếu có thể); nếu không có cảnh báo thì rút ngẫu nhiên có seed `VietThinhHungLong`. Sau khi sửa, vòng 3 mở ít nhất 2 box khác với box đã dùng để chẩn đoán; nếu lô không sửa, dùng 2 box ngẫu nhiên để kiểm tra cảnh báo bỏ sót. Dự phòng chỉ dùng để xác nhận cảnh báo hoặc giải quyết kết quả mơ hồ; ưu tiên tối đa 3 lượt bổ sung cho mỗi lô đang nghi lỗi. Mỗi lần mở, kể cả xem lại box, ghi một dòng `opened=Y` vào `audit_log.csv` và trừ ngân sách. Không mở quá tổng 40 lượt.

## 4. Khi nào dừng, khi nào kết luận

- Khi script gắn cờ một lô, mở 2 box sàng lọc; nếu cùng một lỗi có dấu hiệu lặp, dùng dự phòng mở thêm tối đa 3 box độc lập để xác nhận. Với L-YAW phải kiểm camera ít nhất 2 trường hợp.
- Dừng xem một lô khi đã xác nhận được cùng dạng lệch trên nhiều box và đã đủ bằng chứng để ước lượng phép sửa; hoặc khi hết hạn mức của lô/ngân sách. Không tiếp tục mở box chỉ để củng cố một kết luận đã rõ.
- Chỉ kết luận lỗi cả lô khi chỉ số vượt ngưỡng, có đủ số box theo quy tắc tương ứng, và box mở xác nhận cùng kiểu lỗi lặp lại. Ghi mã L-*, class, số đo, cỡ mẫu và so sánh với lô khác/Bảng 4.3.
- Nếu cờ không được xác nhận, chỉ một vài box sai, dữ liệu thiếu hoặc bằng chứng mâu thuẫn, ghi là chưa xác nhận/ lỗi lẻ; không kết luận lỗi cả lô. Cân nhắc Hold nếu mẫu quá nhỏ hoặc chưa đủ bằng chứng.
- Sau mọi phép sửa, chạy lại script trên tệp cuối và kiểm tra 2 box chưa dùng để chẩn đoán. Hoàn tác nếu số đo xấu đi. Quyết định Release/Hold/Rework dựa trên trạng thái sau sửa và QC, không dựa riêng vào cờ pre-label ban đầu.

## 5. Thay đổi sau khi push kế hoạch

- Chưa có. Mọi thay đổi sau khi push phải ghi `thay đổi <hh:mm>: <nội dung> vì <lý do>` tại đây; không ghi đè mất kế hoạch ban đầu.
