# SceneForge .201 — giảm khựng do đồng bộ dữ liệu

Báo cáo sau .200: đứng ở “Đang hoàn tất đồng bộ kho dự án”, nhập video cũng khựng. Mã ở bước này chờ ghi bản đối chiếu và có thể chờ checkpoint quét lại toàn bộ bản nháp. Chưa có profile Windows của người dùng để khẳng định duy nhất một nguyên nhân.

## Thay đổi

- Canonical JSON, clone JSON, serialize body lưu và so sánh snapshot lớn chạy trong Web Worker cục bộ. Worker không gọi mạng hoặc AI. Traversal encode/decode nhường luồng giao diện theo ngân sách thời gian, tránh chuỗi microtask dài ngăn vẽ.
- Baseline snapshot có marker revision ghi cùng transaction. Mở lại cùng revision không viết lại cả baseline; bản cũ được kiểm tra revision trước khi tạo marker. Cache mở/transaction quá lâu được hủy an toàn, không chặn mở app mãi. Cache này không thay thế dữ liệu dự án.
- Nhật ký khóa IDB thay đổi có library ID, revision và trạng thái fullScan. Chỉ dùng khi khớp dữ liệu nền và hợp lệ. Nhật ký thiếu/hỏng/khác revision quay về quét đầy đủ. Không suy ra file giống nhau từ tên, kích thước hoặc ngày sửa.
- Với kho có dữ liệu đã đối chiếu được, pending checkpoint không chặn màn hình khởi động; bản nháp vẫn nằm trong IDB. Trạng thái dirty, Lưu, close flush và kiểm tra revision/xung đột giữ nguyên. Nhập/chỉnh sửa vẫn có autosave.
- CPU result cache không lặp lại technical analysis đã có đầy đủ tại từng `scene.cpu.local_scene_analysis`. Với dự án cũ chỉ bỏ cache khi nội dung canonical khớp hoàn toàn; dữ liệu khác giữ cả hai. JSON kỹ thuật chi tiết lấy từ cảnh, không mất sample. Pipeline Local mới lưu một bản technical analysis ngay từ đầu.
- Chuẩn bị draft async được đăng ký vào danh sách flush và xếp hàng cùng transaction IDB. Metadata và media được chụp cùng thời điểm; phản hồi worker cũ không ghi đè chỉnh sửa mới.
- Không sửa model/API tạo nội dung, template V6.1, backend OpenCV hoặc các bộ kết nối Gemini/Flow.

## Số đo giao diện

Fixture 120.000 sample kỹ thuật tổng khoảng 24 MB, đi qua hàm checkpoint thật trong shell. HTTP kho giả lập để so sánh tải UI; không đo throughput SQLite/ổ cứng thực. Hai lượt chạy tuần tự Chromium/Linux, không phải số đo Windows.

| Chỉ số | .200 | .201 |
|---|---:|---:|
| Tổng checkpoint | 20.98s | 23.36s |
| Khoảng ngừng heartbeat lớn nhất | 1321.3ms | 511.4ms |

UI bớt khựng, nhưng tổng thời gian fixture này tăng nhẹ do nhường luồng và chuyển dữ liệu sang worker. Chưa tuyên bố hết lag hoặc lưu nhanh hơn trên máy người dùng. Clone/IDB/parse dữ liệu lớn vẫn có thể tạo khoảng ngừng ngắn.

## Kiểm tra an toàn

- MP4 thực 587.630 byte qua nạp kho → sửa metadata → mở lại: giữ sửa đổi, 0 lần tải lại video không đổi, 0 lần ghi lại baseline không đổi. Đây là kiểm tra lưu/mở video, không phải benchmark toàn bộ nhập/phân tích video trên Windows.
- Chỉ compact technical analysis giống hoàn toàn; dữ liệu khác không bị bỏ.
- Hàm ghi draft thật: hai lần ghi với text và Blob khác nhau, worker cũ chậm vẫn giữ đúng thứ tự; close thấy cả giai đoạn chuẩn bị, bản cuối chứa text/media mới.
- Hồi quy mất phản hồi lưu, receipt khi mở lại, gộp dự án khác nhau, xung đột cùng trường và sao lưu trước khôi phục đều qua. Deferred startup checkpoint được chờ rõ trong kiểm tra cần xác nhận durable save.
- UI Local dùng kết quả CPU thật: ID/lời/prompt tay/lượt AI cũ còn nguyên, Local không gọi provider khi viết prompt; V6.1 16 tổ hợp/37 khối vẫn khớp.
- Khởi động bình thường và GET kho bị treo được thử ở cả index/studio.
- Payload chỉ đổi ba HTML so .200. Backend Local, V6.1 nguyên văn, bộ kết nối native/Flow khớp byte, manifest/hash được kiểm tra. Bộ cập nhật sao lưu tệp chương trình, không xóa dữ liệu.

## Giới hạn và dùng thử

Chưa chạy Windows GUI/EXE hoặc profile kho người dùng. Lần mở đầu với dữ liệu cũ không có nhật ký dirty vẫn cần quét đầy đủ để không bỏ mất chỉnh sửa. Không xóa cache/thư viện để né đồng bộ. Nếu còn khựng, cần ảnh trạng thái cụ thể và log/profile máy thật để xác định bước còn lại; không suy ra OpenCV đang chạy chỉ từ màn hình đồng bộ.

Thoát hẳn app và khay hệ thống, cài .201 vào thư mục bản .62 trở lên, mở lại. Giữ Local Analyzer và dữ liệu hiện có.

[Số đo UI](../diagnostics/storage-v201/ui-heartbeat.json) · [MP4/journal](../diagnostics/storage-v201/incremental-reload.json) · [Payload](../diagnostics/storage-v201/package-verification.json)
