# Motion inspector theo Video mẫu · .209

Sửa màn .208 vẫn còn hai ô trống và yêu cầu Chuẩn bị riêng. Motion dùng trực tiếp cùng lớp giao diện của inspector Video mẫu: `vn58Modal`, `vnDetail`, `vnDetailPlayer`, `vnActions`, cùng kích thước modal, cột, màu nút và chiều cao ô prompt.

Một ô **Prompt chuyển động · đầy đủ** hiện sẵn khi mở cảnh: binding clip/ảnh theo vai trò, visual edit, motion/camera quan sát được, mốc/thời lượng và Lời mới từ node Kịch bản. Dựng prompt trên máy, không upload/cắt clip/gọi AI chỉ để mở xem. Prompt mặc định được cập nhật theo đầu vào; prompt người dùng sửa được giữ. Nội dung sửa trong ô là nội dung gửi, không bỏ qua thay đổi. Nếu Lời mới đổi ở node Kịch bản, phần lời tự cập nhật theo nguồn hiện tại.

Nhóm nút chính: Chép prompt / Local viết lại / Về prompt đã dùng; Duyệt clip; Tạo 1 video trên Flow; Đọc lại trạng thái / Kiểm tra clip cũ / Tải báo cáo JSON / Xem lịch sử. Có Video mẫu, Cảnh trước/sau và nút phiên bản. Không có hai textarea Việt/Anh hoặc hướng dẫn làm tay trên màn chính. Các công cụ cắt/tải gói/nhập tay và AI viết lại bản Anh nằm trong Nâng cao.

Duyệt clip hoạt động trực tiếp trên kết quả hợp lệ, giữ kiểm tra mốc/tham khảo/prompt. Tạo tự cắt và chuẩn bị như .208; không buộc người dùng làm bước chuẩn bị trước. Khi nhận kết quả hoặc lỗi, inspector cập nhật lại media/trạng thái; giữ nút đúng điều kiện. Ô prompt trống không gửi; Local viết lại khôi phục mặc định, giữ bản sửa cũ trong lịch sử prompt.

Chỉ workflow.html thay trong payload .208, toàn bộ backend, SDK 0.108, runtime riêng và tài khoản giữ nguyên byte. Gói gộp nhận từ .62. Thoát hẳn app trước cập nhật.

Kiểm tra Chromium: cùng lớp bố cục và chín nút chính; một textarea hiển thị, prompt đầy đủ không cần mạng/AI; gate ảnh đã duyệt; chép/local/khôi phục/phiên bản; prompt sửa gửi nguyên văn, prompt rỗng khóa tạo. Kiểm tra tự gửi clip+ảnh+Lời mới qua MotionFlow/ledger/CLI subprocess, ffprobe và tự nhận MP4 về đúng cảnh với provider giả lập. Kiểm tra gallery và nhập/duyệt thủ công; không tự duyệt kết quả. Chưa chạy installer Windows hoặc Flow thật.
