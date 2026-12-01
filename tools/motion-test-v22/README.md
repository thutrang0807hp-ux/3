# Motion Studio Test V2.4.12

Tắt app/test, cài companion .227 vào thư mục SceneForge hiện dùng, mở lại app rồi chạy test 2.4.12. ZIP thay thế: giải nén, chạy START-MOTION-TEST.cmd.

Khung hình nằm ngay trong mục Prompt: Dọc 9:16 mặc định hoặc Ngang 16:9. Lựa chọn đi theo từng lượt vào metadata/API/env CLI. Trước khi gửi Agent, app chỉ mở defaults video để đặt aspect và x1, kiểm tra radio đã chọn và chờ save. Không đọc model, không chọn model khác hoặc phục hồi snapshot model. Cấu hình tỷ lệ/x1 được giữ cho lượt sau trên Flow. Lượt cũ không có agent_aspect vẫn giữ cách dùng cấu hình Flow hiện có.

Prompt Motion mở đầu nguyên văn nội dung người dùng vừa thử thành công: phân tích chi tiết sản phẩm (màu, mác/chữ, chất liệu, hình dáng), phân tích chuỗi chuyển động nguồn, tự ghép các chi tiết để tạo video mới bằng reference. Cụm “chuẩn 100%” là yêu cầu trong prompt, không phải bảo đảm của phần mềm. Sau đó tự ghép đúng R1…Rn/role/target và ghi chú các vùng ảnh. Một tin nhắn, không có analysis_prompt riêng; không thêm tên model, giá hoặc tỷ lệ vào prompt.

Giữ nguyên upload, tham chiếu, tài khoản, Dừng/Hủy, dọn queue và download. Chỉ tự Approve một video đúng 12 credit; giữ xác nhận Luôn luôn trên Flow. Không đổi chế độ hiển thị trình duyệt: CLI UI Agent có thể mở trình duyệt riêng hiện trên thanh tác vụ; thu nhỏ vẫn chạy, đóng giữa lượt có thể làm gián đoạn.

Kiểm thử Chromium trên hai dạng settings: dọc/ngang và x1 khi mọi hàm đọc/chọn model bị cấm; model giữ nguyên. UI truyền hai tỷ lệ, lưu theo lượt, prompt nguyên văn và role notes. Backend truyền ratio qua CLI/env, nhận video, dừng và dọn queue vẫn hoạt động với child process giả lập. Chưa xác minh Flow thật/Windows hoặc chất lượng video.
