# Motion Studio Test V2.4.15

Tắt app/test, cài companion .229 vào đúng thư mục SceneForge hiện dùng, mở lại app rồi chạy test 2.4.15. ZIP thay thế: giải nén và chạy START-MOTION-TEST.cmd.

Theo yêu cầu mới, tự Approve đúng một video với giá đọc được là số nguyên dương tối đa 15 credit. Chấp nhận 12 hoặc 15; chặn 16, 60 và mọi giá trên 15. Không đọc được giá/số lượng hoặc đề nghị nhiều video thì không Approve. Không chọn Always approve in project; không duyệt thêm đề nghị thứ hai trong cùng lượt. Các giới hạn thấp hơn được cài riêng trong SDK vẫn được giữ nếu có.

Giữ nguyên prompt English và REFERENCE IMAGE ROLES đã chốt từ 2.4.14, mô tả tự nhập, thứ tự ảnh, uploader, headless/headed, khung hình/x1, giữ model, Dừng/Hủy và dọn queue/download. Hai khoảng cập nhật cục bộ vẫn 1 giây. Không tự gửi lại lượt cũ bị chặn 15 credit.

Kiểm thử Chromium giả lập: 12 và 15 duyệt một lần và nhận file; 16/60 không duyệt; hộp ẩn/lồng trùng không bị đếm thêm; đề nghị tạo thứ hai bị chặn; source/role images/download còn nguyên. Chưa xác minh Flow thật/Windows.
