SceneForge .230 — Node Video Motion dùng luồng Agent đã kiểm thử

Tắt SceneForge và test, cài .230 vào đúng thư mục app hiện dùng, mở lại → Motion Studio → node Video Veo. Không cần mở công cụ test riêng.

Node có Khung hình Dọc 9:16/Ngang 16:9 và Chạy nền. Thiết lập mặc định trên node áp dụng cho clip chưa tạo; trong cửa sổ từng cảnh có thể chọn riêng. Mỗi lượt chụp lại thiết lập, dùng chung tài khoản Flow đang chọn, giữ model, x1 và giới hạn tự duyệt tối đa 15 credit. Giá trên 15 hoặc đề nghị tạo thêm vẫn bị chặn.

Gửi đúng đoạn MP4 cắt từ video gốc cùng 1–5 ảnh theo vai trò trực tiếp, một tin nhắn Agent. Prompt mặc định giữ nguyên English FIRST analyze_artifact / SECOND generate_video_with_references và REFERENCE IMAGE ROLES như test 2.4.15. Mô tả ảnh riêng được ghép dưới role notes; lời mới từ node Kịch bản chỉ ghép khi có. Không cần duyệt ảnh ở node cảnh khung, không buộc tạo một ảnh ghép trước.

Tự nhận video Agent dù dài hơn đoạn nguồn; lưu thời lượng/kích thước thực tế và phiên bản mới. Không tự duyệt kết quả. Clip, prompt sửa tay và lịch sử cũ được giữ. Prompt của clip cũ đã nhận không bị tự viết lại; bấm Local viết lại nếu muốn đổi sang prompt mặc định mới. Không sửa thuật toán ghép/xuất video của app; rà phạm vi cắt ghép sau khi nhận video dài hơn cut.

Dừng/Hủy khi chuẩn bị ngăn gửi job; khi đã gửi thì gọi lệnh dừng companion, giữ trạng thái backend. Dừng trong app không bảo đảm hủy trên Flow hoặc hoàn credit. Cho phép lượt mới dùng API sở hữu phòng/tài khoản và xác nhận riêng; không ghi giả không có kết quả. Không tự gửi lại request cũ.

Tạo toàn bộ clip còn thiếu vẫn phải xác nhận số lượt/credit và chạy tuần tự; nhấp nhanh hai lần không tạo hai hàng đợi. Dừng gửi thêm không tự dừng lượt hiện tại; mở cảnh và dùng Dừng/Hủy nếu muốn dừng nó. Lỗi/unknown dừng hàng đợi, không tự thử lại.

Gói chỉ thay module Motion trong workflow và backend mở quyền lượt mới cho phòng Motion. Giữ nguyên mọi module khác, SDK, uploader, credit guard và đường download từ .229. Công cụ test 2.4.15 vẫn dùng được với cùng companion.

Kiểm thử Chromium + cut MP4/CLI child/ffprobe thật và provider giả lập: prompt bằng test, byte/thứ tự ảnh, nhận 6s từ nguồn 4s, dọc/ngang, giữ clip cũ, sửa tay, hủy xác nhận không đổi clip, stop trước/sau gửi, release/tạo mới, bulk hai lần nhấp chỉ một queue, không tự duyệt, nhánh Video mẫu giữ nguyên. Chưa xác minh Flow thật hoặc Windows.
