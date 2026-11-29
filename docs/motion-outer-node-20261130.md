# Node Video Motion theo node Video mẫu · .210

Thay node danh sách/bộ lọc riêng bằng cùng cấu trúc ngoài `veo43` / `vn43 vn58` / `vnSummary` / `vnTiles` / `vnTile` / `vnActions` / `vnAdvanced` của Video mẫu. Lưới nhiều clip có 5 cột nhỏ, trạng thái theo clip; tiêu đề xong/đang tạo; bộ lọc Tất cả và Cần xem; thanh tiến độ theo số clip đã nhận; hai nút Tạo toàn bộ clip còn thiếu và Duyệt clip xong. Mở Flow/công cụ/dọn tạm nằm trong Kiểm tra và lịch sử, không còn chiếm thanh công cụ chính. Giữ inspector .209 và backend video-edit .208.

Tạo toàn bộ tính số clip còn thiếu đủ điều kiện: bộ ảnh được duyệt, có nguồn, 1–5 ảnh, prompt hợp lệ, chưa có clip được chọn và không có lượt pending/unknown/stale. Một xác nhận cho cả hàng đợi, mỗi clip có thể dùng credit; chạy tuần tự đúng tài khoản đã chọn. Lưu intent riêng trước mỗi lượt. Bỏ qua clip đã có. Chụp signature đầu vào; thay cảnh/mốc/prompt/kịch bản/ảnh hoặc đổi tài khoản thì dừng gửi thêm. Một lỗi/unknown/lỗi nhập dừng hàng đợi để kiểm tra, không tự retry.

Dừng gửi thêm chỉ dừng clip kế tiếp; lượt đã gửi vẫn tiếp tục được theo dõi/nhận. Dừng lượt đang chạy vẫn ở inspector và không khẳng định hoàn credit trên Flow. Chuyển phòng dừng gửi thêm, không chuyển kết quả qua phòng khác. Hàng đợi không tự chạy lại khi mở app.

Duyệt clip xong là thao tác rõ ràng của người dùng, chỉ duyệt kết quả đang được chọn và còn hợp lệ về tệp, mốc, tham khảo, prompt/kịch bản. Không duyệt clip stale/lỗi hoặc còn có lượt chạy. Cập nhật receivedClipIds để đưa qua ghép; không tự duyệt khi generation hoàn tất.

Kiểm thử Chromium với 28 clip: 5 cột, lọc, cuộn, tiến độ và phiên bản; inspector giữ cùng màn Video mẫu. Full local e2e: tạo một clip trước rồi hàng đợi hai clip còn thiếu, bỏ qua clip đã có, hai lượt CLI edit đúng một lần, nhận MP4 qua ffprobe vào đúng cảnh; không tự duyệt, nhấn duyệt toàn bộ đưa ba cảnh sang ready; chạy hàng đợi tiếp rồi dừng, không gửi clip kế tiếp. Kiểm tra đúng ba native confirmations cho một lượt đơn và hai lần tạo hàng loạt, không xác nhận lặp cho từng clip. Provider là giả lập, không dùng Google/credit thật.

Gói .210 dựa trên .209, thay duy nhất workflow.html; giữ byte các tệp backend/runtime. Chưa kiểm thử Windows installer/Flow thật. Thoát hẳn app trước cập nhật. Ảnh preview dùng dữ liệu demo.
