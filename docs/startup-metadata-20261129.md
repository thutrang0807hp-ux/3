# SceneForge .200 — đường khởi động kho dữ liệu

Triệu chứng được báo: app đứng ở “Đang kết nối kho dữ liệu trên máy” hơn ba phút. Ảnh chưa phân biệt được đang chờ HTTP, IndexedDB, so sánh hoặc nạp tư liệu. Chưa có log máy người dùng để xác nhận nguyên nhân.

## Thay đổi

- Thêm GET `library/status?startup=1`: chỉ đọc revision và root từ metadata, không gọi full status, không duyệt đường dẫn/stat từng asset hay thư mục sao lưu. Trạng thái đầy đủ trong Cài đặt giữ nguyên.
- Hai shell index/studio dùng endpoint nhẹ khi mở. Timeout chỉ cho GET trạng thái (15 giây) và snapshot metadata (30 giây), bao gồm đọc body. Abort không tự retry, không rơi sang chế độ bỏ qua kho nếu lỗi.
- Hiển thị bước đọc metadata, mở IndexedDB, đối chiếu, nạp tư liệu và hoàn tất đồng bộ. IndexedDB bị chặn bởi cửa sổ cũ có thông báo riêng; open quá 15 giây báo lỗi và đóng handle nếu nó đến muộn.
- Lỗi boot có nút tải lại. Không timeout cả tiến trình đồng bộ để tránh công việc đang ghi tiếp chạy sau khi giao diện bỏ qua.
- Guard phần danh sách dọn kho tùy chọn: studio không có danh sách này, trước đây module dùng chung gây ReferenceError. Phần đồng bộ và thao tác kho không bị bỏ qua.
- Không sửa Local Scene Analyzer, V6.1, API tạo ảnh/video hoặc dữ liệu người dùng.

## Kiểm thử

- SQLite/ASGI thực: endpoint startup khoảng 0,004 giây trong fixture nhỏ Linux; không gọi full status/read_asset_path/backups. Trạng thái đầy đủ còn assetBytes/missingAssets. Dữ liệu SQLite trước/sau không đổi. Đây không phải benchmark tốc độ mở kho người dùng.
- Chromium hai shell: yêu cầu status bị treo → báo lỗi sau 15 giây, chưa app-ready, không có POST hoặc bỏ qua bảo vệ kho, có nút thử lại.
- Chromium hai shell: khởi động chậm có chủ đích rồi phản hồi → mở bình thường, điều hướng chờ đúng, không có JS exception.
- Đồng bộ hồi quy: mất phản hồi commit giữ chỉnh sửa mới, nhận receipt khi mở lại, gộp dự án độc lập, xung đột cùng trường giữ cả hai bản và yêu cầu sao lưu trước khôi phục.
- Payload so .199: chỉ index.html, studio.html, library_api.py đổi. Các module analyzer, prompt V6.1, bộ kết nối native/Flow khớp byte. Có kiểm tra manifest và SHA-256.

Chưa chạy GUI/bộ cài trên Windows, chưa tái hiện thư viện người dùng. Sửa phần quét không cần thiết và khả năng chờ không rõ nguyên nhân; không khẳng định đây là nguyên nhân duy nhất của báo cáo. Nạp tư liệu hoặc đối chiếu dữ liệu lớn vẫn có thể mất thời gian, lúc đó thông báo mới giúp xác định bước tiếp theo.

## Cài đặt

Thoát app hoàn toàn gồm khay hệ thống, cập nhật đúng thư mục bản .62 trở lên rồi mở lại. Bộ cập nhật sao lưu/rollback tệp chương trình; không xóa dữ liệu. Nếu còn chậm, chụp thông báo bước mới, không xóa cache/thư viện để thử.

[Số đo endpoint](../diagnostics/startup-v200/metadata-test.json) · [Kiểm tra payload](../diagnostics/startup-v200/package-verification.json)
