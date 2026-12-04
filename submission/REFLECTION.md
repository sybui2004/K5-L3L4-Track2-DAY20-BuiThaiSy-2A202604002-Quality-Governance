# Phản tư kỹ thuật

| Nội dung | Ghi nhận |
|---|---|
| Một quyết định kỹ thuật đã đổi sau phép kiểm. Ghi tên phép kiểm và thay đổi. | Ở bước baseline, hai lần nhận cùng phiên bản của đơn O-1042 khiến Gold cộng 240.000 VND hai lần thành 480.000 VND. Sang CP2, Silver nhóm các lần nhận theo `(order_id, source_seq)` và chỉ giữ lần đầu khi nội dung nghiệp vụ giống nhau. Phép kiểm `test_replay_keeps_one_row` xác nhận Silver giữ một dòng trị giá 240.000 VND và ghi nhận `i-003` là lần giao lại. |
| Một giới hạn còn lại và tình huống ảnh hưởng đến kết quả. | Cổng Gold so số dòng và tổng tiền theo nhóm. Nếu hai đơn trong cùng nhóm lệch +10.000 và −10.000 VND, số dòng và tổng nhóm vẫn khớp; khi các điều kiện còn lại đều đạt, cổng cho PUBLISH. |
| Mức dùng AI theo RULES, công cụ và phần đã dùng nếu có, cùng cách tự kiểm. | Codex check lại xem đã pass được các CP chưa, chỉ ra điểm cần cải thiện, nhờ Claude check lại các điểm Codex gợi ý. |
