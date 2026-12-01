# Motion Studio Test V2.4.14

Giữ companion .228 đang dùng. Đóng test cũ và mở SceneForge-Motion-Test-V2.4.14-Single-Message.exe. ZIP thay thế: giải nén và chạy START-MOTION-TEST.cmd.

Prompt Motion mặc định giữ nguyên từng chữ đoạn English “Video generation command (execute in 1 turn)” / FIRST analyze_artifact / SECOND generate_video_with_references đã được người dùng chốt. Sau đó là REFERENCE IMAGE ROLES với mô tả PERSON/PRODUCT/BACKGROUND đúng văn bản đã đồng ý, đánh số theo ảnh thực tế. Trang phục có vai trò OUTFIT. Chỉ ghép thêm mô tả riêng người dùng đã nhập nếu có, không tự thêm quy tắc, lệnh R1/R2-only, model, tỷ lệ hoặc giá vào prompt. Giữ prompt sửa tay qua thay đổi đầu vào/chế độ.

Chỉ giảm hai khoảng cập nhật cục bộ từ 3 giây xuống 1 giây: worker đọc trạng thái companion, giao diện đọc lịch sử test. Các yêu cầu này đọc trạng thái lưu trong máy, không trực tiếp gửi lại lệnh tạo. SDK Flow vẫn theo dõi như cũ; download file Google và kiểm tra hash không thay đổi. Phần tối ưu chỉ giảm tối đa vài giây chờ hiển thị, không tăng tốc phân tích/render hoặc băng thông CDN của Google.

Giữ tài khoản, uploader, headless/headed, tỷ lệ dọc/ngang, x1, model, tự Approve đúng một video 12 credit, Dừng/Hủy, đối soát hàng đợi, nhận/download MP4. Không cần cài lại companion.

Đã kiểm thử trình duyệt với provider giả lập: nguyên văn prompt, thứ tự/vai trò ảnh khi 3 hoặc 5 ảnh, ghi chú, sửa tay/reset, kết quả/historical download, hủy và tạo lượt mới. Chưa xác minh Windows/Flow thật hoặc thời gian render thực tế.
