# Báo cáo công bố orders

Trả lời năm câu R7 bằng kết quả của chính lần chạy đã nộp. Mỗi câu 3–6 câu văn, toàn báo cáo tối đa 2 trang. Nêu số đo hoặc ID, đường dẫn và cơ chế tạo kết quả.

Giữ các tiêu đề và viết câu trả lời ngay dưới dòng nguồn số liệu.

## R1 · Chất lượng và đối soát

Trên dữ liệu tích hợp, từng chiều có bao nhiêu đơn vị lỗi và action nào được áp dụng? Rule nào dùng `WARN` thay cho `HOLD`, và điều gì xảy ra nếu đổi mức? Vì sao Gold so theo nhóm? Dẫn chênh lệch O-1042.

Nguồn số liệu: `results/quality.json` (khóa `integration`), `results/integration.json`, `results/gate.json` (`hold.order_diffs`).

Q01 accuracy (độ chính xác) có 32/4.054 đơn vị lỗi và Q02 consistency (tính nhất quán) có 8/2.000, cả hai cho `HOLD`. Q03 completeness (tính đầy đủ) có 9/4.252 đơn vị lỗi và Q04 validity (tính hợp lệ) có 27/4.252, cả hai cho `QUARANTINE`. Q05 uniqueness (tính duy nhất) cảnh báo `WARN` vì 162/4.090 khóa bị trùng, còn Q06 timeliness (tính đúng hạn) cho `PASS` vì 60/4.252 lần nhận trễ vẫn để tỷ lệ đúng hạn ở 98,59%, trên ngưỡng 95%. Nếu đổi action khi vi phạm từ `WARN` sang `HOLD`, Q05 sẽ yêu cầu giữ lô ngay cả khi Silver xử lý được replay, còn Q06 chỉ yêu cầu giữ lô khi tỷ lệ đúng hạn xuống dưới 95%, nên kết quả Q06 của lô này vẫn là `PASS` và `late_receipt_notice` vẫn ghi `WARN`. Gold đối soát theo nhóm để sai lệch ở hai vùng không triệt tiêu nhau trong tổng toàn bảng. Ở nhóm NORTH ngày 03/12/2026, Silver có 2 dòng với 460.000 VND, candidate có 3 dòng với 700.000 VND và riêng O-1042 tăng từ 240.000 lên 480.000 VND.

## R2 · Nguồn đối chứng

Chỉ ra một đơn cụ thể bị Q01 bắt nhưng qua Q04. Vì sao validity chưa đủ để bảo đảm accuracy và hệ thật cần nguồn đối chứng gì?

Nguồn số liệu: `results/quarantine.jsonl` (dòng `rule_id` = `Q01`), `data/integration/order_events.jsonl` (đọc dòng theo `raw_ref`), `data/integration/payments_ledger.csv`.

Dòng cách ly Q01 có ingest ID `orders:0:816` dẫn về dòng 817 của tệp sự kiện, với khóa `(O-00141, 2)`. Sự kiện ghi 261.500 VND bằng số nguyên không âm và trạng thái `paid`, nên qua Q04. Ledger ghi 261.000 VND cho cùng khóa, cho thấy số tiền cao hơn đối chứng 500 VND dù đúng kiểu và miền giá trị. Trong hệ thực, cần nguồn đối soát độc lập như sổ giao dịch thanh toán có thể ghép với đúng phiên bản đơn.

## R3 · Hợp đồng và RACI

Giải thích ba kết quả bằng reason trong JUnit. Đề xuất version, thời gian giữ song song hai cột và người duyệt khi đổi `status` sang `order_status`. Ghi một dòng RACI từ ownership, có đúng một A. Nếu làm S2, đối chiếu với datacontract-cli.

Nguồn số liệu: `results/ci/results.xml`, `results/ci/summary.json`, `contracts/ownership.yaml`.

Đổi tên `status` ở 1.5.0 làm consumer mất cột đang đọc, nên JUnit ghi `BREAKING_REQUIRES_MAJOR`. Ở 2.0.0, ca thiếu phê duyệt ghi `MISSING_CONSUMER_APPROVAL`, còn ca đủ phê duyệt cho đúng digest và qua fixture ghi `MIGRATION_VERIFIED`. Đề xuất bản 1.5.0 giữ `status` và thêm `order_status` dưới dạng cột tùy chọn (`required: false`), vì thêm cột bắt buộc cần tăng major. Giữ hai cột song song ít nhất 30 ngày kể từ khi phát hành 1.5.0 và chỉ bỏ `status` ở 2.0.0 khi cả `revenue_dashboard`, `cancel_training_set` và `orders_agent` đã xác nhận chuyển xong và duyệt đúng digest của candidate. Theo `ownership.yaml`, `orders_owner` giữ vai trò A duy nhất, `orders_steward` và `platform_custodian` giữ vai trò R, còn `privacy_officer` cùng ba consumer giữ vai trò C.

## R4 · Lineage và độ phủ

Nêu run ID thật của `normalize_orders` và đường tới `serving.orders_agent/order_status`. Coverage 2/3 cho phép kết luận gì về view và cần sự kiện nào để xác nhận?

Nguồn số liệu: `results/lineage/deck/events.jsonl`, `results/lineage/deck/impact.json`, `results/lineage/full/impact.json`.

Trong ca deck, run ID của `normalize_orders` là `7924f02e-8cad-5692-bb04-7b3993fccb16`. Đường kỳ vọng đi từ `source.orders/status` qua `bronze.order_events/after.status`, `silver.orders/status` rồi tới `serving.orders_agent/order_status`. Deck quan sát hai cạnh cuối, nên xác nhận tác động từ Bronze tới view nhưng chỉ kết luận `POSSIBLE_IMPACT` từ nguồn. Ca full có thêm run ingest hoàn tất với facet ghi cạnh nguồn → Bronze, đưa coverage lên 3/3 và kết luận từ nguồn thành `CONFIRMED_IMPACT`.

## R5 · Quyền đọc và lưu giữ

Đối chiếu một allow và một deny theo request ID. Nêu một ca detector báo nhầm hoặc bỏ sót, hoặc ghi rõ kết quả quan sát nếu không có lỗi. Nhãn hợp đồng bảo vệ gì khi detector bỏ sót? Dựa trên Luật 91/2025/QH15 và Nghị định 356/2025/NĐ-CP, trường nào cần bảo vệ, view đáp ứng đến đâu và đề xuất giữ quarantine bao lâu? Dẫn điều khoản theo [LEGAL_NOTES](../docs/LEGAL_NOTES.md).

Nguồn số liệu: `results/audit.jsonl`, `results/access.json`, `results/pii.json` (`errors`), `docs/LEGAL_NOTES.md`.

`req-01` đọc được một dòng NORTH (`ALLOW_REGION`), còn `req-03` yêu cầu SOUTH bị `REGION_DENIED` với 0 truy vấn SQL. Điều 3 Nghị định 356/2025/NĐ-CP liệt kê họ tên (`full_name`) ở khoản 1, số điện thoại (`phone`) và số định danh cá nhân (`national_id`) ở khoản 7. Theo khoản 1 Điều 2 Luật 91/2025/QH15 và khoản 11 Điều 3 Nghị định 356, `email`, `customer_id` và nội dung `delivery_note` cũng cần được bảo vệ khi giúp xác định một cá nhân, có xét ngoại lệ tại Điều 4 của Nghị định. Nhãn `restricted` ghi mức phân loại trong hợp đồng, còn SQL của view loại họ tên, điện thoại, số định danh khỏi kết quả và che email độc lập với detector. Riêng `delivery_note` được che theo các đoạn detector tìm thấy (cả 78 đoạn PII trong fixture đều được nhận đúng, với 0 báo nhầm), nên một đoạn bị bỏ sót trong thực tế sẽ còn nguyên khi trả về. Đề xuất giữ quarantine tối đa 30 ngày để đối soát và phát lại, xóa sớm khi hoàn thành mục đích và ghi căn cứ cho ngoại lệ theo khoản 4 Điều 3 và khoản 1, 3 Điều 14 Luật 91. [Bản ký Nghị định 356, Điều 3, trang 2](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/01/356-nd.signed.pdf#page=2)
