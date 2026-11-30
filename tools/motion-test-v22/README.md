# Motion Studio Test V2.4.8 — Một tin nhắn

Đóng test cũ, giữ SceneForge companion .221 đang chạy, mở SceneForge-Motion-Test-V2.4.8-Single-Message.exe. Không cần cài lại companion. Công cụ dùng chung tài khoản và lịch sử với bản test trước; không sửa file app.

Chọn video nguồn, đoạn cần mô phỏng và ảnh theo vai trò. Mặc định Motion · 1 tin nhắn tạo một prompt gồm yêu cầu mô phỏng chuỗi hành động, thứ tự ảnh R1…Rn, vai trò/đối tượng và mô tả riêng. Có thể sửa prompt hoặc dùng Custom. Không có lượt phân tích riêng; server từ chối analysis_prompt khác rỗng.

Mỗi lượt gắn clip và ảnh, bật Agent, gửi một tin nhắn yêu cầu tạo một video rồi theo dõi/nhận MP4. Giữ nguyên uploader, ánh xạ ảnh, tài khoản, model Omni 1.2 Flash, thanh tiến độ, lịch sử và cách tải kết quả. Đầu ra có thể khác thời lượng nguồn để bạn cắt ghép sau. Không tự kéo dài clip nguồn.

Companion .221 chỉ tự Approve đúng một video, 12 credit; không chọn Always approve in project và không duyệt đề nghị tạo thứ hai. Một tin nhắn không bảo đảm provider sẽ báo 12 credit hoặc tái tạo đúng mọi hành động. Nếu báo giá khác, dừng trước Approve. Không tự gửi lại lượt cũ. Nút tạo lượt mới vẫn yêu cầu xác nhận riêng khi lịch sử cũ chưa rõ.

ZIP thay thế: giải nén rồi chạy START-MOTION-TEST.cmd. Đóng công cụ cũ trước khi mở bản mới vì dùng chung mutex và thư mục lịch sử.

Đã kiểm thử trình duyệt với companion giả lập: prompt một tin chứa đủ role mapping/ghi chú; không có analysis_prompt; sửa tay được giữ; nguyên liệu, kết quả, tiến độ và lịch sử hoạt động. Chưa thử Flow thật/Windows hoặc đánh giá chất lượng video.

Launcher 2.4.4 kiểm tra tiêu đề phiên đang giữ mutex. Đúng 2.4.4 thì mở lại; bản cũ thì gọi API đóng có kiểm tra active, đợi nhả mutex rồi chạy code trong chính thư mục launcher mới. Không tự kill tiến trình. Chưa kiểm thử PowerShell trên Windows.

Bản 2.4.6 dùng companion .225: không đọc hoặc đặt lại bảng defaults Agent. Người dùng chọn cấu hình trên Flow, giữ xác nhận Luôn luôn. Prompt mặc định không ghi tên model hoặc giá credit. Phần mềm chỉ tự Approve đúng 1 video, 12 credit. Không xác minh lại model/tỷ lệ đã chọn.

2.4.7 chỉ thay prompt Motion mặc định: bám bố cục/không gian/góc nhìn/ánh sáng và hành động từ từng đoạn nguồn; chỉ thay vai trò có ảnh, không tự thêm hiệu ứng hoặc mang nền quảng cáo từ ảnh sản phẩm vào. Không cố định bối cảnh cho mọi video. Giữ companion .225; không thay uploader, tài khoản, Agent, giá hoặc download. Chưa đánh giá chất lượng trên Flow thật.

2.4.8 chỉ sửa phản hồi nút kết nối: trạng thái chờ, lỗi ngay tại mục kết nối, URL thành công và chặn bấm lặp khi đang kết nối. Không đổi thuật toán discover hoặc vận chuyển Flow. Chưa khẳng định khắc phục nguyên nhân tự tìm thất bại trên máy người dùng.
