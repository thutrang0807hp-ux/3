# Motion Studio Test V2.4.11

Giữ companion .226 đang dùng. Đóng test cũ, chạy SceneForge-Motion-Test-V2.4.11-Single-Message.exe. ZIP thay thế: giải nén và chạy START-MOTION-TEST.cmd.

Prompt Motion mặc định mở đầu nguyên văn đoạn hai bước do người dùng chỉ định: phân tích góc máy/bối cảnh/hành động rồi tạo video mới thay sản phẩm bằng ảnh reference. Toàn bộ hai bước nằm trong cùng một tin nhắn gửi Agent, không có lượt phân tích riêng trong phần mềm.

Sau đoạn bắt buộc là danh sách R1…Rn theo đúng thứ tự ảnh, vai trò và đối tượng gán từ các vùng Người/Trang phục/Sản phẩm/Bối cảnh, kèm mô tả riêng nếu có. Không thêm lại prompt cũ, quy định thời lượng, tên model hoặc giá credit. Câu mở đầu “1 video gốc và 1 ảnh sản phẩm” được giữ nguyên theo yêu cầu kể cả khi có nhiều vùng ảnh. Có thể sửa prompt thủ công; bản sửa tay vẫn được giữ khi đổi đầu vào.

Giữ nguyên upload, tài khoản, cấu hình Agent trên web, nút Dừng/Hủy, đối soát hàng đợi và nhận/download MP4 của bản trước. Phần mềm chỉ tự Approve đúng một video, 12 credit. Giữ xác nhận Luôn luôn trên Flow.

Kiểm thử giao diện và provider giả lập: nguyên văn đoạn bắt buộc, phân vai/thứ tự/ghi chú ảnh, một tin nhắn không analysis_prompt, sửa tay/reset, dừng và lịch sử. Chưa kiểm chứng Flow thật/Windows hoặc chất lượng video.
