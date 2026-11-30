# Motion Studio Test V2.4.10

Cài companion .226 vào thư mục app hiện có sau khi tắt app/test, mở lại SceneForge rồi chạy test 2.4.10. ZIP thay thế: giải nén và chạy START-MOTION-TEST.cmd. Cần .226 để hàng đợi được dọn sau khi dừng.

Prompt mặc định yêu cầu tạo một video mới dùng nguồn làm mẫu hành động và ảnh làm mẫu ngoại hình theo vai trò R1…Rn. Không ép thời lượng đầu ra bằng đoạn cut ngắn; dùng thời lượng/độ phân giải hợp lệ theo cấu hình hiện tại. Giữ tốc độ tự nhiên, không lặp hoặc kéo chậm lấp thời lượng. Không tự thêm khói hoặc hiệu ứng. Prompt không ghi model hoặc giá. Không bảo đảm prompt khắc phục giới hạn đầu vào của provider.

Cấu hình Agent trên Flow giữ nguyên; giữ xác nhận trước khi tạo là Luôn luôn. Phần mềm vẫn chỉ tự Approve đúng một video, 12 credit. Không đổi uploader, thứ tự ảnh hoặc đường download.

Dừng/Hủy ngăn gửi job khi còn chuẩn bị; nếu đã gửi, gọi lệnh dừng companion bằng kết nối độc lập. Companion .226 luôn dọn slot active trong finally ngay cả khi thu dọn pipe lỗi. Khi đọc một lượt có slot cũ, chỉ nhả slot nếu task đã kết thúc/không còn; không nhả task còn chạy. Giữ unknown và mọi bằng chứng, không kết luận đã hủy trên Flow hoặc hoàn credit.

Nếu lượt cũ đã dừng nhưng còn unknown: bấm Tạo lượt mới, giữ lịch sử cũ và xác nhận. Bản test đối soát lệnh dừng cho đúng lượt đó nếu companion còn ghi nó active, rồi mới xin quyền tạo mới. Không tác động lượt active khác và không tự gửi lại request cũ.

Kiểm thử: child process thật bị hủy, giả lập lỗi thu dọn pipe vẫn nhả hàng đợi; live task không bị nhả; sau xác nhận có thể tạo và nhận kết quả mới; nguyên liệu/prompt được giữ; kiểm thử UI/stop qua companion giả lập. Chưa thử Flow thật/Windows.
