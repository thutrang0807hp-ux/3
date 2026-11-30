# Motion Studio Test V2.4.9

Giữ companion SceneForge .225. Đóng test cũ rồi mở SceneForge-Motion-Test-V2.4.9-Single-Message.exe. Không cần cài lại app. Dùng ZIP bằng cách giải nén và chạy START-MOTION-TEST.cmd.

Prompt Motion mặc định được phục hồi đúng từ 2.4.6, tự ghép R1…Rn và ghi chú riêng. Prompt không ghi tên model hoặc giá credit. Cấu hình Agent trên Flow được giữ nguyên; giữ xác nhận trước khi tạo là Luôn luôn. Phần mềm vẫn chỉ tự Approve đúng một video, 12 credit.

Nút Dừng / Hủy lượt này áp dụng cho lượt đang xem, không phải mọi tác vụ. Nếu chưa gửi job tạo: đánh dấu hủy và worker không gửi job sau đó. Nếu đang gửi/chờ Agent: gửi lệnh stop hiện có của companion bằng một kết nối độc lập để không bị khóa sau yêu cầu upload/poll chậm. Companion hủy task và dừng CLI. Worker vẫn giữ chỗ đến khi thoát, không tự tạo lượt khác. Giao diện hiển thị Đang dừng cho đến khi trạng thái kết thúc.

Dừng trong app không bảo đảm hủy tác vụ đã gửi lên Flow hoặc hoàn credit. Lượt sau gửi giữ trạng thái backend trả về, có thể unknown để kiểm tra hoặc xác nhận tạo mới riêng. Không tự đánh dấu đã hủy trên Flow. Nếu kết quả đã hoàn thành thì giữ kết quả. Lượt done/failed/unknown/cancelled không bị stop lần nữa.

Giữ upload, thứ tự/vai trò ảnh, đường gửi Agent và nhận/download video. Lịch sử và đầu vào cũ không bị xóa. Lượt cancelled trước gửi không bị khôi phục thành unknown khi mở lại.

Kiểm thử: chặn source, đua với POST job, dừng khi đang chạy, stop lặp không gửi job mới; kiểm thử Chromium bấm stop qua API với companion giả lập, nhận unknown và mở lại nút tạo, giữ lịch sử/kết quả. Chưa chạy trên Flow thật/Windows.
